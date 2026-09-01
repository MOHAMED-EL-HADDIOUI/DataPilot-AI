from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Dataset, Dashboard, Alert, Insight, MetricDefinition
from app.schemas.common import ChatRequest

router = APIRouter(prefix="/api/copilot", tags=["copilot"])

async def assemble_context(db: AsyncSession, user: User, organization_id: str, page: str = None, dataset_id: str = None, dashboard_id: str = None, filters: dict = None):
    # Verify membership
    m = await db.execute(select(Membership).where(Membership.user_id==user.id, Membership.organization_id==organization_id))
    mem = m.scalar_one_or_none()
    if not mem:
        raise HTTPException(status_code=403, detail="Forbidden")
    # Dataset
    dataset = None
    if dataset_id:
        ds = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==organization_id))
        dataset = ds.scalar_one_or_none()
    # If no dataset, pick most relevant (first)
    if not dataset:
        ds = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id).order_by(desc(Dataset.row_count)).limit(1))
        dataset = ds.scalars().first()
    # Dashboard
    dashboard = None
    if dashboard_id:
        d = await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id, Dashboard.organization_id==organization_id))
        dashboard = d.scalar_one_or_none()
    # Metrics
    metrics_res = await db.execute(select(MetricDefinition).where(MetricDefinition.organization_id==organization_id).limit(10))
    metrics = [{"id": x.id, "name": x.name, "expression": x.expression} for x in metrics_res.scalars().all()]
    # Recent insights
    from app.models.entities import Insight
    ins_res = await db.execute(select(Insight).where(Insight.organization_id==organization_id).order_by(desc(Insight.created_at)).limit(5))
    insights = [{"id": x.id, "title": x.title, "severity": x.severity} for x in ins_res.scalars().all()]
    # Active alerts
    alerts_res = await db.execute(select(Alert).where(Alert.organization_id==organization_id, Alert.status=="ACTIVE").order_by(desc(Alert.created_at)).limit(5))
    alerts = [{"id": x.id, "name": x.name, "severity": x.severity} for x in alerts_res.scalars().all()]
    # Recent analyses
    from app.models.entities import SavedAnalysis
    sa_res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.organization_id==organization_id).order_by(desc(SavedAnalysis.created_at)).limit(3))
    recent = [{"id": x.id, "title": x.title} for x in sa_res.scalars().all()]
    # Permissions
    permissions = {"role": mem.role, "can_query": mem.role in ("owner","admin","analyst"), "can_write": mem.role in ("owner","admin")}

    return {
        "organization": {"id": organization_id, "role": mem.role},
        "user": {"id": user.id, "email": user.email},
        "page": page or "unknown",
        "dataset": {"id": dataset.id, "name": dataset.name, "table": dataset.table_name, "row_count": dataset.row_count} if dataset else None,
        "dashboard": {"id": dashboard.id, "name": dashboard.name} if dashboard else None,
        "filters": filters or {},
        "metrics": metrics,
        "alerts": alerts,
        "insights": insights,
        "recent_analyses": recent,
        "permissions": permissions,
    }

@router.post("/context")
async def get_context(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="organization_id required")
    ctx = await assemble_context(db, current_user, org_id, payload.get("page"), payload.get("dataset_id"), payload.get("dashboard_id"), payload.get("filters"))
    return ctx

@router.post("/chat")
async def copilot_chat(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    message = payload.get("message", "")
    if not org_id or not message:
        raise HTTPException(status_code=400, detail="organization_id and message required")
    # Assemble context
    ctx = await assemble_context(db, current_user, org_id, payload.get("page"), payload.get("dataset_id"), payload.get("dashboard_id"), payload.get("filters"))
    # Build context-aware prompt
    ctx_text = f"Page: {ctx['page']}\nDataset: {ctx['dataset']['name'] if ctx['dataset'] else 'none'} ({ctx['dataset']['row_count'] if ctx['dataset'] else 0} rows)\nMetrics: {', '.join([m['name'] for m in ctx['metrics']]) or 'none'}\nRecent alerts: {', '.join([a['name'] for a in ctx['alerts']]) or 'none'}\nRecent insights: {', '.join([i['title'] for i in ctx['insights']]) or 'none'}\nRole: {ctx['permissions']['role']}"
    # If on dashboard and user asks "Why is this KPI down?" — we need to interpret
    # For now, delegate to existing agent with enriched prompt
    from app.services.agent import AgentOrchestrator
    orchestrator = AgentOrchestrator(db)
    enriched = f"Context:\n{ctx_text}\n\nUser question (context-aware): {message}\n\nIf the user refers to 'this KPI' or 'this dataset', use the context dataset. If they ask about alerts, summarize active alerts. If about data quality, inspect dataset."
    # Use the context dataset for agent
    dataset_id = ctx["dataset"]["id"] if ctx["dataset"] else None
    result = await orchestrator.run(enriched, org_id, dataset_id)
    # Add trust score and evidence graph
    evidence = result.get("evidence", {})
    # Trust score deterministic
    score = "HIGH"
    if not evidence.get("sql") or evidence.get("rows_analyzed", 0) == 0:
        score = "LOW"
    elif "forecast" in str(evidence):
        score = "MEDIUM"
    if "insufficient" in result.get("content","").lower():
        score = "INSUFFICIENT EVIDENCE"
    # Evidence graph
    evidence_graph = {
        "nodes": [
            {"id": "question", "type": "question", "label": message},
            {"id": "dataset", "type": "dataset", "label": ctx["dataset"]["name"] if ctx["dataset"] else "none"},
            {"id": "query", "type": "query", "label": evidence.get("sql","")[:60]},
            {"id": "evidence", "type": "evidence", "label": f"{evidence.get('rows_analyzed',0)} rows"},
        ],
        "edges": [{"from":"question","to":"dataset"},{"from":"dataset","to":"query"},{"from":"query","to":"evidence"}]
    }
    return {
        "content": result.get("content"),
        "trace": result.get("trace"),
        "chart": result.get("chart"),
        "sql": result.get("sql"),
        "evidence": evidence,
        "evidence_graph": evidence_graph,
        "trust_score": score,
        "context": ctx,
    }
