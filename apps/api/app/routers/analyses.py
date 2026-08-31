from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, SavedAnalysis, AuditLog
from app.schemas.common import SavedAnalysisCreate, SavedAnalysisOut

router = APIRouter(prefix="/api/analyses", tags=["analyses"])

@router.get("", response_model=List[SavedAnalysisOut])
async def list_analyses(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.organization_id==organization_id).order_by(desc(SavedAnalysis.created_at)))
    return res.scalars().all()

@router.post("", response_model=SavedAnalysisOut)
async def create_analysis(payload: SavedAnalysisCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Allow analyst+
    mem = (await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))).scalar_one_or_none()
    if mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    sa = SavedAnalysis(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        dataset_id=payload.dataset_id,
        conversation_id=payload.conversation_id,
        title=payload.title,
        question=payload.question,
        sql=payload.sql,
        filters=payload.filters,
        chart_spec=payload.chart_spec,
        evidence=payload.evidence,
        result=payload.result,
    )
    db.add(sa)
    db.add(AuditLog(organization_id=payload.organization_id, user_id=current_user.id, action="analysis.save", resource_type="analysis", resource_id=sa.id, detail={"title": payload.title}))
    await db.commit()
    await db.refresh(sa)
    return sa

@router.get("/history/list")
async def history(organization_id: str, days: int = 30, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.organization_id==organization_id).order_by(desc(SavedAnalysis.updated_at)))
    return res.scalars().all()

@router.get("/{analysis_id}", response_model=SavedAnalysisOut)
async def get_analysis(analysis_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.id==analysis_id))
    sa = res.scalar_one_or_none()
    if not sa:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==sa.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # increment view
    sa.view_count += 1
    sa.last_run_at = datetime.now(timezone.utc)
    await db.commit()
    return sa

@router.post("/{analysis_id}/run")
async def rerun_analysis(analysis_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.id==analysis_id))
    sa = res.scalar_one_or_none()
    if not sa:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==sa.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Re-execute SQL deterministically
    from app.models.entities import Dataset
    from app.services.alert_engine import _execute_sql_sync
    if sa.dataset_id:
        ds_res = await db.execute(select(Dataset).where(Dataset.id==sa.dataset_id))
        ds = ds_res.scalar_one_or_none()
        if ds and sa.sql:
            exec_res = await _execute_sql_sync(sa.sql, {ds.table_name})
            if exec_res["success"]:
                sa.result = {"rows": exec_res["rows"][:100], "columns": exec_res["columns"]}
                sa.evidence = {**sa.evidence, "rerun_at": datetime.now(timezone.utc).isoformat(), "duration_ms": exec_res["duration_ms"]}
                sa.last_run_at = datetime.now(timezone.utc)
                sa.view_count += 1
                await db.commit()
                return {"success": True, "result": sa.result, "evidence": sa.evidence}
            else:
                raise HTTPException(status_code=400, detail=exec_res["error"])
    return {"success": True, "result": sa.result}

@router.delete("/{analysis_id}")
async def delete_analysis(analysis_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.id==analysis_id))
    sa = res.scalar_one_or_none()
    if not sa:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==sa.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or (sa.created_by != current_user.id and mem.role not in ("owner","admin")):
        raise HTTPException(status_code=403, detail="Forbidden")
    await db.delete(sa)
    await db.commit()
    return {"deleted": True}
