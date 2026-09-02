# API Docs — New 3.0 Endpoints

All endpoints org-scoped (`organization_id` filtering enforced server-side — audited this pass, 4 isolation gaps found and fixed with regression tests). SQL from any AI path passes `sql_security.validate_sql` (SQLGlot: allowlisted identifiers, SELECT/UNION only, LIMIT enforcement incl. comment-bypass fix, read-only transaction) before execution.

| Method | Path | Auth | Role | Description |
|---|---|---|---|---|
| POST | /api/copilot/context | JWT | any | Assemble AIContext |
| POST | /api/copilot/chat | JWT | any | Context-aware chat + trust + evidence graph |
| POST | /api/investigations | JWT | analyst+ | Create investigation (4 steps) |
| GET | /api/investigations | JWT | any | List |
| GET | /api/investigations/{id} | JWT | any | Get with steps + graph |
| GET/POST | /api/alerts | JWT | analyst+ | List/create |
| POST | /api/alerts/{id}/evaluate | JWT | any | Manual evaluate (deterministic) |
| POST | /api/alerts/evaluate-due | JWT | admin | Beat trigger |
| POST | /api/alerts/{id}/investigate | JWT | any | Agent investigation |
| POST | /api/brief/generate | JWT | any | Generate brief |
| POST/GET | /api/analyses | JWT | analyst+ | Save/list |
| POST | /api/analyses/{id}/run | JWT | any | Rerun _execute_sql_sync |
| POST | /api/insights/detective/run | JWT | any | Detective |
| GET | /api/search?q=&organization_id= | JWT | any | Keyword + pgvector |
| POST | /api/dashboards/nl-generate | JWT | any | LLM validated 16 types |
| GET | /api/data-quality | JWT | any | Health score |
| POST | /api/scenarios | JWT | analyst+ | Deterministic calc |
| GET | /api/lineage/{id} | JWT | any | Real deps |
| POST | /api/share-links | JWT | any | Opaque token |
| POST | /api/feedback | JWT | any | Thumbs |
| GET | /api/usage | JWT | admin | Tokens/cost |
