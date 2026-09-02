# Feature Matrix — DataPilot AI 3.0

**Date:** 2026-09-02 (enterprise hardening pass)
**Version:** 2.0 → 3.0 (Copilot + Investigations + enterprise hardening)

| Feature | Status | API | Frontend | Tests | Notes |
|---------|--------|-----|----------|-------|-------|
| **Core BI** | | | | | |
| Natural language queries | **PASS** | `POST /api/chat` | `/chat` | E2E | 222 eval, valid 99.099%, exec 100% |
| Secure SQL (SQLGlot) | **PASS** | `validate_sql` | — | 26 unit | identifier allowlist, LIMIT-comment-bypass fixed, read-only tx |
| Deterministic analytics | **PASS** | `analytics_engine` | — | unit | zscore/IQR/IF/forecast/trend |
| Charts (Recharts) | **PASS** | `chart_recommendation` | `/chat` line/bar | — | auto type |
| PII / RBAC / Tenant | **PASS** | `deps.py` | — | 4 gap regression | 16 keywords, viewer<analyst<admin<owner, org scoping audited repo-wide |
| **Alerts & Monitoring** | **PASS** | `app/routers/alerts.py` + Celery every 5m | `/alerts` | E2E + unit | deterministic engine, asyncpg fix verified live in Docker |
| **Brief** | **PASS** | `app/routers/brief.py` + Celery 8am | `/brief` | E2E | 10 sections, evidence |
| **Saved Analyses** | **PASS** | `app/routers/analyses.py` | `/analyses` + Chat Save | E2E | re-executable, not screenshot |
| **Data Detective** | **PASS** | `app/routers/insights.py` | `/insights` | E2E | deterministic, ranked CRITICAL→LOW |
| **Collaboration** | **PASS** | `app/routers/collab.py` | E2E-verified | E2E | @mentions, threads, org-scoped |
| **Dashboard Builder** | **PASS** | `app/routers/extras.py` | `/dashboard-builder` | E2E | 12-col grid, 16 widget types, NL prompt |
| **Search / Command Palette** | **PASS** | `GET /api/search` keyword+pgvector | `Ctrl+K` global | E2E | semantic + keyword |
| **3.0 — Global Copilot** | **PASS** | `POST /api/copilot/context` → `AgentOrchestrator` | Cmd+J workspace | E2E | context-aware, same validated pipeline |
| **3.0 — Investigations** | **PASS** | evidence graph + trust score | `/investigations/[id]` | E2E | evidence-first case work |
| **Data Quality** | **PASS** | Celery quality scan hourly | `/data-quality` | E2E | scan working (asyncpg fix verified) |
| **Metrics / Lineage / Scenarios / Usage / Share** | **PASS** | org-scoped routers | `/metrics` `/lineage` `/scenarios` `/usage` | E2E | E2E specs all green |
| **Premium Frontend** | **PASS** | — | **21 routes**, glass/orbs/3D, 24s tour video | build + tsc | `npm run build` + `tsc --noEmit` exit 0 |
| **Security** | **PASS** | Semgrep 0 findings (1681 rules, 151 files) | — | pytest 101 total | CORS env-aware (8 tests), SQL hardened, tenant gaps fixed (4/4) |
| **Docker** | **PASS** | — | 6 services, per-service healthchecks | `compose config/build/up` ✓ | api, worker, beat, postgres, redis, web — all healthy |
| **CI/CD** | **PASS** | GitHub Actions SHA-pinned; Semgrep hard gate; eval ≥99% gates; E2E + backend + frontend all required | — | — | fails closed on blocking findings |

**Legend:** PASS = works and verified (build/test/E2E evidence), no fake data.
**Readiness:** Enterprise-demo ready / Portfolio ready / Conditionally production ready.
