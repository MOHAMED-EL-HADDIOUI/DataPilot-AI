from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import datetime, timezone, timedelta
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Membership, Alert, AlertEvent, Dataset, AuditLog
from app.schemas.common import AlertCreate, AlertUpdate, AlertOut, AlertEventOut
from app.services.alert_engine import evaluate_alert, generate_ai_explanation
import logging
import uuid

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

def _check_membership(membership, allowed_roles=None):
    if not membership:
        raise HTTPException(status_code=403, detail="Not member")
    if allowed_roles and membership.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Insufficient role")

@router.get("", response_model=List[AlertOut])
async def list_alerts(organization_id: str, status: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
    membership = m.scalar_one_or_none()
    if not membership:
        raise HTTPException(status_code=403, detail="Forbidden")
    q = select(Alert).where(Alert.organization_id==organization_id).order_by(desc(Alert.created_at))
    if status:
        q = q.where(Alert.status==status)
    res = await db.execute(q)
    return res.scalars().all()

@router.post("", response_model=AlertOut)
async def create_alert(payload: AlertCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==payload.organization_id))
    membership = m.scalar_one_or_none()
    if not membership or membership.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    # Validate dataset exists and org matches
    ds = await db.execute(select(Dataset).where(Dataset.id==payload.dataset_id, Dataset.organization_id==payload.organization_id))
    if not ds.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Dataset not found")
    # Validate condition_type
    if payload.condition_type not in ("threshold","percentage_change","anomaly","trend","forecast_deviation"):
        raise HTTPException(status_code=400, detail="Invalid condition_type")
    if payload.severity not in ("INFO","WARNING","CRITICAL"):
        raise HTTPException(status_code=400, detail="Invalid severity")
    if payload.status not in ("ACTIVE","PAUSED","RESOLVED"):
        payload.status = "ACTIVE"
    now = datetime.now(timezone.utc)
    next_run = now + timedelta(minutes=5) if payload.frequency=="hourly" else now + timedelta(days=1) if payload.frequency=="daily" else now + timedelta(days=7) if payload.frequency=="weekly" else None
    alert = Alert(
        organization_id=payload.organization_id,
        created_by=current_user.id,
        dataset_id=payload.dataset_id,
        metric_definition_id=payload.metric_definition_id,
        name=payload.name,
        description=payload.description,
        condition_type=payload.condition_type,
        condition_config=payload.condition_config,
        severity=payload.severity,
        status=payload.status,
        frequency=payload.frequency,
        cooldown_minutes=payload.cooldown_minutes,
        next_run_at=next_run,
    )
    db.add(alert)
    # audit
    db.add(AuditLog(organization_id=payload.organization_id, user_id=current_user.id, action="alert.create", resource_type="alert", resource_id=alert.id, detail={"name": payload.name}))
    await db.commit()
    await db.refresh(alert)
    return alert

@router.get("/{alert_id}", response_model=AlertOut)
async def get_alert(alert_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    return alert

@router.patch("/{alert_id}", response_model=AlertOut)
async def update_alert(alert_id: str, payload: AlertUpdate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    membership = m.scalar_one_or_none()
    if not membership or membership.role not in ("owner","admin","analyst"):
        raise HTTPException(status_code=403, detail="Analyst+ required")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(alert, field, value)
    alert.updated_at = datetime.now(timezone.utc)
    db.add(AuditLog(organization_id=alert.organization_id, user_id=current_user.id, action="alert.update", resource_type="alert", resource_id=alert.id, detail={"fields": list(payload.model_dump(exclude_unset=True).keys())}))
    await db.commit()
    await db.refresh(alert)
    return alert

@router.delete("/{alert_id}")
async def delete_alert(alert_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    membership = m.scalar_one_or_none()
    if not membership or membership.role not in ("owner","admin"):
        raise HTTPException(status_code=403, detail="Owner/admin required")
    await db.delete(alert)
    db.add(AuditLog(organization_id=alert.organization_id, user_id=current_user.id, action="alert.delete", resource_type="alert", resource_id=alert_id, detail={}))
    await db.commit()
    return {"deleted": True}

@router.post("/{alert_id}/evaluate")
async def evaluate_single(alert_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Cooldown check
    if alert.last_triggered_at and alert.cooldown_minutes > 0:
        elapsed = (datetime.now(timezone.utc) - alert.last_triggered_at).total_seconds() / 60
        if elapsed < alert.cooldown_minutes:
            return {"triggered": False, "cooldown": True, "next_run_at": alert.last_triggered_at + timedelta(minutes=alert.cooldown_minutes)}
    result = await evaluate_alert(db, alert)
    alert.last_evaluated_at = datetime.now(timezone.utc)
    # Schedule next run
    if alert.frequency == "hourly":
        alert.next_run_at = datetime.now(timezone.utc) + timedelta(hours=1)
    elif alert.frequency == "daily":
        alert.next_run_at = datetime.now(timezone.utc) + timedelta(days=1)
    elif alert.frequency == "weekly":
        alert.next_run_at = datetime.now(timezone.utc) + timedelta(days=7)
    else:
        alert.next_run_at = None

    if result.get("triggered"):
        # Check cooldown before creating event (already checked, but double)
        # Create event
        ai_exp = await generate_ai_explanation(alert, result)
        event = AlertEvent(
            alert_id=alert.id,
            organization_id=alert.organization_id,
            severity=alert.severity,
            status="NEW",
            metric_value=result.get("metric_value"),
            baseline_value=result.get("baseline_value"),
            threshold=result.get("threshold"),
            delta_percent=result.get("delta_percent"),
            evidence=result.get("evidence", {}),
            ai_explanation=ai_exp,
        )
        db.add(event)
        alert.last_triggered_at = datetime.now(timezone.utc)
        alert.trigger_count += 1
        await db.commit()
        await db.refresh(event)
        # Notify via abstraction (in-app + webhook/email if configured)
        try:
            from app.services.notifications import notify_alert_triggered
            await notify_alert_triggered(alert, event, alert.organization_id)
        except Exception as e:
            logger.warning("alert notification failed for alert %s: %s", alert.id, e)
        return {"triggered": True, "event": event, "evidence": result.get("evidence"), "metric_value": result.get("metric_value")}
    else:
        await db.commit()
        return {"triggered": False, "evidence": result.get("evidence"), "metric_value": result.get("metric_value"), "error": result.get("error")}

@router.post("/evaluate-due")
async def evaluate_due(organization_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Admin/system trigger for due alerts — if organization_id provided, filter, else all orgs user belongs to
    # For now, require admin
    # Find due alerts
    q = select(Alert).where(Alert.status=="ACTIVE")
    if organization_id:
        m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==organization_id))
        mem = m.scalar_one_or_none()
        if not mem or mem.role not in ("owner","admin"):
            raise HTTPException(status_code=403, detail="Admin required")
        q = q.where(Alert.organization_id==organization_id)
    else:
        # Use user's orgs
        orgs = await db.execute(select(Membership.organization_id).where(Membership.user_id==current_user.id))
        org_ids = [r[0] for r in orgs.all()]
        q = q.where(Alert.organization_id.in_(org_ids))
    # Only due
    now = datetime.now(timezone.utc)
    q = q.where((Alert.next_run_at==None) | (Alert.next_run_at <= now))
    res = await db.execute(q)
    alerts = res.scalars().all()
    results = []
    for alert in alerts:
        try:
            r = await evaluate_alert(db, alert)
            alert.last_evaluated_at = now
            if alert.frequency == "hourly":
                alert.next_run_at = now + timedelta(hours=1)
            elif alert.frequency == "daily":
                alert.next_run_at = now + timedelta(days=1)
            elif alert.frequency == "weekly":
                alert.next_run_at = now + timedelta(days=7)
            if r.get("triggered"):
                # cooldown
                if alert.last_triggered_at and alert.cooldown_minutes>0:
                    elapsed = (now - alert.last_triggered_at).total_seconds()/60
                    if elapsed < alert.cooldown_minutes:
                        results.append({"alert_id": alert.id, "triggered": False, "cooldown": True})
                        continue
                ai_exp = await generate_ai_explanation(alert, r)
                event = AlertEvent(
                    alert_id=alert.id,
                    organization_id=alert.organization_id,
                    severity=alert.severity,
                    status="NEW",
                    metric_value=r.get("metric_value"),
                    baseline_value=r.get("baseline_value"),
                    threshold=r.get("threshold"),
                    delta_percent=r.get("delta_percent"),
                    evidence=r.get("evidence", {}),
                    ai_explanation=ai_exp,
                )
                db.add(event)
                alert.last_triggered_at = now
                alert.trigger_count += 1
                # Notify (in-app + webhook)
                try:
                    from app.services.notifications import notify_alert_triggered
                    await notify_alert_triggered(alert, event, alert.organization_id)
                except Exception as e:
                    logger.warning("alert notification failed for alert %s: %s", alert.id, e)
                results.append({"alert_id": alert.id, "triggered": True, "metric": r.get("metric_value")})
            else:
                results.append({"alert_id": alert.id, "triggered": False})
        except Exception as e:
            results.append({"alert_id": alert.id, "error": str(e)})
    await db.commit()
    return {"evaluated": len(alerts), "results": results}

@router.get("/{alert_id}/events", response_model=List[AlertEventOut])
async def list_events(alert_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    ev = await db.execute(select(AlertEvent).where(AlertEvent.alert_id==alert_id).order_by(desc(AlertEvent.triggered_at)))
    return ev.scalars().all()

@router.post("/{alert_id}/investigate")
async def investigate_alert(alert_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Use existing agent to investigate
    res = await db.execute(select(Alert).where(Alert.id==alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==alert.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    # Get last event
    ev_res = await db.execute(select(AlertEvent).where(AlertEvent.alert_id==alert_id).order_by(desc(AlertEvent.triggered_at)).limit(1))
    event = ev_res.scalars().first()
    from app.services.agent import AgentOrchestrator
    orchestrator = AgentOrchestrator(db)
    # Build investigation prompt with alert context
    baseline = event.baseline_value if event else "unknown"
    metric = event.metric_value if event else "unknown"
    delta = event.delta_percent if event and event.delta_percent else "unknown"
    prompt = f"Investigate alert '{alert.name}': {alert.description}. Condition {alert.condition_type} triggered. Metric value {metric}, baseline {baseline}, delta {delta}%. Dataset {alert.dataset_id}. Explain why this happened with evidence, region/product breakdown, and recommend next steps."
    result = await orchestrator.run(prompt, alert.organization_id, alert.dataset_id)
    # Also create a conversation message? Return result
    return {"investigation": result, "alert": alert, "event": event}

@router.get("/{alert_id}/events/{event_id}/acknowledge", response_model=AlertEventOut)
async def acknowledge_event(alert_id: str, event_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    res = await db.execute(select(AlertEvent).where(AlertEvent.id==event_id, AlertEvent.alert_id==alert_id))
    event = res.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    m = await db.execute(select(Membership).where(Membership.user_id==current_user.id, Membership.organization_id==event.organization_id))
    if not m.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Forbidden")
    event.status = "ACKNOWLEDGED"
    event.acknowledged_by = current_user.id
    event.acknowledged_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(event)
    return event
