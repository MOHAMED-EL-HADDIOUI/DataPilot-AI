from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Insight, Dataset, AuditLog
from app.schemas.common import InsightOut
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/insights", tags=["insights"])

@router.get("", response_model=List[InsightOut])
async def list_insights(organization_id: str, status: str = None, severity: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    q = select(Insight).where(Insight.organization_id==organization_id).order_by(desc(Insight.created_at))
    if status:
        q = q.where(Insight.status==status)
    if severity:
        q = q.where(Insight.severity==severity)
    res = await db.execute(q)
    return res.scalars().all()

@router.post("/detective/run")
async def run_detective(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    """AI Data Detective — deterministic profiling + ranking"""
    organization_id = payload.get("organization_id")
    dataset_id = payload.get("dataset_id")
    if not organization_id or not dataset_id:
        raise HTTPException(status_code=400, detail="organization_id and dataset_id required")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    ds = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id))
    dataset = ds.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    # Deterministic detective: profile, trends, anomalies, segments
    from app.services.analytics_engine import profile_dataframe, detect_anomalies_zscore, detect_trend, forecast_simple
    from app.services.alert_engine import _execute_sql_sync
    import pandas as pd
    insights = []
    # 1. Fetch sample data for profiling (use dataset profile already)
    profile = dataset.profile or {}
    # 2. Monthly revenue trend
    from app.core.config import settings
    is_pg = "postgres" in settings.database_url
    month_expr = "SUBSTRING(order_date::text, 1, 7)" if is_pg else "strftime('%Y-%m', order_date)"
    # Try to get monthly revenue
    sql = f'SELECT {month_expr} as period, SUM(amount) as revenue FROM "{dataset.table_name}" GROUP BY period ORDER BY period'
    res_hist = await _execute_sql_sync(sql, {dataset.table_name})
    if res_hist["success"] and len(res_hist["rows"]) >= 3:
        vals = [float(r["revenue"]) for r in res_hist["rows"] if r["revenue"] is not None]
        if len(vals) >= 3:
            # Trend
            try:
                trend = detect_trend(pd.Series(vals))
                if trend.get("trend") == "decreasing":
                    insights.append({"title": f"Revenue decreasing trend", "severity": "HIGH", "metric": "revenue", "explanation": f"Revenue shows decreasing trend (slope {trend['slope']:.0f}, p={trend['p_value']:.3f}) over last {len(vals)} periods.", "evidence": {"trend": trend, "sql": sql}, "chart": {"type": "line", "data": res_hist["rows"]}})
                elif trend.get("trend") == "increasing":
                    insights.append({"title": f"Revenue increasing", "severity": "LOW", "metric": "revenue", "explanation": f"Positive trend slope {trend['slope']:.0f}.", "evidence": {"trend": trend}})
            except Exception as e:
                logger.warning("detective trend analysis failed: %s", e)
            # Anomalies
            try:
                anom = detect_anomalies_zscore(pd.Series(vals))
                if anom["count"] > 0:
                    insights.append({"title": f"{anom['count']} anomalous periods detected", "severity": "MEDIUM", "metric": "revenue", "explanation": f"Anomalies via z-score (threshold 3). Indices {anom['indices']}.", "evidence": {"anomalies": anom}})
            except Exception as e:
                logger.warning("detective anomaly detection failed: %s", e)

    # 3. Product breakdown
    try:
        sql2 = f'SELECT product, SUM(amount) as revenue FROM "{dataset.table_name}" GROUP BY product ORDER BY revenue DESC'
        r2 = await _execute_sql_sync(sql2, {dataset.table_name})
        if r2["success"] and len(r2["rows"]) >= 2:
            rows = r2["rows"]
            # Rank
            total = sum(float(r["revenue"]) for r in rows)
            for r in rows:
                share = float(r["revenue"])/total*100 if total else 0
                if share < 20:
                    insights.append({"title": f"Product {r['product']} underperforming ({share:.1f}% share)", "severity": "MEDIUM", "metric": "product", "explanation": f"Product {r['product']} has {share:.1f}% of revenue, lowest among products.", "evidence": {"product_breakdown": rows}})
                    break
    except Exception as e:
        logger.warning("detective product breakdown failed: %s", e)

    # 4. Region
    try:
        sql3 = f'SELECT region, SUM(amount) as revenue FROM "{dataset.table_name}" GROUP BY region ORDER BY revenue DESC'
        r3 = await _execute_sql_sync(sql3, {dataset.table_name})
        if r3["success"]:
            rows = r3["rows"]
            # Check variance
            vals = [float(r["revenue"]) for r in rows]
            if vals and max(vals) > min(vals)*1.5:
                insights.append({"title": "Regional disparity", "severity": "MEDIUM", "metric": "region", "explanation": f"Revenue varies significantly by region: {rows[0]['region']} {vals[0]:.0f} vs {rows[-1]['region']} {vals[-1]:.0f}.", "evidence": {"region_breakdown": rows}})
    except Exception as e:
        logger.warning("detective region breakdown failed: %s", e)

    # Persist insights (max 5)
    created = []
    for ins in insights[:5]:
        severity_map = {"CRITICAL": "CRITICAL", "HIGH": "HIGH", "MEDIUM": "MEDIUM", "LOW": "LOW"}
        obj = Insight(
            organization_id=organization_id,
            dataset_id=dataset_id,
            title=ins["title"],
            severity=severity_map.get(ins["severity"], "MEDIUM"),
            metric=ins["metric"],
            explanation=ins["explanation"],
            evidence=ins["evidence"],
            chart=ins.get("chart", {}),
            status="NEW",
        )
        db.add(obj)
        created.append(obj)
    await db.commit()
    for c in created:
        await db.refresh(c)
    return {"insights": [{"id": c.id, "title": c.title, "severity": c.severity, "explanation": c.explanation} for c in created], "count": len(created)}

@router.get("/{insight_id}", response_model=InsightOut)
async def get_insight(insight_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Insight).where(Insight.id==insight_id))
    ins = res.scalar_one_or_none()
    if not ins:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ins.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    return ins

@router.post("/{insight_id}/status")
async def update_status(insight_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Insight).where(Insight.id==insight_id))
    ins = res.scalar_one_or_none()
    if not ins:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==ins.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    new_status = payload.get("status")
    if new_status not in ("NEW","REVIEWED","ACKNOWLEDGED","RESOLVED"):
        raise HTTPException(status_code=400, detail="Invalid status")
    ins.status = new_status
    if payload.get("owner_id"):
        ins.owner_id = payload.get("owner_id")
    ins.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"updated": True}

@router.post("/{insight_id}/assign")
async def assign_insight(insight_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await update_status(insight_id, {"status": "ACKNOWLEDGED", "owner_id": payload.get("owner_id")}, db, current_user)
