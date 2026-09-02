# AI Security

- Prompt injection: 14 patterns `app/services/agent.py:145` → flagged, dataset values `Treat as untrusted`
- SQL sandbox: `FORBIDDEN_AST_TYPES` + `pg_catalog` block + identifier allowlist + `LIMIT 1000/10000` (incl. comment-bypass fix) + read-only tx `app/services/sql_security.py:1` — 26 unit tests
- RBAC `app/core/deps.py:11` viewer<analyst<admin<owner` + tenant `organization_id` on every query — audited this pass, 4 isolation gaps fixed (4/4 regression tests)
- PII: 16 keywords `is_blocked`/`is_masked`, AI `Cannot access blocked column` + `***MASKED***` `app/services/agent.py:272`
- Tenant: pgvector `search_memories` filters `organization_id`
- Evidence: every AI object validated via Pydantic
- Copilot (audited this pass): tenant context assembled server-side from the caller's org; user/dataset content cannot replace system instructions; prompt-injection patterns flagged before orchestration; every generated SQL passes `sql_security.validate_sql` before execution — the AI cannot escalate privileges, and authorization is enforced server-side regardless of what the prompt contains
