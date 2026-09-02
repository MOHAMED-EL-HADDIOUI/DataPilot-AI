# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

DataPilot AI — evidence-first BI workspace: natural-language questions → secure SQL → deterministic analysis → explainable answers. Core principle: **the LLM plans and explains; SQL and Python calculate.** Every numeric claim must trace to computed data.

## Commands

```bash
# Full stack (Postgres + Redis + API + worker + web)
make dev                     # docker compose up --build
make dev-hot                 # with docker-compose.dev.yml overrides

# API only (local, SQLite fallback)
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Web only
cd apps/web
npm install && npm run dev   # port 3000

# Tests
cd apps/api && pytest tests/unit tests/security -v
cd apps/api && pytest tests/integration -v
cd apps/api && pytest tests/unit/test_sql_security.py -v          # single file
cd apps/api && pytest tests/unit/test_sql_security.py -k <name>   # single test
python scripts/evaluate_agent.py                                  # BI eval suite (50 questions)

# Lint / types
cd apps/api && ruff check .
cd apps/web && npm run lint && npm run typecheck

# E2E (Playwright auto-starts Next dev server on :3000, reuseExistingServer)
cd tests/e2e && npx playwright test

# Migrations & seed
cd apps/api && alembic upgrade head
make seed
```

- pytest runs with `asyncio_mode = auto` (no `@pytest.mark.asyncio` needed).
- `make lint` appends `|| true` on both targets — lint failures are silent there; run ruff/eslint directly to see real errors.
- CI regression gates: after `scripts/evaluate_agent.py` runs, `valid_rate` and `exec_rate` from `apps/api/evaluation/report.json` must stay ≥ 99%.

### Windows / OneDrive gotchas

Repo path contains a space (`DataPilot AI`) — always quote paths. Per `docs/development/local-setup.md`: use `Start-Process` for uvicorn, not `&&` chains. Node 24 requires Next 15 (SWC).

## Environment

Copy `.env.example` → `.env`. Works with **zero LLM keys** — `MockProvider` (rule-based SQL generation) is the default fallback. Provider priority is resolved in `app/services/llm_provider.py:get_provider()` (OpenAI/Anthropic/Google/Mistral/DeepSeek/Qwen/Ollama). Local default DB is SQLite (`sqlite+aiosqlite:///./datapilot.db`); Docker/production use Postgres + pgvector.

Demo login (seeded: Orders 2000, Customers 200): `demo@datapilot.ai` / `demo1234`.

## Architecture

Monorepo:

- `apps/api/` — FastAPI backend (Python 3.12, Pydantic v2, SQLAlchemy async, Alembic)
- `apps/web/` — Next.js 15 App Router frontend (Tailwind, Recharts, Zustand, TanStack Query)
- `tests/e2e/` — Playwright specs (20 files), separate package from apps/web
- `infrastructure/` — Dockerfiles (shared by api + celery_worker) and Terraform
- `docs/` — detailed architecture docs; consult before designing changes (see `docs/architecture/system-design.md`, `agent.md`, `copilot.md`, `alert-engine.md`, `background-jobs.md`, and `docs/api/README.md` for the full endpoint/role table)

### Backend layout (`apps/api/app/`)

- `main.py` — app factory; `lifespan` creates tables + seeds demo data; `security_and_observability` middleware adds request IDs, security headers, rate limiting
- `core/` — `config.py` (pydantic-settings, `.env`), `security.py` (JWT), `deps.py` (auth + org scoping), `celery_app.py` (broker redis://redis:6379/0)
- `routers/` — 16 routers; all endpoints org-scoped. Roles: `viewer < analyst < admin < owner`, enforced server-side
- `services/` — the real logic:
  - `agent.py::AgentOrchestrator` — central chat pipeline: picks best dataset → builds context (schema + business memory) → LLM SQL w/ Mock fallback → validate → execute → deterministic analytics → trace steps shown to user. Hidden chain-of-thought is never exposed
  - `sql_security.py` — the non-negotiable gate: SQLGlot parse → forbidden keywords/functions → SELECT/UNION only → table allowlist → LIMIT enforcement (default 1000, max 10000) → JOINs ≤ 5 → read-only transaction + 30s statement timeout
  - `llm_provider.py` — `LLMProvider` protocol; `OpenAICompatibleProvider` + `MockProvider`
  - `analytics_engine.py`, `memory.py`, `alert_engine.py`, `ingestion.py` (CSV/XLSX/JSON + PII detection), `connectors.py`, `notifications.py`
- `tasks/` — Celery tasks (`alerts`, `brief`, `quality`); beat schedule: alerts every 5m, brief 8am, quality hourly. API endpoints trigger via `.delay()` with a sync fallback when Redis/Celery is absent
- Multi-tenancy: every model/query filters by `organization_id` — cross-tenant access is the #1 security test target (`tests/integration/test_tenant_isolation.py`, `tests/security/`)

### Frontend

`apps/web/app/` holds one page per feature (chat, copilot, dashboard/builder, investigations, alerts, data-quality, lineage, scenarios, usage…). Data fetching via TanStack Query; API client in `lib/`. Global Copilot is Cmd+J, assembling context via `POST /api/copilot/context` then delegating to the same `AgentOrchestrator`.

### Key flows to preserve

1. **Security pipeline order is fixed** — LLM output is untrusted; nothing executes without passing `sql_security` validation. Dataset values are untrusted input (prompt-injection defenses + strict tool schemas).
2. **Deterministic fallbacks** — LLM failure degrades to Mock provider or sync execution, never a hard crash of the request path.
3. **Evidence graph** — answers carry dataset, SQL, rows, duration, chart, trends, anomalies; investigations/case work builds on it.
