# Local Setup — DataPilot AI

## Docker
```bash
cp .env.example .env
docker compose up --build
# API http://localhost:8000/docs
# Web http://localhost:3000
```

## Local (no Docker)

### Backend
```bash
cd apps/api
pip install -r requirements.txt
python -c "import asyncio; from app.core.database import engine, Base; asyncio.run(engine.begin(lambda c: c.run_sync(Base.metadata.create_all)))"
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd apps/web
npm install
npm run dev
```

## Demo Login
`demo@datapilot.ai / demo1234` — seeded synthetic data (Orders 2000, Customers 200).

## Env
At least one LLM key or use Mock (default). For production, set `DATABASE_URL=postgresql+asyncpg://...` and create pgvector extension.

## Tests
```bash
cd apps/api
pytest tests/unit tests/security -v
pytest tests/integration -v
python ../../scripts/evaluate_agent.py
cd ../.. && cd apps/web && npm run build
```

## OneDrive / Windows Note
Path contains space (`DataPilot AI`) — use `Start-Process` for uvicorn, not `&&`. Next.js 15 required for Node 24 (SWC).
