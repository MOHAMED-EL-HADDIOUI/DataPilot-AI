"""Celery tasks for alerts — deterministic evaluation"""
import asyncio
from celery import shared_task
from app.core.celery_app import celery_app

import logging

logger = logging.getLogger(__name__)

@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def evaluate_due_alerts(self, organization_id: str = None):
    """Evaluate all ACTIVE alerts where next_run_at <= now (or manual). Creates AlertEvent deterministically."""
    import logging
    logger = logging.getLogger(__name__)
    try:
        asyncio.run(_async_evaluate_due(organization_id))
        return {"status": "ok", "organization_id": organization_id}
    except Exception as e:
        logger.error(f"evaluate_due_alerts failed: {e}")
        raise self.retry(exc=e)

async def _async_evaluate_due(organization_id: str = None):
    from app.core.database import task_session
    from sqlalchemy import select
    from datetime import datetime, timezone
    from app.models.entities import Alert
    from app.services.alert_engine import evaluate_alert, generate_ai_explanation
    from app.models.entities import AlertEvent

    async with task_session() as db:
        q = select(Alert).where(Alert.status=="ACTIVE")
        if organization_id:
            q = q.where(Alert.organization_id==organization_id)
        # Due: next_run_at is null or <= now
        from sqlalchemy import or_
        now = datetime.now(timezone.utc)
        q = q.where(or_(Alert.next_run_at==None, Alert.next_run_at <= now))
        res = await db.execute(q)
        alerts = res.scalars().all()
        for alert in alerts:
            # Cooldown check
            if alert.last_triggered_at and alert.cooldown_minutes>0:
                elapsed = (now - alert.last_triggered_at).total_seconds()/60
                if elapsed < alert.cooldown_minutes:
                    # reschedule
                    from datetime import timedelta
                    alert.next_run_at = now + timedelta(minutes=5)
                    continue
            result = await evaluate_alert(db, alert)
            alert.last_evaluated_at = now
            # Schedule next
            from datetime import timedelta
            if alert.frequency=="hourly":
                alert.next_run_at = now + timedelta(hours=1)
            elif alert.frequency=="daily":
                alert.next_run_at = now + timedelta(days=1)
            elif alert.frequency=="weekly":
                alert.next_run_at = now + timedelta(days=7)
            else:
                alert.next_run_at = None
            if result.get("triggered"):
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
                alert.last_triggered_at = now
                alert.trigger_count += 1
                try:
                    from app.services.notifications import notify_alert_triggered
                    await notify_alert_triggered(alert, event, alert.organization_id)
                except Exception as e:
                    logger.warning("alert notification failed for alert %s: %s", alert.id, e)
        await db.commit()
