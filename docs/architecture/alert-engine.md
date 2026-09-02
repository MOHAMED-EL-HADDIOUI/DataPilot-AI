# Alert Engine

```mermaid
flowchart TD
    Scheduler[Celery Beat 5m] --> Load[Load ACTIVE alerts]
    Load --> Metric[Resolve Metric via _execute_sql_sync]
    Metric --> Eval[evaluate_alert deterministic]
    Eval --> Evidence[Evidence + AI explanation]
    Evidence --> Event[AlertEvent]
    Event --> Notify[In-app]
```

- `app/services/alert_engine.py:1` — 5 types: threshold, % change (vs prior 30d), anomaly (z-score), trend (N periods), forecast deviation
- No LLM for threshold decision, LLM only for explanation
