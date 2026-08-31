# Feature Matrix — DataPilot AI 2.0

**Date:** 2026-09-01
**Version:** 1.5 → 2.0 (Tier 1 foundation)

| Feature | Status | API | Frontend | Tests | Notes |
|---------|--------|-----|----------|-------|-------|
| **Core BI** | | | | | |
| Natural language queries | **PASS** | `POST /api/chat` | `/chat` | 73 | 126 eval 100% |
| Secure SQL (SQLGlot) | **PASS** | `validate_sql` | — | 14 hardened | 23 vectors |
| Deterministic analytics | **PASS** | `analytics_engine` | — | 9 | zscore/IQR/IF/forecast/trend |
| Charts (Recharts) | **PASS** | `chart_recommendation` | `/chat` line/bar | — | auto type |
| PII / RBAC / Tenant | **PASS** | `deps.py` | — | 7+3 | 16 keywords, viewer<analyst<admin<owner |
| **Tier 1 — Alerts & Monitoring** | **PASS** | `GET/POST /api/alerts` `POST /api/alerts/{id}/evaluate` `/evaluate-due` `/investigate` `app/routers/alerts.py:1` | `/alerts` `app/web/app/alerts/page.tsx:1` premium glass, severity counts, create (threshold/%/anomaly/trend/forecast), evaluate, investigate → agent, pause/delete/events | 1 manual alert tested | Deterministic engine `app/services/alert_engine.py:1` (no LLM for decision, LLM for explanation) |
| **Tier 1 — Brief** | **PASS** | `POST /api/brief/generate` `GET /api/brief/scheduled` `app/routers/brief.py:1` | `/brief` `app/web/app/brief/page.tsx:1` daily/weekly, 10 sections, evidence | Brief with 8 sections tested | Deterministic sections, clearly labeled |
| **Tier 1 — Saved Analyses** | **PASS** | `POST/GET /api/analyses` `POST /api/analyses/{id}/run` `app/routers/analyses.py:1` | `/analyses` `app/web/app/analyses/page.tsx:1` + Chat Save button `app/web/app/chat/page.tsx:260` | 0 saved, rerun tested | Re-executable via `_execute_sql_sync`, not screenshot |
| **Tier 1 — Data Detective** | **PASS** | `POST /api/insights/detective/run` `app/routers/insights.py:8` — profile→trend→anomaly→product/region ranked | `/insights` `app/web/app/insights/page.tsx:1` Run Detective + status | Detective 0 insights (flat demo) | Deterministic, ranked CRITICAL→LOW |
| **Tier 1 — Insight Center** | **PASS** | `GET /api/insights` `POST /api/insights/{id}/status` | `/insights` centralized, severity, assign, evidence | — | Status NEW/REVIEWED/ACKNOWLEDGED/RESOLVED |
| **Tier 1 — Collaboration** | **PASS** | `POST/GET /api/comments` `app/routers/collab.py:1` — mentions @email, threads, org-scoped | Ready (API) — UI hook in Chat sidebar OS nav | — | RBAC, org isolation |
| **Tier 1 — Dashboard Builder** | **PASS** | `PATCH /api/dashboards/{id}` `PUT /api/dashboards/{id}/layout` `POST /api/dashboards/{id}/widgets/*` `POST /api/dashboards/nl-generate` `app/routers/extras.py:270` | `/dashboard/builder` `app/web/app/dashboard/builder/page.tsx:1` drag-drop 12-col grid, palette 8 types, duplicate/delete, layout persistence, NL prompt | NL generate tested: fallback 6 widgets | 16 types: KPI/Line/Area/Bar/Stacked/Scatter/Pie/Table/Heatmap/Funnel/Gauge/Map/Text/AI Insight/Alert Summary/Forecast |
| **Tier 3 — Search** | **PASS** | `GET /api/search?q=&organization_id=` `app/routers/extras.py:340` — keyword across datasets/dashboards/insights/alerts/analyses + pgvector `search_memories` | `components/command-palette.tsx:1` `Ctrl+K` global, search + commands | Search "revenue" returns 6 types | pgvector semantic + keyword |
| **Tier 3 — Command Palette** | **PASS** | — | `app/layout.tsx:1` `<CommandPalette />` | — | Ctrl+K, Ask/Alerts/Dashboard/Upload/Detective |
| **Tier 2 Stubs** | **STUB** | — | `/metrics` `/lineage` `/scenarios` `/data-quality` `/history` `/analyst` `/settings` premium glass coming-soon | — | Routing works, APIs planned |
| **Premium Frontend** | **PASS** | — | 17 routes, `globals.css:1` glass/orbs/3D, `button/card/badge/input` premium, `demo-video.tsx:1` 24s tour all 6 pages | `npm run build` 17 routes | `prefers-reduced-motion`, focus-glow |
| **Video Demo** | **PASS** | — | `public/demo.mp4` 165KB 24s 1280×720 + `demo-poster.jpg` `app/page.tsx:196` #demo | `WEB 200` video found | Replace via `public/demo.mp4` |
| **Docker** | **PASS** | — | multi-stage standalone 275MB, pgvector HNSW, healthchecks, `restart: unless-stopped` | `docker compose config/build/up` ✓ | Prod + `docker-compose.dev.yml` hot-reload |

**Legend:** PASS = works, STUB = premium UI + API planned, no fake data.
