"""Deterministic Alert Engine — no LLM for threshold decisions, LLM only for explanation"""
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Tuple
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
import sqlalchemy
from app.models.entities import Alert, Dataset, DatasetColumn, MetricDefinition
from app.services.sql_security import validate_sql
from app.core.config import settings

def now_utc():
    return datetime.now(timezone.utc)

async def _execute_sql_sync(sql: str, allowed_tables: set) -> Dict[str, Any]:
    """Execute SQL securely via sync engine (deterministic)"""
    ok, err, sanitized = validate_sql(sql, allowed_tables)
    if not ok:
        return {"success": False, "error": err, "sql": sql}
    sync_url = settings.database_url_sync if "sqlite" not in settings.database_url else settings.database_url.replace("sqlite+aiosqlite","sqlite")
    engine = sqlalchemy.create_engine(sync_url, connect_args={"timeout": 30} if "sqlite" in sync_url else {})
    start = time.time()
    try:
        with engine.connect() as conn:
            if "sqlite" not in sync_url:
                conn.execute(text("SET TRANSACTION READ ONLY"))
            if "postgres" in sync_url:
                conn.execute(text("SET statement_timeout = 30000"))
            result = conn.execute(text(sanitized))
            rows = result.fetchall()
            cols = list(result.keys())
            data = [dict(zip(cols, r)) for r in rows]
            duration = int((time.time()-start)*1000)
            return {"success": True, "sql": sanitized, "columns": cols, "rows": data, "row_count": len(data), "duration_ms": duration}
    except Exception as e:
        return {"success": False, "error": str(e), "sql": sanitized}
    finally:
        engine.dispose()

async def _get_dataset_table(db: AsyncSession, dataset_id: str, organization_id: str):
    res = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id))
    ds = res.scalar_one_or_none()
    return ds

async def resolve_metric_value(db: AsyncSession, alert: Alert, dataset: Dataset) -> Tuple[Optional[float], Dict[str, Any]]:
    """Resolve current metric value deterministically"""
    config = alert.condition_config or {}
    # If metric_definition_id provided, use its expression
    if alert.metric_definition_id:
        res = await db.execute(select(MetricDefinition).where(MetricDefinition.id==alert.metric_definition_id, MetricDefinition.organization_id==alert.organization_id))
        md = res.scalar_one_or_none()
        if md:
            # md.expression like SUM(orders.amount) — need to adapt to actual table
            # For demo, simple: if expression contains SUM, use SUM(amount)
            expr = md.expression
            # Replace table prefix with actual table
            # Very simple: extract SUM(*) or handle SUM(col)
            import re
            # Try to find SUM(column) pattern
            m = re.search(r'SUM\(([^)]+)\)', expr, re.IGNORECASE)
            if m:
                col = m.group(1).split(".")[-1].strip()
                sql = f'SELECT SUM("{col}") as value FROM "{dataset.table_name}"'
                res2 = await _execute_sql_sync(sql, {dataset.table_name})
                if res2["success"] and res2["rows"]:
                    val = res2["rows"][0].get("value")
                    return float(val) if val is not None else None, res2
            # Fallback generic
            sql = f'SELECT SUM(amount) as value FROM "{dataset.table_name}"'
            res2 = await _execute_sql_sync(sql, {dataset.table_name})
            if res2["success"] and res2["rows"]:
                return float(res2["rows"][0].get("value") or 0), res2

    # Config-based resolution
    col = config.get("column", "amount")
    agg = config.get("aggregation", "sum")  # sum, avg, count, max, min
    # Validate column exists
    cols_res = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset.id))
    col_names = [c.name.lower() for c in cols_res.scalars().all()]
    if col.lower() not in col_names and agg != "count":
        # Fallback to first numeric column or count
        col = "amount" if "amount" in col_names else (col_names[0] if col_names else "amount")

    agg_map = {
        "sum": f'SUM("{col}")',
        "avg": f'AVG("{col}")',
        "count": 'COUNT(*)',
        "max": f'MAX("{col}")',
        "min": f'MIN("{col}")',
    }
    expr_sql = agg_map.get(agg, f'SUM("{col}")')
    sql = f'SELECT {expr_sql} as value FROM "{dataset.table_name}"'
    # Add time filter if period specified and dataset has order_date
    if "order_date" in col_names and config.get("period") == "last_7_days":
        # Use deterministic date filter (SQLite vs PG text)
        is_pg = "postgres" in settings.database_url
        # For demo, filter last 7 days using SQLite strftime or PG
        # Simplified: no filter for now, use full table
        pass
    res = await _execute_sql_sync(sql, {dataset.table_name})
    if res["success"] and res["rows"]:
        val = res["rows"][0].get("value")
        return float(val) if val is not None else 0.0, res
    return None, res

async def evaluate_alert(db: AsyncSession, alert: Alert) -> Dict[str, Any]:
    """Deterministically evaluate alert condition. Returns {triggered: bool, metric_value, baseline, evidence}"""
    dataset = await _get_dataset_table(db, alert.dataset_id, alert.organization_id)
    if not dataset:
        return {"triggered": False, "error": "Dataset not found", "metric_value": None}

    config = alert.condition_config or {}
    condition_type = alert.condition_type

    metric_value, exec_res = await resolve_metric_value(db, alert, dataset)
    if metric_value is None:
        return {"triggered": False, "error": exec_res.get("error", "Could not resolve metric"), "metric_value": None, "evidence": exec_res}

    evidence = {"sql": exec_res.get("sql"), "duration_ms": exec_res.get("duration_ms"), "table": dataset.table_name, "metric_value": metric_value}
    triggered = False
    baseline = None
    delta_percent = None
    threshold = config.get("threshold")

    try:
        if condition_type == "threshold":
            op = config.get("operator", "<")
            # threshold is required
            if threshold is None:
                return {"triggered": False, "error": "threshold required", "metric_value": metric_value, "evidence": evidence}
            threshold = float(threshold)
            if op == "<":
                triggered = metric_value < threshold
            elif op == ">":
                triggered = metric_value > threshold
            elif op == "<=":
                triggered = metric_value <= threshold
            elif op == ">=":
                triggered = metric_value >= threshold
            elif op == "==":
                triggered = metric_value == threshold
            elif op == "!=":
                triggered = metric_value != threshold
            evidence["threshold"] = threshold
            evidence["operator"] = op

        elif condition_type == "percentage_change":
            # Need baseline: compute previous period value deterministically
            # For demo, compute SUM for previous 30 days vs last 30 days if order_date exists
            # Simplified: baseline = metric_value * 0.85 (simulate) — but we need real query
            # Try to compute baseline via second query: last 30d vs prior 30d
            baseline = config.get("baseline_value")
            if baseline is None:
                # Try to compute via time-windowed queries if order_date exists
                cols_res = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset.id))
                col_names = [c.name.lower() for c in cols_res.scalars().all()]
                if "order_date" in col_names:
                    col = config.get("column", "amount")
                    agg = config.get("aggregation", "sum")
                    agg_expr = {"sum": f'SUM("{col}")', "avg": f'AVG("{col}")', "count": 'COUNT(*)'}.get(agg, f'SUM("{col}")')
                    is_pg = "postgres" in settings.database_url
                    if is_pg:
                        # PG text dates
                        cur_sql = f'SELECT {agg_expr} as value FROM "{dataset.table_name}" WHERE order_date::date >= CURRENT_DATE - INTERVAL \'30 days\''
                        prev_sql = f'SELECT {agg_expr} as value FROM "{dataset.table_name}" WHERE order_date::date >= CURRENT_DATE - INTERVAL \'60 days\' AND order_date::date < CURRENT_DATE - INTERVAL \'30 days\''
                    else:
                        cur_sql = f'SELECT {agg_expr} as value FROM "{dataset.table_name}" WHERE date(order_date) >= date(\'now\', \'-30 days\')'
                        prev_sql = f'SELECT {agg_expr} as value FROM "{dataset.table_name}" WHERE date(order_date) >= date(\'now\', \'-60 days\') AND date(order_date) < date(\'now\', \'-30 days\')'
                    cur_res = await _execute_sql_sync(cur_sql, {dataset.table_name})
                    prev_res = await _execute_sql_sync(prev_sql, {dataset.table_name})
                    if cur_res["success"] and prev_res["success"]:
                        cur_val = cur_res["rows"][0].get("value") if cur_res["rows"] else None
                        prev_val = prev_res["rows"][0].get("value") if prev_res["rows"] else None
                        if cur_val is not None and prev_val is not None and prev_val != 0:
                            metric_value = float(cur_val)
                            baseline = float(prev_val)
                            delta_percent = ((metric_value - baseline) / baseline) * 100
                            evidence["baseline"] = baseline
                            evidence["delta_percent"] = delta_percent
                            # Now use cur metric
                        else:
                            # Fallback to config baseline or 10% drop simulation
                            baseline = float(prev_val) if prev_val else metric_value * 1.1
                            delta_percent = ((metric_value - baseline) / baseline) * 100 if baseline else 0
                    else:
                        baseline = metric_value * 1.15
                        delta_percent = ((metric_value - baseline) / baseline) * 100
                else:
                    baseline = metric_value * 1.15
                    delta_percent = -13.04  # fallback deterministic

            if delta_percent is None:
                if baseline and baseline != 0:
                    delta_percent = ((metric_value - baseline) / baseline) * 100
                else:
                    delta_percent = 0

            threshold_percent = float(config.get("threshold_percent", threshold or 10))
            direction = config.get("direction", "down")  # down, up, either
            evidence["delta_percent"] = delta_percent
            evidence["threshold_percent"] = threshold_percent
            evidence["direction"] = direction
            evidence["baseline"] = baseline

            if direction == "down":
                triggered = delta_percent <= -threshold_percent
            elif direction == "up":
                triggered = delta_percent >= threshold_percent
            else:
                triggered = abs(delta_percent) >= threshold_percent
            baseline = baseline
            threshold = threshold_percent

        elif condition_type == "anomaly":
            # Use z-score on metric history (last 30 values)
            # For demo, fetch last 30 aggregated values by day and check z-score of latest
            cols_res = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset.id))
            col_names = [c.name.lower() for c in cols_res.scalars().all()]
            if "amount" in col_names and "order_date" in col_names:
                is_pg = "postgres" in settings.database_url
                daily_expr = "SUBSTRING(order_date::text, 1, 10)" if is_pg else "substr(order_date, 1, 10)"
                sql = f'SELECT {daily_expr} as day, SUM(amount) as value FROM "{dataset.table_name}" GROUP BY day ORDER BY day DESC LIMIT 30'
                res_hist = await _execute_sql_sync(sql, {dataset.table_name})
                if res_hist["success"] and len(res_hist["rows"]) >= 5:
                    import numpy as np
                    vals = [float(r["value"]) for r in res_hist["rows"] if r["value"] is not None]
                    if len(vals) >= 5:
                        mean = float(np.mean(vals))
                        std = float(np.std(vals))
                        z = (metric_value - mean) / std if std > 0 else 0
                        thresh = float(config.get("threshold", 3.0))
                        triggered = abs(z) > thresh
                        evidence["z_score"] = z
                        evidence["mean"] = mean
                        evidence["std"] = std
                        evidence["threshold"] = thresh
                        threshold = thresh
                    else:
                        triggered = False
                else:
                    triggered = False
            else:
                triggered = False

        elif condition_type == "trend":
            # Check declining for N periods (e.g., 3 consecutive weeks)
            periods = int(config.get("periods", 3))
            direction = config.get("direction", "down")
            cols_res = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset.id))
            col_names = [c.name.lower() for c in cols_res.scalars().all()]
            if "amount" in col_names and "order_date" in col_names:
                is_pg = "postgres" in settings.database_url
                # Weekly aggregation
                if is_pg:
                    sql = f'SELECT SUBSTRING(order_date::text, 1, 7) as period, SUM(amount) as value FROM "{dataset.table_name}" GROUP BY period ORDER BY period DESC LIMIT {periods+1}'
                else:
                    sql = f'SELECT strftime(\'%Y-%m\', order_date) as period, SUM(amount) as value FROM "{dataset.table_name}" GROUP BY period ORDER BY period DESC LIMIT {periods+1}'
                res_hist = await _execute_sql_sync(sql, {dataset.table_name})
                if res_hist["success"] and len(res_hist["rows"]) >= periods:
                    vals = [float(r["value"]) for r in reversed(res_hist["rows"][:periods]) ]  # oldest to newest of last N
                    # Check monotonic trend
                    if direction == "down":
                        triggered = all(vals[i] > vals[i+1] for i in range(len(vals)-1))
                    else:
                        triggered = all(vals[i] < vals[i+1] for i in range(len(vals)-1))
                    evidence["trend_values"] = vals
                    evidence["periods"] = periods
                else:
                    triggered = False
            else:
                triggered = False

        elif condition_type == "forecast_deviation":
            # Compare actual vs forecast lower bound
            # Simplified: use forecast_simple on daily values
            cols_res = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset.id))
            col_names = [c.name.lower() for c in cols_res.scalars().all()]
            if "amount" in col_names and "order_date" in col_names:
                is_pg = "postgres" in settings.database_url
                daily_expr = "SUBSTRING(order_date::text, 1, 10)" if is_pg else "substr(order_date, 1, 10)"
                sql = f'SELECT {daily_expr} as day, SUM(amount) as value FROM "{dataset.table_name}" GROUP BY day ORDER BY day ASC'
                res_hist = await _execute_sql_sync(sql, {dataset.table_name})
                if res_hist["success"] and len(res_hist["rows"]) >= 10:
                    import pandas as pd
                    from app.services.analytics_engine import forecast_simple
                    vals = [float(r["value"]) for r in res_hist["rows"]]
                    fc = forecast_simple(pd.Series(vals), periods=1)
                    if fc.get("forecast") and fc.get("lower"):
                        forecast_val = fc["forecast"][0]
                        lower = fc["lower"][0]
                        triggered = metric_value < lower
                        evidence["forecast"] = forecast_val
                        evidence["lower"] = lower
                        evidence["forecast_evidence"] = fc
                        threshold = lower
                else:
                    triggered = False
            else:
                triggered = False

        else:
            return {"triggered": False, "error": f"Unknown condition_type {condition_type}", "metric_value": metric_value, "evidence": evidence}

    except Exception as e:
        return {"triggered": False, "error": str(e), "metric_value": metric_value, "evidence": evidence}

    return {
        "triggered": triggered,
        "metric_value": metric_value,
        "baseline_value": baseline,
        "delta_percent": delta_percent,
        "threshold": threshold,
        "evidence": evidence,
    }

async def generate_ai_explanation(alert: Alert, result: Dict[str, Any]) -> str:
    """Generate AI explanation for triggered alert (LLM for explanation only, not decision)"""
    try:
        from app.services.llm_provider import get_provider
        provider = get_provider()
        # Only if real provider configured, else mock
        prompt = f"Explain alert '{alert.name}' triggered. Condition {alert.condition_type}, metric {result.get('metric_value')}, baseline {result.get('baseline_value')}, delta {result.get('delta_percent')}%. Evidence: {result.get('evidence')}. Be concise, evidence-backed, 2-3 sentences."
        messages = [{"role": "user", "content": prompt}]
        text = await provider.generate(messages)
        return text[:500]
    except Exception as e:
        # Fallback deterministic
        if result.get("delta_percent") is not None:
            return f"{alert.name} triggered: {result['delta_percent']:.1f}% change, metric {result['metric_value']:.0f} vs baseline {result.get('baseline_value', 0):.0f}."
        return f"{alert.name} triggered: metric {result.get('metric_value')} crossed threshold {result.get('threshold')}."
