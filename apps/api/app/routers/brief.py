from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import logging
from typing import List
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, ScheduledBrief, Dataset, AuditLog
from app.schemas.common import BriefCreate

router = APIRouter(prefix="/api/brief", tags=["brief"])
logger = logging.getLogger(__name__)

@router.get("/scheduled", response_model=List[dict])
async def list_briefs(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(ScheduledBrief).where(ScheduledBrief.organization_id==organization_id).order_by(desc(ScheduledBrief.created_at)))
    briefs = res.scalars().all()
    return [{"id": b.id, "name": b.name, "frequency": b.frequency, "config": b.config, "is_active": b.is_active, "last_run_at": b.last_run_at, "next_run_at": b.next_run_at} for b in briefs]

@router.post("/scheduled")
async def create_brief(payload: BriefCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    now = datetime.now(timezone.utc)
    next_run = now + timedelta(days=1) if payload.frequency=="daily" else now + timedelta(days=7) if payload.frequency=="weekly" else now + timedelta(days=30)
    brief = ScheduledBrief(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        name=payload.name,
        frequency=payload.frequency,
        config=payload.config,
        next_run_at=next_run,
        is_active=True,
    )
    db.add(brief)
    db.add(AuditLog(organization_id=payload.organization_id, user_id=current_user.id, action="brief.create", resource_type="brief", resource_id=brief.id, detail={"frequency": payload.frequency}))
    await db.commit()
    await db.refresh(brief)
    return {"id": brief.id, "name": brief.name, "frequency": brief.frequency, "next_run_at": brief.next_run_at}

@router.post("/generate")
async def generate_brief(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    organization_id = payload.get("organization_id")
    dataset_id = payload.get("dataset_id")
    if not organization_id:
        raise HTTPException(status_code=400, detail="organization_id required")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # If no dataset, pick first
    if not dataset_id:
        from app.models.entities import Dataset
        res = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id).order_by(desc(Dataset.row_count)))
        ds = res.scalars().first()
        if ds:
            dataset_id = ds.id
    # Generate deterministic brief via analytics
    from app.services.alert_engine import _execute_sql_sync
    from app.services.analytics_engine import detect_trend, detect_anomalies_zscore
    from app.models.entities import Dataset
    ds_res = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id)) if dataset_id else None
    dataset = ds_res.scalar_one_or_none() if ds_res else None
    if not dataset:
        return {"brief": "No dataset available for brief generation.", "sections": []}

    from app.core.config import settings
    is_pg = "postgres" in settings.database_url
    month_expr = "SUBSTRING(order_date::text, 1, 7)" if is_pg else "strftime('%Y-%m', order_date)"
    # KPI: revenue last 7d vs prior 7d
    sections = []
    # 1. Executive summary
    # Try to get revenue
    try:
        sql = f'SELECT {month_expr} as period, SUM(amount) as revenue FROM "{dataset.table_name}" GROUP BY period ORDER BY period DESC LIMIT 2'
        res = await _execute_sql_sync(sql, {dataset.table_name})
        if res["success"] and len(res["rows"])>=2:
            cur = float(res["rows"][0]["revenue"] or 0)
            prev = float(res["rows"][1]["revenue"] or 0)
            delta = ((cur - prev)/prev*100) if prev else 0
            summary = f"Revenue {delta:+.1f}% vs previous period: {cur:.0f} vs {prev:.0f}."
            sections.append({"title": "Executive summary", "content": summary})
            # 2. KPI movement
            sections.append({"title": "KPI movement", "content": f"Current period {cur:.0f}, previous {prev:.0f}, delta {delta:.1f}%."})
            # Biggest wins/problems
            if delta > 0:
                sections.append({"title": "Biggest wins", "content": f"Revenue up {delta:.1f}%."})
                sections.append({"title": "Biggest problems", "content": "No major decline in revenue, check other metrics."})
            else:
                sections.append({"title": "Biggest wins", "content": "Check product winners via region break-down."})
                sections.append({"title": "Biggest problems", "content": f"Revenue down {abs(delta):.1f}% — investigate."})
        else:
            sections.append({"title": "Executive summary", "content": "Data briefing for " + dataset.name + f" ({dataset.row_count} rows)."})
    except Exception as e:
        logger.warning("brief revenue analysis failed for dataset %s: %s", dataset_id, e)
        sections.append({"title": "Executive summary", "content": f"Brief generation partial: {e}"})

    # Anomalies
    try:
        sql2 = f'SELECT {month_expr} as period, SUM(amount) as revenue FROM "{dataset.table_name}" GROUP BY period ORDER BY period'
        res2 = await _execute_sql_sync(sql2, {dataset.table_name})
        if res2["success"]:
            import pandas as pd
            vals = [float(r["revenue"]) for r in res2["rows"] if r["revenue"] is not None]
            anom = detect_anomalies_zscore(pd.Series(vals))
            if anom["count"]>0:
                sections.append({"title": "Important anomalies", "content": f"{anom['count']} anomalous periods detected (z-score)."})
            else:
                sections.append({"title": "Important anomalies", "content": "No anomalies detected."})
    except Exception as e:
        logger.warning("brief anomaly analysis failed for dataset %s: %s", dataset_id, e)

    # Add forecast, drivers etc. simplified
    sections.append({"title": "Revenue drivers", "content": "Top region/product breakdown available in dashboard."})
    sections.append({"title": "Recommended actions", "content": "Review alerts and run Data Detective for ranked findings. Investigate via chat: 'Why did revenue change?'"})
    # Format brief markdown
    md = "# Executive Business Brief\n\n"
    for s in sections:
        md += f"## {s['title']}\n{s['content']}\n\n"

    return {"brief": md, "sections": sections, "dataset": dataset.table_name, "generated_at": datetime.now(timezone.utc).isoformat()}
