from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Dataset, Dashboard, Insight, Alert, MetricDefinition

router = APIRouter(prefix="/api/lineage", tags=["lineage"])

@router.get("/{dataset_id}")
async def get_lineage(dataset_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    ds = await db.execute(select(Dataset).where(Dataset.id==dataset_id))
    dataset = ds.scalar_one_or_none()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==dataset.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Build lineage from real dependencies
    # Dataset -> columns -> metrics that reference it -> dashboards that use it -> insights/alerts
    from app.models.entities import DatasetColumn
    cols = await db.execute(select(DatasetColumn).where(DatasetColumn.dataset_id==dataset_id))
    columns = cols.scalars().all()
    # Metrics that reference dataset columns (simple: expression contains column name or table)
    metrics = await db.execute(select(MetricDefinition).where(MetricDefinition.organization_id==dataset.organization_id))
    related_metrics = []
    for mm in metrics.scalars().all():
        if dataset.table_name in mm.expression or any(c.name in mm.expression for c in columns):
            related_metrics.append({"id": mm.id, "name": mm.name, "expression": mm.expression})
    # Dashboards that reference dataset (via widgets config)
    dashes = await db.execute(select(Dashboard).where(Dashboard.organization_id==dataset.organization_id))
    related_dashboards = []
    for d in dashes.scalars().all():
        # Check if layout or widgets reference dataset
        # Simplified: if dataset name in dashboard name or description
        if dataset.name.lower() in d.name.lower() or dataset.name.lower() in d.description.lower():
            related_dashboards.append({"id": d.id, "name": d.name})
        else:
            # Check widgets
            from app.models.entities import DashboardWidget
            w_res = await db.execute(select(DashboardWidget).where(DashboardWidget.dashboard_id==d.id))
            for w in w_res.scalars().all():
                if dataset.table_name in str(w.config) or dataset.name.lower() in str(w.config).lower():
                    related_dashboards.append({"id": d.id, "name": d.name})
                    break
    # Insights and alerts for dataset
    from app.models.entities import Insight, Alert
    ins_res = await db.execute(select(Insight).where(Insight.dataset_id==dataset_id))
    insights = [{"id": i.id, "title": i.title} for i in ins_res.scalars().all()]
    alert_res = await db.execute(select(Alert).where(Alert.dataset_id==dataset_id))
    alerts = [{"id": a.id, "name": a.name} for a in alert_res.scalars().all()]

    nodes = [
        {"id": dataset.id, "type": "dataset", "label": dataset.name, "table": dataset.table_name},
    ]
    for c in columns[:5]:
        nodes.append({"id": c.id, "type": "column", "label": c.name, "parent": dataset.id})
    for mm in related_metrics:
        nodes.append({"id": mm["id"], "type": "metric", "label": mm["name"], "parent": dataset.id})
    for d in related_dashboards:
        nodes.append({"id": d["id"], "type": "dashboard", "label": d["name"], "parent": dataset.id})
    for ins in insights:
        nodes.append({"id": ins["id"], "type": "insight", "label": ins["title"], "parent": dataset.id})
    for al in alerts:
        nodes.append({"id": al["id"], "type": "alert", "label": al["name"], "parent": dataset.id})

    edges = []
    for n in nodes[1:]:
        edges.append({"from": n.get("parent", dataset.id), "to": n["id"]})

    return {"dataset": {"id": dataset.id, "name": dataset.name, "table": dataset.table_name}, "nodes": nodes, "edges": edges, "counts": {"columns": len(columns), "metrics": len(related_metrics), "dashboards": len(related_dashboards), "insights": len(insights), "alerts": len(alerts)}}
