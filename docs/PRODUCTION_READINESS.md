# Production Readiness Matrix — DataPilot AI

**Date:** 2026-08-31  
**Environment:** Production candidate (single-instance Docker → multi-instance ready)  

| Area | Status | Evidence | Notes |
|------|--------|----------|-------|
| Authentication | **PASS** | `tests/integration` 3 tests, JWT bcrypt, `app/core/security.py` |  |
| RBAC (viewer<analyst<admin<owner) | **PASS** | `tests/integration/test_tenant_isolation.py` 3 tests, server-side enforcement `app/routers/*` | Viewer blocked from upload/query |
| Tenant isolation | **PASS** | `test_tenant_isolation.py` cross-tenant via `organization_id/dataset_id` →403, 3/3 pass | Every resource filtered by `organization_id` |
| SQL security | **PASS** | `tests/unit/test_sql_security.py` 12 + `test_hardened.py` 5 + 23-vector audit, AST pipeline `app/services/sql_security.py` | `;`, negative LIMIT, CTE, pg_catalog, funcs |
| PII controls | **PASS** | `test_tenant_isolation.py::test_pii_blocked` pass, `is_blocked/is_masked` `entities.py`, masking `agent.py:203` | Heuristic 16 keywords, role admin-only |
| Upload security | **PASS** | `test_hardened.py` formula, traversal, ZIP bomb, MZ/ELF/PK | `ingestion.py:110` |
| Prompt injection | **PASS** | 6 categories in eval 105→126, 14 patterns `agent.py:126` | Dataset content as data |
| XSS | **PASS** | `renderMarkdown` `apps/web/app/chat/page.tsx:239` escapes HTML, `escapeHtml` | Test via manual |
| Security headers | **PASS** | `app/main.py:94` CSP frame-ancestors none, HSTS, nosniff, Referrer-Policy, Permissions-Policy | Verified via `docker compose config` |
| PostgreSQL | **PASS** | `docker-compose.yml` `pgvector/pgvector:pg16`, healthcheck `pg_isready` | SQLite fallback for dev |
| pgvector | **PASS** | Native `VectorCompat` `entities.py`, migration `alembic/versions/001_enable_pgvector.py`, `memory.py` native `cosine_distance` + HNSW index, fallback SQLite, 7 tests `test_pgvector.py` | Dim configurable `EMBEDDING_DIMENSION` |
| Redis | **PASS** | `docker-compose.yml` redis:7-alpine healthcheck, `rate_limiter.py` Lua atomic `INCR+EXPIRE`, layered keys | Requires `REDIS_URL` |
| Rate limiting | **PASS** | `rate_limiter.py` layered IP/user/org/endpoint (auth 10, ai 30, expensive 20, general 100), atomic Lua, headers `X-RateLimit-*`, `Retry-After`, tenant-safe, 9 tests `test_redis_rate_limiter.py` | In-memory fallback for dev, Redis required for prod (config `redis_required`) |
| Analytics | **PASS** | `_safe_float`, constant/empty/Inf handling `analytics_engine.py`, 51 unit/security tests | |
| Forecast | **CONDITIONAL PASS** | Simple linear `forecast_simple` with `historical/forecast/lower/upper`, disclaimer `Simple linear trend`, insufficient-data handling | Not advanced ML, documented as simple |
| AI evaluation | **PASS** | 126 questions 23 categories `scripts/evaluate_agent.py`, 100% valid/exec `evaluation/report.json` | Covers semantic memory, PII, tenant, pgvector, rate-limit |
| E2E | **PASS** | 8 Playwright `tests/e2e/app.spec.ts` | landing, auth, chat, catalog, dashboard, headers, health |
| Docker | **PASS** | `docker compose config` valid, `docker-compose build` api/web, volumes `pgdata, redisdata`, healthchecks | Tested `up --build` |
| CI/CD | **PASS** | `.github/workflows/ci.yml` + `deploy.yml`, `Makefile` | |
| Cloud Terraform | **DECLARED** | `infrastructure/terraform/main.tf` template header, not claimed as deployable | Option B: documented template |

**Overall:** **PASS** for single-instance Docker production. For multi-instance/distributed, ensure `ENVIRONMENT=production`, `DATABASE_URL=postgresql+asyncpg`, `REDIS_URL` managed, `SECRET_KEY/JWT_SECRET` changed, `EMBEDDING_DIMENSION` matches provider.

### Production Config Requirements
- `ENVIRONMENT=production` → validates secrets, requires postgres, warns on localhost redis/cors
- Secrets never committed (`.gitignore`, `.env.example`), never logged
- `validate_production_config()` fails startup on missing critical config

### Connectors
- **IMPLEMENTED:** PostgreSQL, SQLite, CSV, XLSX, JSON (via `DataConnector` `connectors.py`)
- **INTERFACE_ONLY:** MySQL, BigQuery, Snowflake, MongoDB, REST (protocol defined, `NotImplementedError`)
- Status exposed via `GET /api/connectors`

### Remaining Limitations
- Forecasting simple linear, not Prophet/ARIMA
- Large datasets 500k/50MB cap
- Terraform is template, not full VPC/IAM/monitoring
