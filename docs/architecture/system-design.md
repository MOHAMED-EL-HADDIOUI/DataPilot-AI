# System Design — DataPilot AI

## Overview
DataPilot AI is a secure AI BI agent. User connects CSV/XLSX/JSON/PostgreSQL → agent orchestrates tools → secure SQL → deterministic Python analytics → chart spec → evidence-backed explanation.

## C4 Model

### Context
- Business user → DataPilot AI → Data sources (files, Postgres) → LLM provider (OpenAI/etc. or Mock)
- Every numerical claim traceable to computed data.

### Container
- **Web** (Next.js 15, Tailwind, shadcn/ui, Recharts, Zustand, TanStack Query) → REST
- **API** (FastAPI, Pydantic v2, SQLAlchemy async, Alembic) → DB (Postgres+pgvector / SQLite fallback), Redis
- **LLM Provider abstraction** → OpenAI/Anthropic/Gemini/Mistral/DeepSeek/Qwen/Ollama/Mock

### Component (API)
- Routers: auth, datasets, chat, extras (memory/dashboards/reports/audit/observability/connectors)
- Services: agent, analytics_engine, ingestion, llm_provider, sql_security, memory (pgvector), connectors, rate_limiter
- Models: organizations, users, memberships, datasets, dataset_columns, conversations, messages, memories (VectorCompat), dashboards, etc.
- Core: config (EMBEDDING_*, ENVIRONMENT, REDIS_URL), database (async engine), deps (auth/RBAC), security (JWT/bcrypt), rate_limiter (Redis+Lua)
- Observability: liveness/readiness, X-Request-ID, token usage, rate-limit events

## Data Flow — Chat
1. User `POST /api/chat` {message, organization_id, dataset_id}
2. Auth + membership check (RBAC) + Redis rate limit (layered IP/user/org, atomic Lua)
3. AgentOrchestrator.run:
   - flag prompt injection patterns (14) → treat as data
   - load dataset context (columns + semantic memories via pgvector `memory.py` + metrics)
   - LLM generate_sql (system prompt with schema + blocked columns + business definitions, DB-aware date)
   - Fallback to MockProvider on LLM failure
   - validate_sql (SQLGlot AST, CTE, `;`, negative LIMIT, pg_catalog, funcs)
   - execute_sql_safe (read-only tx, LIMIT, timeout, PII masking)
   - Pandas analytics: trend, anomalies, forecast, Why-contribution (region/product GROUP BY), chart recommendation
   - Build final content with caution language, preview table, evidence (dataset/table/rows/duration/SQL/trend/anomalies/forecast)
4. Persist Conversation/Message, return trace + chart + SQL + evidence.

## Security
See `docs/security/threat-model.md` and `sql-security.md`.

## Deployment
Docker Compose (postgres:pgvector:pg16 with HNSW index, redis:7-alpine, api, web) with healthchecks, persistent volumes, `ENVIRONMENT=production` validation. Terraform `infrastructure/terraform/main.tf` is documented TEMPLATE (Option B). GitHub Actions CI/CD.

## Decisions
- SQLite fallback (VectorCompat → TEXT) for local dev without Postgres; PostgreSQL native `vector(1536)` with HNSW index for production.
- MockProvider deterministic fallback, DB-aware date handling.
- Deterministic analytics in Python, not LLM; forecast simple linear with disclaimer.
- Redis rate limiter: Lua atomic `INCR+EXPIRE`, layered keys (IP/user/org/endpoint), headers `X-RateLimit-*`, fallback in-memory for dev, required for prod.
