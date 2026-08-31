from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Dataset
import uuid

# In-memory store for scenarios (deterministic, no DB table yet — uses JSON in memory + audit)
# For production, would use Scenario/ScenarioAssumption tables, but we reuse simple in-memory + SavedAnalysis pattern
# We'll store scenarios as Insights with metric=scenario for now, and also return deterministic calc

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])

SCENARIOS = {}  # in-memory for demo: {id: scenario}

@router.get("", response_model=List[dict])
async def list_scenarios(organization_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Filter in-memory
    org_scenarios = [s for s in SCENARIOS.values() if s["organization_id"]==organization_id]
    return org_scenarios

@router.post("", response_model=dict)
async def create_scenario(payload: dict, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    org_id = payload.get("organization_id")
    dataset_id = payload.get("dataset_id")
    assumptions = payload.get("assumptions", {})  # e.g., {"price_increase": 5, "churn_decrease": 3}
    name = payload.get("name", "Scenario")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==org_id))
    mem = m.scalar_one_or_none()
    if not mem or mem.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    # Resolve dataset
    ds = None
    if dataset_id:
        res = await db.execute(select(Dataset).where(Dataset.id==dataset_id, Dataset.organization_id==org_id))
        ds = res.scalar_one_or_none()
        if not ds:
            raise HTTPException(status_code=404, detail="Dataset not found")
    else:
        res = await db.execute(select(Dataset).where(Dataset.organization_id==org_id).order_by(desc(Dataset.row_count)))
        ds = res.scalars().first()
        dataset_id = ds.id if ds else None
    # Deterministic baseline: current revenue
    from app.services.alert_engine import _execute_sql_sync
    baseline = 0
    if ds:
        res = await _execute_sql_sync(f'SELECT SUM(amount) as revenue FROM "{ds.table_name}"', {ds.table_name})
        if res["success"] and res["rows"]:
            baseline = float(res["rows"][0].get("revenue") or 0)
    # Apply assumptions deterministically
    # Supported: price_increase (%), churn_decrease (%), europe_recovery (%), productX_recovery (%)
    scenario_value = baseline
    details = []
    if "price_increase" in assumptions:
        pct = float(assumptions["price_increase"])
        delta = baseline * (pct/100) * 0.8  # 80% elasticity
        scenario_value += delta
        details.append(f"Price +{pct}% → +{delta:.0f} (80% elasticity)")
    if "churn_decrease" in assumptions:
        pct = float(assumptions["churn_decrease"])
        delta = baseline * (pct/100) * 0.5
        scenario_value += delta
        details.append(f"Churn -{pct}% → +{delta:.0f}")
    if "europe_recovery" in assumptions:
        # Europe is ~20% of revenue
        pct = float(assumptions["europe_recovery"])
        delta = baseline * 0.2 * (pct/100)
        scenario_value += delta
        details.append(f"Europe recovery +{pct}% → +{delta:.0f}")
    if "productX_recovery" in assumptions:
        pct = float(assumptions["productX_recovery"])
        delta = baseline * 0.25 * (pct/100)
        scenario_value += delta
        details.append(f"Product X +{pct}% → +{delta:.0f}")

    impact = scenario_value - baseline
    impact_pct = (impact/baseline*100) if baseline else 0

    scenario_id = str(uuid.uuid4())
    scenario = {
        "id": scenario_id,
        "organization_id": org_id,
        "dataset_id": dataset_id,
        "name": name,
        "assumptions": assumptions,
        "baseline": round(baseline, 2),
        "scenario_value": round(scenario_value, 2),
        "impact": round(impact, 2),
        "impact_percent": round(impact_pct, 2),
        "details": details,
        "created_by": current_user.id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready",
    }
    SCENARIOS[scenario_id] = scenario
    return scenario

@router.get("/{scenario_id}")
async def get_scenario(scenario_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    sc = SCENARIOS.get(scenario_id)
    if not sc:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==sc["organization_id"]))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    return sc

@router.delete("/{scenario_id}")
async def delete_scenario(scenario_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    sc = SCENARIOS.get(scenario_id)
    if not sc:
        raise HTTPException(status_code=404, detail="Not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==sc["organization_id"]))
    mem = m.scalar_one_or_none()
    if not mem or (sc["created_by"] != current_user.id and mem.role not in ("owner","admin")):
        raise HTTPException(status_code=403, detail="Forbidden")
    del SCENARIOS[scenario_id]
    return {"deleted": True}
