"""Celery app for DataPilot AI — alerts, brief, quality scans"""
import os
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

broker = settings.redis_url or os.getenv("REDIS_URL", "redis://redis:6379/0")
backend = broker  # use Redis as backend

celery_app = Celery(
    "datapilot",
    broker=broker,
    backend=backend,
    include=["app.tasks.alerts", "app.tasks.brief", "app.tasks.quality"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    worker_prefetch_multiplier=1,
)

# Beat schedule — deterministic, no LLM for decisions
celery_app.conf.beat_schedule = {
    "evaluate-due-alerts-every-5m": {
        "task": "app.tasks.alerts.evaluate_due_alerts",
        "schedule": 300.0,  # 5 min
    },
    "daily-brief-8am": {
        "task": "app.tasks.brief.generate_due_briefs",
        "schedule": crontab(hour=8, minute=0),  # 08:00 UTC daily
    },
    "quality-scan-hourly": {
        "task": "app.tasks.quality.scan_all_datasets",
        "schedule": 3600.0,
    },
}

# For dev without beat, API can trigger tasks directly via .delay()
