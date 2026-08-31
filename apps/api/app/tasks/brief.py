"""Celery tasks for brief generation"""
import asyncio
from app.core.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3)
def generate_due_briefs(self):
    try:
        asyncio.run(_async_generate_due())
        return {"status":"ok"}
    except Exception as e:
        raise self.retry(exc=e)

async def _async_generate_due():
    from app.core.database import AsyncSessionLocal
    from sqlalchemy import select, or_
    from datetime import datetime, timezone, timedelta
    from app.models.entities import ScheduledBrief
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as db:
        q = select(ScheduledBrief).where(ScheduledBrief.is_active==True).where(or_(ScheduledBrief.next_run_at==None, ScheduledBrief.next_run_at <= now))
        res = await db.execute(q)
        briefs = res.scalars().all()
        for brief in briefs:
            # Generate brief via same logic as API (deterministic)
            # For now, just update timestamps and create an Insight as brief artifact
            from app.models.entities import Insight
            # Simple deterministic content
            content = f"Automated {brief.frequency} brief for {brief.name} at {now.isoformat()}"
            # Create an insight as brief record (reuse Insight table for visibility)
            # Alternatively, we could create a Report, but use Insight for now
            ins = Insight(
                organization_id=brief.organization_id,
                title=f"Brief: {brief.name}",
                severity="INFO",
                metric="brief",
                explanation=content,
                evidence={"brief_id": brief.id, "frequency": brief.frequency, "generated_at": now.isoformat()},
                status="NEW",
            )
            db.add(ins)
            brief.last_run_at = now
            if brief.frequency=="daily":
                brief.next_run_at = now + timedelta(days=1)
            elif brief.frequency=="weekly":
                brief.next_run_at = now + timedelta(days=7)
            elif brief.frequency=="monthly":
                brief.next_run_at = now + timedelta(days=30)
            else:
                brief.next_run_at = now + timedelta(days=1)
        await db.commit()

@celery_app.task
def generate_brief_now(organization_id: str, dataset_id: str = None):
    """Manual trigger for a specific org/dataset"""
    asyncio.run(_generate_one(organization_id, dataset_id))
    return {"status":"ok"}

async def _generate_one(organization_id: str, dataset_id: str = None):
    from app.core.database import AsyncSessionLocal
    from sqlalchemy import select, desc
    from app.models.entities import Dataset, Insight
    from datetime import datetime, timezone
    async with AsyncSessionLocal() as db:
        if not dataset_id:
            res = await db.execute(select(Dataset).where(Dataset.organization_id==organization_id).order_by(desc(Dataset.row_count)))
            ds = res.scalars().first()
            dataset_id = ds.id if ds else None
        if not dataset_id:
            return
        # Reuse brief generation logic from router (simplified)
        # Create a brief insight
        ins = Insight(
            organization_id=organization_id,
            dataset_id=dataset_id,
            title="Daily Brief — Auto",
            severity="INFO",
            metric="brief",
            explanation="Daily brief generated via Celery",
            evidence={"dataset_id": dataset_id},
            status="NEW",
        )
        db.add(ins)
        await db.commit()
