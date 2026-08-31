from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, AIUsage, Feedback

router = APIRouter(prefix="/api", tags=["usage"])

@router.post("/feedback")
async def create_feedback(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    fb = Feedback(
        organization_id=org_id,
        user_id=current_user.id,
        target_type=payload.get("target_type","analysis"),
        target_id=payload.get("target_id",""),
        rating=payload.get("rating","correct"),
        reason=payload.get("reason",""),
        comment=payload.get("comment",""),
    )
    db.add(fb)
    await db.commit()
    return {"id": fb.id}

@router.get("/feedback")
async def list_feedback(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Feedback).where(Feedback.organization_id==organization_id).order_by(Feedback.created_at.desc()).limit(100))
    return [{"id": f.id, "target_type": f.target_type, "target_id": f.target_id, "rating": f.rating, "reason": f.reason, "created_at": f.created_at.isoformat()} for f in res.scalars().all()]

@router.get("/usage")
async def get_usage(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Admin only")
    # Aggregate by model/provider
    res = await db.execute(select(AIUsage).where(AIUsage.organization_id==organization_id))
    usages = res.scalars().all()
    total_tokens = sum(u.tokens_prompt + u.tokens_completion for u in usages)
    total_cost = sum(u.cost_usd for u in usages)
    by_model = {}
    for u in usages:
        by_model[u.model] = by_model.get(u.model, 0) + u.tokens_prompt + u.tokens_completion
    return {"total_tokens": total_tokens, "total_cost": round(total_cost,4), "count": len(usages), "by_model": by_model}

@router.post("/usage/log")
async def log_usage(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Internal endpoint for agent to log usage
    org_id = payload.get("organization_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="organization_id required")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    usage = AIUsage(
        organization_id=org_id,
        user_id=current_user.id,
        provider=payload.get("provider","mock"),
        model=payload.get("model","mock"),
        tokens_prompt=payload.get("tokens_prompt",0),
        tokens_completion=payload.get("tokens_completion",0),
        cost_usd=payload.get("cost_usd",0.0),
        latency_ms=payload.get("latency_ms",0),
    )
    db.add(usage)
    await db.commit()
    return {"id": usage.id}
