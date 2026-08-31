from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Dataset
from app.services.alert_engine import _execute_sql_sync
from app.core.config import settings
import math

router = APIRouter(prefix="/api/data-quality", tags=["data-quality"])

@router.get("")
async def get_quality(organization_id: str, dataset_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # If no dataset, pick first
    if not dataset_id:
        res = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id).order_by(Dataset.row_count.desc()))
        ds = res.scalars().first()
        if not ds:
            return {"health": 0, "message": "No dataset"}
        dataset_id = ds.id
    ds_res = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id))
    dataset = ds_res.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    # Deterministic checks
    evidence = {}
    # Row count
    res = await _execute_sql_sync(f'SELECT COUNT(*) as cnt FROM "{dataset.table_name}"', {dataset.table_name})
    row_cnt = res["rows"][0]["cnt"] if res["success"] and res["rows"] else dataset.row_count
    evidence["row_count"] = row_cnt
    # Null rates from profile
    profile = dataset.profile or {}
    cols = profile.get("columns", {})
    null_rates = [c.get("null_pct", 0) for c in cols.values()] if cols else []
    avg_null = sum(null_rates)/len(null_rates) if null_rates else 0
    evidence["avg_null_rate"] = round(avg_null, 2)
    # Duplicate rate on order_id if exists
    try:
        dup_res = await _execute_sql_sync(f'SELECT COUNT(*) as total, COUNT(DISTINCT order_id) as distinct_cnt FROM "{dataset.table_name}"', {dataset.table_name})
        if dup_res["success"] and dup_res["rows"]:
            total = dup_res["rows"][0]["total"]
            distinct = dup_res["rows"][0]["distinct_cnt"]
            evidence["duplicate_rate"] = round(((total - distinct)/total*100) if total else 0, 2)
        else:
            evidence["duplicate_rate"] = 0
    except:
        evidence["duplicate_rate"] = 0
    # Schema check: compare current columns vs profile
    try:
        # Get live columns via pragma (SQLite) or information_schema (PG)
        is_pg = "postgres" in settings.database_url
        if is_pg:
            col_res = await _execute_sql_sync(f'SELECT column_name FROM information_schema.columns WHERE table_name = \'{dataset.table_name}\'', {dataset.table_name})
            live_cols = [r["column_name"] for r in col_res["rows"]] if col_res["success"] else []
        else:
            col_res = await _execute_sql_sync(f'PRAGMA table_info("{dataset.table_name}")', {dataset.table_name})
            live_cols = [r["name"] for r in col_res["rows"]] if col_res["success"] else list(cols.keys())
        profile_cols = set(cols.keys()) if cols else set(live_cols)
        live_set = set(live_cols)
        evidence["schema_changed"] = profile_cols != live_set
        evidence["added_columns"] = list(live_set - profile_cols)
        evidence["removed_columns"] = list(profile_cols - live_set)
    except:
        evidence["schema_changed"] = False
    # Freshness: max order_date
    try:
        fresh_res = await _execute_sql_sync(f'SELECT MAX(order_date) as max_date FROM "{dataset.table_name}"', {dataset.table_name})
        evidence["max_date"] = str(fresh_res["rows"][0]["max_date"]) if fresh_res["success"] and fresh_res["rows"] else None
        # Freshness status based on max_date vs now
        from datetime import datetime, timezone
        if evidence["max_date"]:
            try:
                max_dt = datetime.fromisoformat(evidence["max_date"].replace("Z","+00:00"))
                if max_dt.tzinfo is None:
                    max_dt = max_dt.replace(tzinfo=timezone.utc)
                age_days = (datetime.now(timezone.utc) - max_dt).days
                if age_days < 2:
                    evidence["freshness"] = "FRESH"
                elif age_days < 7:
                    evidence["freshness"] = "STALE"
                else:
                    evidence["freshness"] = "CRITICAL"
            except:
                evidence["freshness"] = "UNKNOWN"
        else:
            evidence["freshness"] = "UNKNOWN"
    except:
        evidence["freshness"] = "UNKNOWN"
    # Health score
    score = 100
    score -= evidence["avg_null_rate"] * 0.5
    score -= evidence["duplicate_rate"] * 2
    if evidence.get("schema_changed"):
        score -= 10
    if evidence.get("freshness") == "STALE":
        score -= 5
    if evidence.get("freshness") == "CRITICAL":
        score -= 15
    score = max(0, min(100, round(score, 1)))
    evidence["health_score"] = score
    evidence["health_status"] = "HEALTHY" if score >= 90 else "WARNING" if score >= 70 else "CRITICAL"
    return evidence

@router.post("/scan")
async def trigger_scan(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    # Trigger Celery task
    try:
        from app.tasks.quality import scan_all_datasets
        scan_all_datasets.delay()
        return {"triggered": True, "via": "celery"}
    except Exception as e:
        # Fallback to sync
        from app.tasks.quality import _async_scan_all
        import asyncio
        asyncio.create_task(_async_scan_all())
        return {"triggered": True, "via": "sync", "error": str(e)}
