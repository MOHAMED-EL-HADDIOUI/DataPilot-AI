# Data Quality

- `GET /api/data-quality?dataset_id=` `app/routers/quality.py:1` — row_count, avg_null_rate, duplicate_rate, schema_changed, freshness (max order_date → FRESH/STALE/CRITICAL), health_score `100 - null*0.5 - dup*2 - schema - freshness` 0-100
- `POST /api/data-quality/scan` → Celery `scan_all_datasets` `app/tasks/quality.py:1` creates `Insight` health
- UI `/data-quality` real `75.0` + Scan button, Celery beat hourly
