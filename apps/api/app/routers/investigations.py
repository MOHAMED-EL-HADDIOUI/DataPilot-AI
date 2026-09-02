from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Investigation, InvestigationStep, Dataset
import uuid

router = APIRouter(prefix="/api/investigations", tags=["investigations"])

@router.post("", response_model=dict)
async def create_investigation(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    question = payload.get("question", "")
    dataset_id = payload.get("dataset_id")
    if not org_id or not question:
        raise HTTPException(status_code=400, detail="organization_id and question required")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Auto-pick dataset if not provided
    if not dataset_id:
        res = await db.execute(select(Dataset).where(Dataset.organization_id==org_id).order_by(desc(Dataset.row_count)).limit(1))
        ds = res.scalars().first()
        dataset_id = ds.id if ds else None
    inv = Investigation(organization_id=org_id, created_by=current_user.id, dataset_id=dataset_id, question=question, status="running", trust_score="MEDIUM")
    db.add(inv)
    await db.flush()
    # Run durable investigation steps deterministically
    from app.services.alert_engine import _execute_sql_sync
    from app.core.config import settings
    is_pg = "postgres" in settings.database_url
    month_expr = "SUBSTRING(order_date::text, 1, 7)" if is_pg else "strftime('%Y-%m', order_date)"
    dataset = None
    if dataset_id:
        ds_res = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==org_id))
        dataset = ds_res.scalar_one_or_none()
    table = dataset.table_name if dataset else "orders"
    steps = []
    # Step 1: time trend
    sql1 = f'SELECT {month_expr} as period, SUM(amount) as revenue FROM "{table}" GROUP BY period ORDER BY period'
    res1 = await _execute_sql_sync(sql1, {table})
    finding1 = f"Trend: {len(res1['rows'])} periods, revenue analyzed" if res1["success"] else f"Failed: {res1.get('error')}"
    steps.append({"order":1, "title":"Analyze time trend", "sql": sql1, "evidence": res1, "finding": finding1})
    # Step 2: regions
    sql2 = f'SELECT region, SUM(amount) as revenue FROM "{table}" GROUP BY region ORDER BY revenue DESC'
    res2 = await _execute_sql_sync(sql2, {table})
    finding2 = f"Top region {res2['rows'][0]['region']} {res2['rows'][0]['revenue']:.0f}" if res2["success"] and res2["rows"] else "No region data"
    steps.append({"order":2, "title":"Compare regions", "sql": sql2, "evidence": res2, "finding": finding2})
    # Step 3: products
    sql3 = f'SELECT product, SUM(amount) as revenue FROM "{table}" GROUP BY product ORDER BY revenue DESC'
    res3 = await _execute_sql_sync(sql3, {table})
    finding3 = f"Top product {res3['rows'][0]['product']}" if res3["success"] and res3["rows"] else "No product"
    steps.append({"order":3, "title":"Compare products", "sql": sql3, "evidence": res3, "finding": finding3})
    # Step 4: segments
    sql4 = f'SELECT segment, SUM(amount) as revenue FROM "{table}" GROUP BY segment ORDER BY revenue DESC'
    res4 = await _execute_sql_sync(sql4, {table})
    finding4 = f"Segments: {', '.join([r['segment'] for r in res4['rows'][:3]])}" if res4["success"] else "No segment"
    steps.append({"order":4, "title":"Compare segments", "sql": sql4, "evidence": res4, "finding": finding4})
    # Persist steps
    for s in steps:
        step = InvestigationStep(investigation_id=inv.id, step_order=s["order"], title=s["title"], sql=s["sql"], evidence=s["evidence"], finding=s["finding"])
        db.add(step)
    # Trust score deterministic
    trust = "HIGH" if all(r["success"] for r in [res1,res2,res3,res4]) else "MEDIUM"
    if not res1["success"]:
        trust = "LOW"
    inv.trust_score = trust
    inv.status = "completed"
    await db.commit()
    await db.refresh(inv)
    return {"id": inv.id, "question": inv.question, "trust_score": trust, "steps": steps, "status": "completed"}

@router.get("", response_model=List[dict])
async def list_investigations(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Investigation).where(Investigation.organization_id==organization_id).order_by(desc(Investigation.created_at)))
    return [{"id": x.id, "question": x.question, "status": x.status, "trust_score": x.trust_score, "created_at": x.created_at.isoformat()} for x in res.scalars().all()]

@router.get("/{investigation_id}")
async def get_investigation(investigation_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Investigation).where(Investigation.id==investigation_id))
    inv = res.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==inv.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    steps_res = await db.execute(select(InvestigationStep).where(InvestigationStep.investigation_id==investigation_id).order_by(InvestigationStep.step_order))
    steps = steps_res.scalars().all()
    # Evidence graph
    nodes = [{"id": inv.id, "type": "question", "label": inv.question[:60]}]
    edges = []
    for s in steps:
        nodes.append({"id": s.id, "type": "analysis", "label": s.title})
        edges.append({"from": inv.id, "to": s.id})
    return {
        "id": inv.id,
        "question": inv.question,
        "trust_score": inv.trust_score,
        "status": inv.status,
        "steps": [{"id": s.id, "order": s.step_order, "title": s.title, "sql": s.sql, "finding": s.finding, "evidence": s.evidence} for s in steps],
        "evidence_graph": {"nodes": nodes, "edges": edges},
        "created_at": inv.created_at.isoformat(),
    }
