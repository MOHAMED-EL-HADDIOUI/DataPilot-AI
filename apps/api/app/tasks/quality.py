"""Celery tasks for Data Quality scans"""
import asyncio
from app.core.celery_app import celery_app

@celery_app.task(bind=True)
def scan_all_datasets(self):
    try:
        asyncio.run(_async_scan_all())
        return {"status":"ok"}
    except Exception as e:
        raise self.retry(exc=e, countdown=60)

async def _async_scan_all():
    from app.core.database import AsyncSessionLocal
    from sqlalchemy import select
    from app.models.entities import Dataset
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Dataset))
        datasets = res.scalars().all()
        for ds in datasets:
            await _scan_one(db, ds)

async def _scan_one(db, dataset):
    from app.services.alert_engine import _execute_sql_sync
    from app.core.config import settings
    from datetime import datetime, timezone
    # Simple deterministic quality checks
    # 1. Row count
    # 2. Null rate per column (via profile)
    # 3. Duplicate rate (count distinct vs total)
    # 4. Freshness (max order_date)
    is_pg = "postgres" in settings.database_url
    evidence = {}
    # Row count
    res = await _execute_sql_sync(f'SELECT COUNT(*) as cnt FROM "{dataset.table_name}"', {dataset.table_name})
    row_cnt = res["rows"][0]["cnt"] if res["success"] and res["rows"] else dataset.row_count
    evidence["row_count"] = row_cnt
    # Duplicate check on order_id if exists
    try:
        dup_res = await _execute_sql_sync(f'SELECT COUNT(*) as total, COUNT(DISTINCT order_id) as distinct_cnt FROM "{dataset.table_name}"', {dataset.table_name})
        if dup_res["success"] and dup_res["rows"]:
            total = dup_res["rows"][0]["total"]
            distinct = dup_res["rows"][0]["distinct_cnt"]
            evidence["duplicate_rate"] = ((total - distinct)/total*100) if total else 0
    except:
        evidence["duplicate_rate"] = 0
    # Null rate from profile
    profile = dataset.profile or {}
    cols = profile.get("columns", {})
    null_rates = []
    for col, stats in cols.items():
        null_rates.append(stats.get("null_pct", 0))
    evidence["avg_null_rate"] = sum(null_rates)/len(null_rates) if null_rates else 0
    # Freshness: max order_date
    try:
        fresh_res = await _execute_sql_sync(f'SELECT MAX(order_date) as max_date FROM "{dataset.table_name}"', {dataset.table_name})
        if fresh_res["success"] and fresh_res["rows"]:
            evidence["max_date"] = str(fresh_res["rows"][0]["max_date"])
    except:
        pass
    # Health score (deterministic)
    score = 100
    score -= evidence.get("avg_null_rate", 0) * 0.5
    score -= evidence.get("duplicate_rate", 0) * 2
    score = max(0, min(100, round(score, 1)))
    evidence["health_score"] = score
    # Persist as Insight for visibility (reuse Insight table)
    from app.models.entities import Insight
    ins = Insight(
        organization_id=dataset.organization_id,
        dataset_id=dataset.id,
        title=f"Data Quality Scan — {dataset.name}",
        severity="MEDIUM" if score < 80 else "LOW" if score < 95 else "INFO",
        metric="quality",
        explanation=f"Health {score}/100. Null {evidence['avg_null_rate']:.1f}%, duplicates {evidence.get('duplicate_rate',0):.1f}%.",
        evidence=evidence,
        status="NEW",
    )
    db.add(ins)
    await db.commit()
