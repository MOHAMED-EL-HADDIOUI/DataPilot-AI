.PHONY: dev test lint format migrate seed evaluate build

dev:
	docker compose up --build

dev-prod:
	docker compose -f docker-compose.yml up --build -d

dev-hot:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

dev-api:
	cd apps/api && uvicorn app.main:app --reload --port 8000

dev-web:
	cd apps/web && npm run dev

test:
	cd apps/api && pytest -v
	cd apps/api && python ../../scripts/evaluate_agent.py

lint:
	cd apps/api && ruff check . || true
	cd apps/web && npm run lint || true

format:
	cd apps/api && ruff format . || true

migrate:
	cd apps/api && alembic upgrade head

seed:
	cd apps/api && python -c "import asyncio; from app.core.database import AsyncSessionLocal; from app.seed import seed_demo; asyncio.run((lambda: (lambda db: seed_demo(db))(AsyncSessionLocal()))())"

evaluate:
	cd apps/api && python ../../scripts/evaluate_agent.py

build:
	docker compose build
	cd apps/web && npm run build
