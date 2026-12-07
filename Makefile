.PHONY: help up down logs backend worker mcp migrate revision seed fmt test fe-dev be-dev

help:
	@echo "RepoMind targets:"
	@echo "  make up         - start full stack (db, redis, backend, worker, frontend) via docker compose"
	@echo "  make down       - stop stack"
	@echo "  make logs       - tail stack logs"
	@echo "  make be-dev     - run backend locally (needs db+redis up)"
	@echo "  make worker     - run ARQ worker locally"
	@echo "  make mcp        - run the MCP server over stdio (needs REPOMIND_API_TOKEN)"
	@echo "  make migrate    - apply DB migrations"
	@echo "  make revision m='msg' - autogenerate a migration"
	@echo "  make seed       - load demo repo + sample data"
	@echo "  make test       - run backend tests"
	@echo "  make fe-dev     - run frontend dev server"

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

migrate:
	cd backend && alembic upgrade head

revision:
	cd backend && alembic revision --autogenerate -m "$(m)"

be-dev:
	cd backend && uvicorn app.main:app --reload --port 8000

worker:
	cd backend && python -m arq app.worker.WorkerSettings

mcp:
	cd backend && python -m app.mcp

seed:
	cd backend && python -m app.seed.seed_demo

test:
	cd backend && pytest -q

fmt:
	cd backend && ruff check --fix . && ruff format .

fe-dev:
	cd frontend && npm run dev
