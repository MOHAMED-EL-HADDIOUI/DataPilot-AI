<div align="center">

<img src="apps/web/app/icon.svg" alt="DataPilot AI logo" width="96" height="96" />

# DataPilot AI

### Ask your data. Understand your business.

An evidence-first AI business intelligence workspace that turns natural-language questions into secure SQL, deterministic analysis, and explainable decisions.

<p>
  <a href="https://github.com/MOHAMED-EL-HADDIOUI/DataPilot-AI"><img src="https://img.shields.io/badge/status-active-22c55e?style=flat-square" alt="Status: active" /></a>
  <img src="https://img.shields.io/badge/license-MIT-6366f1?style=flat-square" alt="MIT License" />
  <img src="https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Next.js-15-111827?style=flat-square&logo=next.js&logoColor=white" alt="Next.js 15" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
</p>

<p>
  <a href="#-get-started">Get started</a> ·
  <a href="#-what-makes-it-different">Why DataPilot</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-connect-with-me">Connect</a>
</p>

</div>

<br />

![DataPilot AI product preview](apps/web/public/demo-poster.jpg)

## ✦ The idea

Most analytics tools stop at a chart. DataPilot AI goes further: it helps you ask better questions, investigates the “why”, shows the evidence behind every answer, and keeps computation outside the language model.

> **The LLM plans and explains. SQL and Python calculate.**

That separation makes answers more trustworthy, auditable, and useful for real business decisions.

## ✨ What makes it different

| Capability | What you get |
| --- | --- |
| **Natural-language BI** | Ask descriptive, comparative, diagnostic, predictive, or prescriptive questions. |
| **Evidence by default** | Every answer can expose its dataset, SQL, rows, duration, chart, trends, and anomalies. |
| **Why-investigation mode** | Drill into regions, products, and segments to surface contribution patterns—with association-versus-causation language. |
| **Secure by design** | AST-validated SQL, read-only execution, RBAC, tenant isolation, PII controls, and prompt-injection defenses. |
| **Business memory** | Save definitions and context so the agent can use your organization’s language consistently. |
| **Ready for teams** | Dashboards, reports, alerts, audit logs, observability, and organization-aware access control. |

## 🧭 Product flow

```text
  Ask a question
        │
        ▼
  Understand intent ──► Inspect schema & business context
        │
        ▼
  Generate + validate SQL ──► Execute safely
        │
        ▼
  Analyze deterministically ──► Visualize + explain
        │
        ▼
  Evidence-backed decision
```

## 🏗️ Architecture

```text
┌────────────────────────────────────────────────────────────────────┐
│ Next.js 15 · Tailwind · Recharts · Zustand · TanStack Query          │
│ dashboards · chat · catalog · reports · observability                │
└───────────────────────────────┬────────────────────────────────────┘
                                │ REST /api
┌───────────────────────────────▼────────────────────────────────────┐
│ FastAPI · Pydantic v2 · SQLAlchemy async · Alembic                   │
│ auth · RBAC · tenant isolation · datasets · agent orchestration      │
└───────────────┬───────────────────────┬────────────────────────────┘
                │                       │
     ┌──────────▼──────────┐  ┌─────────▼───────────────────────────┐
     │ Analytics + memory  │  │ Security pipeline                    │
     │ trends · anomalies  │  │ parser → AST → policy → read-only DB │
     │ forecasts · drivers │  │ PII · limits · audit · rate limiting │
     └──────────┬──────────┘  └───────────────────────────────────────┘
                │
     PostgreSQL + pgvector · SQLite fallback · Redis-ready
```

See the detailed [system design](docs/architecture/system-design.md) and [agent architecture](docs/architecture/agent.md).

## 🚀 Get started

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker and Docker Compose

### 1. Configure your environment

```bash
cp .env.example .env
# Add an LLM key, or keep the Mock provider for a zero-key demo
```

### 2. Launch the full stack

```bash
docker compose up --build
```

Open [localhost:3000](http://localhost:3000) for the web app and [localhost:8000/docs](http://localhost:8000/docs) for the API.

### 3. Run locally without Docker

```bash
# API
cd apps/api
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Web — in a second terminal
cd apps/web
npm install
npm run dev
```

The demo workspace includes synthetic Orders and Customers data. Demo login: `demo@datapilot.ai` / `demo1234`.

## 🛡️ Security highlights

- SQLGlot AST validation with forbidden-operation checks, table allowlists, limits, join controls, and read-only transactions.
- Server-side role hierarchy: `viewer < analyst < admin < owner`.
- Organization-scoped access on every resource to protect against cross-tenant access.
- Dataset values treated as untrusted input, with prompt-injection defenses and strict tool schemas.
- PII detection, blocked-column protection, result masking, upload sanitization, formula-injection escaping, and ZIP-bomb checks.
- Security headers, request IDs, audit logs, and rate limiting.

Read the [threat model](docs/security/threat-model.md) and [SQL security guide](docs/security/sql-security.md).

## 🧪 Development and testing

```bash
make dev       # Start the development stack
make test      # Run backend tests and evaluation
make lint      # Ruff, ESLint, and type checks
make evaluate  # Run the BI evaluation suite
make build     # Build the containers and frontend
```

The project includes unit, integration, security, evaluation, and Playwright E2E coverage. See [local development](docs/development/local-setup.md) for the full workflow.

## 🗺️ Roadmap

- [x] Secure natural-language SQL and evidence-backed answers
- [x] CSV/XLSX/JSON ingestion with profiling and PII detection
- [x] Dashboards, reports, memory, alerts, and audit logs
- [x] PostgreSQL/pgvector production path with SQLite local fallback
- [ ] Streaming ingestion for larger datasets
- [ ] Native connectors for BigQuery, Snowflake, MongoDB, and REST
- [ ] Advanced forecasting with Prophet/ARIMA

## 🤝 Connect with me

**Mohamed El Haddioui** — AI engineer and creator of DataPilot AI.

<p>
  <a href="https://www.linkedin.com/in/mohamed-el-haddioui-ba8ba8170/">LinkedIn</a> ·
  <a href="https://github.com/MOHAMED-EL-HADDIOUI">GitHub</a> ·
  <a href="https://mohamedelhaddioui.netlify.app/">Portfolio</a> ·
  <a href="mailto:mohamedelhaddioui99@gmail.com">Email</a>
</p>

If DataPilot AI is useful to you, consider starring the repository or opening an issue with an idea, question, or use case.

## 📄 License

Released under the [MIT License](LICENSE).

<div align="center">

<sub>Built with curiosity, careful computation, and a bias toward evidence.</sub>

</div>
