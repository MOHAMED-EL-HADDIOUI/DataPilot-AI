# Background Jobs

- `app/core/celery_app.py:1` broker `redis://redis:6379/0`, beat `evaluate-due-alerts 5m`, `daily-brief 8am`, `quality-scan 1h`
- `app/tasks/alerts.py:1` `brief.py:1` `quality.py:1` — `max_retries=3`, `task_track_started`, `retry 60s`
- API `POST /api/alerts/evaluate-due` and `POST /api/data-quality/scan` also trigger via Celery `.delay()` with sync fallback
- `docker-compose.yml:34` `celery_worker` + `celery_beat` `restart: unless-stopped`
