# RepoMind

> Grounded, tool-agnostic **code-knowledge & memory layer** for a repository.
> Index a repo into a verified **code graph + embeddings**, ask questions and get
> answers with **citations it actually checks**, and let any AI agent read/write
> that knowledge over **MCP** so context survives tool and session switches.

[![status](https://img.shields.io/badge/stage-MVP%20in%20progress-blue)]()
[![backend](https://img.shields.io/badge/backend-FastAPI%20%7C%20Postgres%2Bpgvector-informational)]()
[![frontend](https://img.shields.io/badge/frontend-React%20%7C%20TS%20%7C%20Tailwind-informational)]()

## Why

AI coding assistants forget context the moment you switch tools, and RAG over a
large repo tends to **hallucinate citations** and miss **multi-file dependencies**.
RepoMind attacks both: it verifies every citation against the source, and it
expands retrieval along the code graph (imports/references), not just top-k chunks.

## Architecture (short)

```
React/TS (Vercel)  ─┐
AI agents via MCP  ─┤──▶  FastAPI  ──▶  Postgres + pgvector   (code graph + vectors)
                     │      │      └──▶  Redis                 (cache + ARQ queue)
                     │      └──▶  Voyage (embeddings) · Claude (grounded synthesis)
                     └── ARQ worker: clone → tree-sitter → chunk → embed
```

Full design: see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (added in M6).

## Quickstart (Docker)

```bash
cp .env.example .env            # boots with ZERO external keys (local providers)
docker compose up -d --build    # db, redis, backend (migrates on start), worker, frontend
# API   -> http://localhost:8000/docs
# App   -> http://localhost:8080
# Health-> curl localhost:8000/api/ready
```

## Local development

```bash
# datastores only
docker compose up -d db redis

# backend
cd backend && python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload            # :8000
arq app.worker.WorkerSettings            # background worker (separate shell)

# frontend
cd frontend && npm install && npm run dev # :5173 (proxies /api -> :8000)
```

## Configuration

All tunables live in `.env` (see `.env.example`). Highlights:

| Var | Default | Notes |
|-----|---------|-------|
| `EMBEDDING_PROVIDER` | `local` | `local` (no key) · `voyage` (voyage-code-3) · `openai` |
| `LLM_PROVIDER` | `local` | `local` (extractive stub) · `anthropic` (Claude) |
| `FREE_TIER_DAILY_QUERIES` | `200` | per-user/day query cap |
| `ALLOWED_GIT_HOSTS` | `github.com,…` | SSRF allow-list for repo cloning |

> The app runs fully **without any API keys** using deterministic local providers
> (great for demos/CI). Add `VOYAGE_API_KEY` + `ANTHROPIC_API_KEY` and flip the
> providers for production-grade answers.

## Status

- [x] **M1** — monorepo, infra, schema + pgvector, health
- [ ] **M2** — ingestion (clone → tree-sitter → chunk → embed)
- [ ] **M3** — retrieval + grounded Q&A + citation verification
- [ ] **M4** — memory layer + MCP server
- [ ] **M5** — auth, usage limits, dashboard
- [ ] **M6** — tests, seed demo, deploy, interview pack

## License

MIT
