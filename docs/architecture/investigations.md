# Architecture — Investigations

```mermaid
flowchart LR
    Q[Question] --> S1[Trend] --> S2[Region] --> S3[Product] --> S4[Segment] --> Findings
    Findings --> Graph[Evidence Graph]
    Graph --> Trust[Trust Score]
```

- `app/models/entities.py:430` `Investigation`/`InvestigationStep`
- `app/routers/investigations.py:1` 4 deterministic steps via `_execute_sql_sync`
- Trust HIGH if all succeed else MEDIUM/LOW
