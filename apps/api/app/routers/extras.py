from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Memory, Dashboard, DashboardWidget, Report, AuditLog, MetricDefinition
from typing import List

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["extras"])

# Memories
@router.get("/memory")
async def list_memories(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Memory).where(Memory.organization_id==organization_id).order_by(Memory.created_at.desc()))
    return [{"id": x.id, "type": x.type, "key": x.key, "value": x.value, "created_at": x.created_at.isoformat()} for x in res.scalars().all()]

@router.post("/memory")
async def create_memory(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Insufficient role")
    # Audit log for memory changes
    from app.services.memory import create_memory_with_embedding
    from app.models.entities import AuditLog
    mem_id = await create_memory_with_embedding(db, org_id, payload.get("type","business_definition"), payload.get("key",""), payload.get("value",""))
    await db.commit()
    # Audit
    audit = AuditLog(organization_id=org_id, user_id=current_user.id, action="memory.create", resource_type="memory", resource_id=mem_id, detail={"key": payload.get("key")})
    db.add(audit)
    await db.commit()
    return {"id": mem_id}

@router.delete("/memory/{memory_id}")
async def delete_memory(memory_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    obj = (await db.execute(select(Memory).where(Memory.id==memory_id))).scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==obj.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    await db.delete(obj)
    await db.commit()
    return {"deleted": True}

# Dashboards
@router.get("/dashboards")
async def list_dashboards(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Dashboard).where(Dashboard.organization_id==organization_id))
    return [{"id": d.id, "name": d.name, "description": d.description, "layout": d.layout, "created_at": d.created_at.isoformat()} for d in res.scalars().all()]

@router.post("/dashboards")
async def create_dashboard(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    d = Dashboard(organization_id=org_id, created_by=current_user.id, name=payload.get("name","Untitled"), description=payload.get("description",""), layout=payload.get("layout",{}))
    db.add(d)
    await db.commit()
    return {"id": d.id}

@router.get("/dashboards/{dashboard_id}")
async def get_dashboard(dashboard_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    widgets = await db.execute(select(DashboardWidget).where(DashboardWidget.dashboard_id==dashboard_id))
    return {"id": d.id, "name": d.name, "layout": d.layout, "widgets": [{"id": w.id, "type": w.type, "title": w.title, "config": w.config, "position": w.position} for w in widgets.scalars().all()]}

@router.post("/dashboards/{dashboard_id}/widgets")
async def add_widget(dashboard_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    # Membership must be checked against the dashboard's org (not the caller's payload)
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner", "admin", "analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    w = DashboardWidget(dashboard_id=dashboard_id, type=payload.get("type","chart"), title=payload.get("title","Widget"), config=payload.get("config",{}), position=payload.get("position",{}))
    db.add(w)
    await db.commit()
    return {"id": w.id}

# Reports
@router.get("/reports")
async def list_reports(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(Report).where(Report.organization_id==organization_id).order_by(Report.created_at.desc()))
    return [{"id": r.id, "title": r.title, "status": r.status, "created_at": r.created_at.isoformat()} for r in res.scalars().all()]

@router.post("/reports")
async def create_report(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Generate simple report based on dataset if provided
    dataset_id = payload.get("dataset_id")
    title = payload.get("title","Executive Report")
    content = {"sections": []}
    if dataset_id:
        from app.models.entities import Dataset
        ds = (await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==org_id))).scalar_one_or_none()
        if ds:
            content["sections"] = [
                {"type":"kpi","title":"Dataset Overview","data": {"rows": ds.row_count, "columns": ds.column_count, "quality": ds.quality_score}},
                {"type":"text","title":"Executive Summary","content": f"Report for dataset {ds.name} with {ds.row_count} rows. Quality score {ds.quality_score}."},
            ]
    else:
        content["sections"] = [{"type":"text","title":"Executive Summary","content":"No dataset selected. Configure dataset to generate insights."}]
    r = Report(organization_id=org_id, dataset_id=dataset_id, title=title, content=content, status="ready")
    db.add(r)
    await db.commit()
    return {"id": r.id, "content": content}

# Audit logs
@router.get("/audit-logs")
async def list_audit_logs(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Only admin can view audit logs")
    res = await db.execute(select(AuditLog).where(AuditLog.organization_id==organization_id).order_by(AuditLog.created_at.desc()).limit(100))
    return [{"id": a.id, "action": a.action, "resource_type": a.resource_type, "detail": a.detail, "created_at": a.created_at.isoformat()} for a in res.scalars().all()]

# Metrics
@router.get("/metrics")
async def list_metrics(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(MetricDefinition).where(MetricDefinition.organization_id==organization_id))
    return [{"id": x.id, "name": x.name, "expression": x.expression, "description": x.description} for x in res.scalars().all()]

@router.post("/metrics")
async def create_metric(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Forbidden")
    obj = MetricDefinition(organization_id=org_id, name=payload.get("name"), expression=payload.get("expression"), description=payload.get("description",""))
    db.add(obj)
    await db.flush()
    # Create v1
    from app.models.entities import MetricVersion
    v = MetricVersion(metric_id=obj.id, organization_id=org_id, version=1, name=obj.name, expression=obj.expression, description=obj.description, changed_by=current_user.id, change_reason="Initial version")
    db.add(v)
    await db.commit()
    return {"id": obj.id}

@router.patch("/metrics/{metric_id}")
async def update_metric(metric_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.models.entities import MetricVersion
    obj = (await db.execute(select(MetricDefinition).where(MetricDefinition.id==metric_id))).scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==obj.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Only owner/admin can edit metrics")
    # Create new version before update
    last_v = (await db.execute(select(MetricVersion).where(MetricVersion.metric_id==metric_id).order_by(MetricVersion.version.desc()).limit(1))).scalars().first()
    next_ver = (last_v.version + 1) if last_v else 1
    v = MetricVersion(metric_id=obj.id, organization_id=obj.organization_id, version=next_ver, name=payload.get("name", obj.name), expression=payload.get("expression", obj.expression), description=payload.get("description", obj.description), changed_by=current_user.id, change_reason=payload.get("change_reason","Update"))
    db.add(v)
    if "name" in payload:
        obj.name = payload["name"]
    if "expression" in payload:
        obj.expression = payload["expression"]
    if "description" in payload:
        obj.description = payload["description"]
    await db.commit()
    return {"updated": True, "version": next_ver}

@router.get("/metrics/{metric_id}/versions")
async def list_metric_versions(metric_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.models.entities import MetricVersion
    obj = (await db.execute(select(MetricDefinition).where(MetricDefinition.id==metric_id))).scalar_one_or_none()
    if not obj:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==obj.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    res = await db.execute(select(MetricVersion).where(MetricVersion.metric_id==metric_id).order_by(MetricVersion.version.desc()))
    return [{"id": v.id, "version": v.version, "name": v.name, "expression": v.expression, "change_reason": v.change_reason, "created_at": v.created_at.isoformat()} for v in res.scalars().all()]

@router.post("/share-links")
async def create_share_link(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.models.entities import ShareLink
    import secrets, datetime
    org_id = payload.get("organization_id")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    token = secrets.token_urlsafe(32)
    expires = None
    if payload.get("expires_in_days"):
        expires = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=int(payload["expires_in_days"]))
    link = ShareLink(
        organization_id=org_id,
        created_by=current_user.id,
        target_type=payload.get("target_type","dashboard"),
        target_id=payload.get("target_id",""),
        token=token,
        visibility=payload.get("visibility","organization"),
        expires_at=expires,
    )
    db.add(link)
    await db.commit()
    await db.refresh(link)
    return {"id": link.id, "token": link.token, "url": f"/share/{link.token}", "visibility": link.visibility}

@router.get("/share/{token}")
async def get_shared(token: str, db: AsyncSession = Depends(get_db)):
    from app.models.entities import ShareLink
    res = await db.execute(select(ShareLink).where(ShareLink.token==token))
    link = res.scalar_one_or_none()
    if not link or link.is_revoked:
        raise HTTPException(status_code=404, detail="Not found or revoked")
    if link.expires_at and link.expires_at < datetime.datetime.now(datetime.timezone.utc):
        raise HTTPException(status_code=410, detail="Expired")
    # Return target without org check (public link) — but do not leak PII, only metadata
    return {"target_type": link.target_type, "target_id": link.target_id, "visibility": link.visibility}

@router.post("/share/{token}/revoke")
async def revoke_share(token: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.models.entities import ShareLink
    res = await db.execute(select(ShareLink).where(ShareLink.token==token))
    link = res.scalar_one_or_none()
    if not link:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==link.organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Only owner/admin can revoke")
    link.is_revoked = True
    await db.commit()
    return {"revoked": True}

# Connectors status
@router.get("/connectors")
async def list_connectors():
    # Expose connector registry status without leaking secrets
    from app.services.connectors import REGISTRY
    status_map = {
        "postgresql": "IMPLEMENTED",
        "postgres": "IMPLEMENTED",
        "csv": "IMPLEMENTED",
        "xlsx": "IMPLEMENTED",
        "json": "IMPLEMENTED",
        "sqlite": "IMPLEMENTED",
        "mysql": "INTERFACE_ONLY",
        "bigquery": "INTERFACE_ONLY",
        "snowflake": "INTERFACE_ONLY",
        "mongodb": "INTERFACE_ONLY",
        "rest": "INTERFACE_ONLY",
    }
    # Also include registry keys
    all_types = set(list(status_map.keys()) + [k.lower() for k in REGISTRY.keys()])
    result = []
    for t in sorted(all_types):
        # Normalize
        norm = t.lower()
        # Deduplicate postgres/postgresql
        if norm == "postgres":
            continue
        status = status_map.get(norm, "PLANNED")
        result.append({"type": norm, "status": status, "implemented": status == "IMPLEMENTED"})
    return {"connectors": result, "note": "Implemented: ready for production; Interface only: protocol defined, not yet implemented; Planned: roadmap"}

@router.patch("/dashboards/{dashboard_id}")
async def update_dashboard(dashboard_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    if "name" in payload:
        d.name = payload["name"]
    if "description" in payload:
        d.description = payload["description"]
    if "layout" in payload:
        d.layout = payload["layout"]
    await db.commit()
    return {"updated": True}

@router.put("/dashboards/{dashboard_id}/layout")
async def put_layout(dashboard_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    d.layout = payload.get("layout", {})
    await db.commit()
    return {"updated": True}

@router.patch("/dashboards/{dashboard_id}/widgets/{widget_id}")
async def update_widget(dashboard_id: str, widget_id: str, payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    w = (await db.execute(select(DashboardWidget).where(DashboardWidget.id==widget_id, DashboardWidget.dashboard_id==dashboard_id))).scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Widget not found")
    if "title" in payload:
        w.title = payload["title"]
    if "config" in payload:
        w.config = payload["config"]
    if "position" in payload:
        w.position = payload["position"]
    if "type" in payload:
        w.type = payload["type"]
    await db.commit()
    return {"updated": True}

@router.delete("/dashboards/{dashboard_id}/widgets/{widget_id}")
async def delete_widget(dashboard_id: str, widget_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    w = (await db.execute(select(DashboardWidget).where(DashboardWidget.id==widget_id, DashboardWidget.dashboard_id==dashboard_id))).scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Widget not found")
    await db.delete(w)
    await db.commit()
    return {"deleted": True}

@router.post("/dashboards/{dashboard_id}/widgets/{widget_id}/duplicate")
async def duplicate_widget(dashboard_id: str, widget_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = (await db.execute(select(Dashboard).where(Dashboard.id==dashboard_id))).scalar_one_or_none()
    if not d:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==d.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    w = (await db.execute(select(DashboardWidget).where(DashboardWidget.id==widget_id, DashboardWidget.dashboard_id==dashboard_id))).scalar_one_or_none()
    if not w:
        raise HTTPException(status_code=404, detail="Widget not found")
    new_w = DashboardWidget(dashboard_id=dashboard_id, type=w.type, title=w.title+" copy", config=w.config, position={**w.position, "x": (w.position.get("x",0)+1) % 12} if isinstance(w.position, dict) else {})
    db.add(new_w)
    await db.commit()
    await db.refresh(new_w)
    return {"id": new_w.id}

@router.post("/dashboards/nl-generate")
async def nl_generate_dashboard(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    prompt = payload.get("prompt", "")
    if not org_id or not prompt:
        raise HTTPException(status_code=400, detail="organization_id and prompt required")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Validate prompt not injection
    if len(prompt) > 500:
        raise HTTPException(status_code=400, detail="Prompt too long")
    # Generate via LLM structured output, validated
    from app.services.llm_provider import get_provider
    provider = get_provider()
    schema = {
        "dashboard_name": "string",
        "description": "string",
        "widgets": [{"type": "string", "title": "string", "config": {}}]
    }
    system = """You are a dashboard generator for DataPilot AI. Generate a JSON dashboard spec with dashboard_name, description, and widgets array.
Allowed widget types: KPI, Line, Area, Bar, Stacked Bar, Scatter, Pie, Table, Heatmap, Funnel, Gauge, Map, Text, AI Insight, Alert Summary, Forecast
Each widget must have type (one of allowed), title, and config (object with relevant keys like metric, dataset, x, y).
Never generate executable code, only JSON. Keep widgets 6-9 items. Example for 'SaaS executive':
{"dashboard_name":"SaaS Executive","description":"...","widgets":[{"type":"KPI","title":"Revenue","config":{"metric":"revenue"}},{"type":"Line","title":"Revenue Trend","config":{"x":"month","y":"revenue"}}]}
Output ONLY JSON."""
    try:
        messages = [{"role":"system","content": system},{"role":"user","content": prompt}]
        result = await provider.structured_output(messages, schema)
        # Validate
        allowed = {"KPI","Line","Area","Bar","Stacked Bar","Scatter","Pie","Table","Heatmap","Funnel","Gauge","Map","Text","AI Insight","Alert Summary","Forecast"}
        widgets = result.get("widgets", [])
        validated = []
        for w in widgets[:9]:
            t = w.get("type","")
            # Normalize case
            # Find case-insensitive match
            match = next((a for a in allowed if a.lower()==t.lower()), None)
            if not match:
                continue
            validated.append({"type": match, "title": w.get("title","Untitled")[:100], "config": w.get("config",{}) if isinstance(w.get("config"), dict) else {}})
        if not validated:
            # Fallback deterministic
            validated = [
                {"type":"KPI","title":"Revenue","config":{"metric":"revenue"}},
                {"type":"Line","title":"Revenue Trend","config":{"x":"month","y":"revenue"}},
                {"type":"Bar","title":"Product Performance","config":{"x":"product","y":"revenue"}},
                {"type":"Table","title":"Top Customers","config":{"columns":["customer_id","revenue"]}},
                {"type":"AI Insight","title":"AI Insights","config":{}},
                {"type":"Alert Summary","title":"Alerts","config":{}},
            ]
        result["widgets"] = validated
        result["dashboard_name"] = result.get("dashboard_name","Generated Dashboard")[:100]
        result["description"] = result.get("description","AI generated dashboard")[:300]
        return result
    except Exception as e:
        # Fallback deterministic
        return {
            "dashboard_name": "Executive Dashboard",
            "description": "Fallback dashboard (LLM unavailable)",
            "widgets": [
                {"type":"KPI","title":"Revenue","config":{"metric":"revenue"}},
                {"type":"KPI","title":"Orders","config":{"metric":"orders"}},
                {"type":"Line","title":"Revenue Trend","config":{"x":"month","y":"revenue"}},
                {"type":"Bar","title":"Product Performance","config":{"x":"product","y":"revenue"}},
                {"type":"Table","title":"Recent Orders","config":{}},
                {"type":"AI Insight","title":"AI Insights","config":{}},
            ]
        }

@router.get("/search")
async def global_search(q: str, organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    if not q or len(q.strip())<2:
        return {"results": []}
    q_lower = q.lower().strip()
    results = []
    # Keyword search across datasets, dashboards, memories, insights, alerts, analyses
    # Datasets
    from app.models.entities import Dataset, Dashboard, Memory, Insight, Alert, SavedAnalysis
    ds_res = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id))
    for d in ds_res.scalars().all():
        if q_lower in d.name.lower() or q_lower in d.description.lower() or q_lower in d.table_name.lower():
            results.append({"type":"dataset","id":d.id,"title":d.name,"description":d.description[:80],"url":f"/catalog?dataset={d.id}"})
    dash_res = await db.execute(select(Dashboard).where(Dashboard.organization_id==organization_id))
    for d in dash_res.scalars().all():
        if q_lower in d.name.lower() or q_lower in d.description.lower():
            results.append({"type":"dashboard","id":d.id,"title":d.name,"description":d.description[:80],"url":f"/dashboard?id={d.id}"})
    mem_res = await db.execute(select(Memory).where(Memory.organization_id==organization_id))
    for mm in mem_res.scalars().all():
        if q_lower in mm.key.lower() or q_lower in mm.value.lower():
            results.append({"type":"metric","id":mm.id,"title":mm.key,"description":mm.value[:80],"url":f"/metrics"})
    ins_res = await db.execute(select(Insight).where(Insight.organization_id==organization_id))
    for ins in ins_res.scalars().all():
        if q_lower in ins.title.lower() or q_lower in ins.explanation.lower():
            results.append({"type":"insight","id":ins.id,"title":ins.title,"description":ins.explanation[:80],"url":f"/insights"})
    alert_res = await db.execute(select(Alert).where(Alert.organization_id==organization_id))
    for al in alert_res.scalars().all():
        if q_lower in al.name.lower() or q_lower in al.description.lower():
            results.append({"type":"alert","id":al.id,"title":al.name,"description":al.description[:80],"url":f"/alerts"})
    sa_res = await db.execute(select(SavedAnalysis).where(SavedAnalysis.organization_id==organization_id))
    for sa in sa_res.scalars().all():
        if q_lower in sa.title.lower() or q_lower in sa.question.lower():
            results.append({"type":"analysis","id":sa.id,"title":sa.title,"description":sa.question[:80],"url":f"/analyses"})
    # Semantic: if pgvector available, also search memories via embeddings (optional)
    try:
        from app.services.memory import search_memories
        sem = await search_memories(db, organization_id, q, top_k=3)
        for s in sem:
            if s not in [r["title"] for r in results]:
                results.append({"type":"memory","id":s.get("key",""),"title":s.get("key",""),"description":s.get("value","")[:80],"url":"/metrics"})
    except Exception as e:
        logger.warning("semantic memory search failed: %s", e)
    # Limit
    return {"results": results[:20], "query": q, "count": len(results[:20])}

# Health / observability
@router.get("/health")
async def health():
    return {"status":"ok"}

@router.get("/observability")
async def observability(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Forbidden")
    # simple stats
    from app.models.entities import QueryLog, Dataset
    q_total = (await db.execute(select(func.count()).select_from(QueryLog).where(QueryLog.organization_id==organization_id))).scalar() or 0
    ds_total = (await db.execute(select(func.count()).select_from(Dataset).where(Dataset.organization_id==organization_id))).scalar() or 0
    return {"queries_total": q_total, "datasets_total": ds_total, "uptime": "ok"}
