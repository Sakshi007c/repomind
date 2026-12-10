# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

RepoMind is a grounded, tool-agnostic **code-knowledge & memory layer** for a Git repo: it indexes a repo into a verified **code graph + vector embeddings**, answers questions with citations it **verifies against source**, and exposes that knowledge to AI agents over **MCP**. It runs with **zero external API keys** using deterministic local providers; real providers (Voyage, Claude) are drop-in upgrades.

## Commands

All day-to-day tasks are in the root `Makefile`. Datastores run in Docker; app code runs locally.

```bash
make up            # full stack via docker compose (db, redis, backend, worker, frontend)
docker compose up -d db redis   # datastores only (the usual local-dev mode)

# Backend (from backend/, with .venv active: python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]")
make be-dev        # uvicorn app.main:app --reload :8000
make worker        # ARQ worker (separate shell) — REQUIRED for repo ingestion to progress past "queued"
make migrate       # alembic upgrade head
make revision m="msg"   # autogenerate a migration
make seed          # idempotent demo: user + inline-indexed repo + memories + printed MCP token

# Tests & lint
make test                              # backend pytest (needs db up; provisions an isolated repomind_test DB)
cd backend && pytest tests/test_retrieval.py::test_memory_merges_without_polluting_verified_ratio   # single test
cd backend && ruff check . && ruff format .
cd frontend && npm test                # vitest; npm run lint == tsc --noEmit; npm run build == tsc + vite build

# MCP server (reaches Postgres directly; token binds it to one repo)
REPOMIND_API_TOKEN=rmk_xxx python -m app.mcp            # stdio (local agents)
python -m app.mcp --http --port 9000                   # streamable-HTTP (remote agents), token per request
```

Tests require a running Postgres; `backend/tests/conftest.py` creates/drops an isolated `repomind_test` database (pgvector enabled) and truncates tables between tests — it never touches dev data. Loop scope is session-wide (`pyproject.toml` pins `asyncio_default_fixture_loop_scope` and `..._test_loop_scope` to `session`); do not add a session-scoped engine that leaks across loops.

## Architecture

Two processes share one image (`backend/Dockerfile`):
- **API** (`app.main:app`) — stateless FastAPI: auth, repo CRUD, Q&A, symbol browse, memory, tokens. Scales horizontally.
- **Worker** (`arq app.worker.WorkerSettings`) — the ingestion pipeline. CPU-bound (parse + embed); the throughput bottleneck. The API only *enqueues*; the worker does clone→index. Without a running worker, connected repos stay `queued`.

State lives in **Postgres 16 + pgvector** (graph + vectors in one store) and **Redis** (ARQ queue + short answer cache). Frontend is a Vite/React SPA.

**Request → ingestion flow:** `POST /api/repos` validates the URL and enqueues (`app/services/queue.py`) → worker runs `app/services/ingestion/pipeline.py::ingest_repository`, writing `status`/`progress` through phases `cloning→parsing→embedding→ready` (or `failed`). The pipeline is **idempotent** — it clears the repo's prior rows first, so re-index and the seed script are safe.

**Q&A flow** — `app/services/retrieval/pipeline.py::answer_question`: embed question → hybrid retrieve (vector ANN + lexical) → **graph expansion** along `symbol_edges` (this is how answers include cross-file dependencies plain RAG misses) → rank/trim to token budget → merge top memories → LLM synthesize → **verify every citation**.

### Invariants that span multiple files — do not break these

- **Citation contract.** Code is cited as `[path:Lstart-Lend]`; the verifier regex is `\[([^\[\]\n]+?):L(\d+)-L(\d+)\]` (`app/services/retrieval/verify.py`). `verify_citations` classifies each as `verified` / `unverified_source` / `hallucinated`; **only `verified` counts toward `verified_ratio`**. Any new answer surface must preserve this.
- **Memory is a separate trust class.** Memories are cited as `[memory:<uuid>]`, which **cannot** match the code-citation regex, so they are surfaced distinctly and **excluded from `verified_ratio`** by construction. Both `tests/test_retrieval.py` and the frontend `AnswerView.test.tsx` assert this split — keep them passing. The frontend renders the split in `frontend/src/components/AnswerView.tsx`.
- **Provider abstraction / zero-key default.** Embedding and LLM are behind interfaces resolved by env (`EMBEDDING_PROVIDER`, `LLM_PROVIDER`; see `app/services/embeddings/`, `app/services/llm/`). Defaults are `local` (deterministic, no key) so demos/CI/tests are reproducible offline. The verification path is provider-independent — only answer *quality* changes with real providers.
- **Chunk headers.** Chunks are symbol-aligned and prefixed with `# file:` / `# symbol:` lines (`app/services/ingestion/chunker.py`). These are stripped before display/verification (`_strip_header`); embeddings are L2-normalized (cosine == dot product).
- **Authorization.** Every repo-scoped route depends on `get_owned_repo` (`app/api/deps.py`), which returns **404, not 403**, on a non-owned repo (no existence leak). MCP routes resolve the repo **from the `rmk_` token**, never a caller-supplied id. Tokens are stored as sha256; only the 12-char prefix is clear.
- **SSRF guard.** Repo cloning is gated in `app/services/ingestion/cloner.py::normalize_repo_url` (scheme check, no inline creds, `ALLOWED_GIT_HOSTS` allow-list); git runs via argv (no shell). Indexed code is **only parsed/embedded, never executed**.
- **Production config guard.** `app/config.py` refuses to boot when `APP_ENV=production` with a default/short `JWT_SECRET`, wildcard `CORS_ORIGINS`, or `DEBUG=true`.
- **MCP stdio token** is a process-global (`_stdio_token`), deliberately not a request ContextVar, so an HTTP request can't fall back to the env token (`app/mcp/server.py`).

### Layout

`backend/app/`: `api/routes/` (auth, repositories, query, symbols, memory, tokens, meta), `services/` (ingestion, retrieval, embeddings, llm, plus memory/symbol/token/repo/auth services), `models/`, `schemas/`, `mcp/`, `seed/`, `worker.py`, `config.py`. `frontend/src/`: `pages/`, `components/`, `lib/` (api, auth, hooks, format, types). Migrations in `backend/migrations/`.

## Deployment notes (learned the hard way)

Deploy config lives in `backend/railway.json` (web), `backend/railway.worker.json` (worker), `frontend/vercel.json`; full guide in `DEPLOY.md`. On Railway, **set each service's Root Directory to `backend`** and give it a **Custom Start Command** rather than relying on config-as-code autodetection:
- backend: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000` (migrations only run if this command is used; the Dockerfile's default `uvicorn` skips them → "relation does not exist").
- worker: `arq app.worker.WorkerSettings` (otherwise it silently runs the Dockerfile's uvicorn and never drains the queue → repos stuck at `queued`).

Frontend: `VITE_API_URL` is **inlined at build time** — set it before the build and redeploy after changes. Backend `CORS_ORIGINS` must list the exact Vercel origin (no trailing slash); the production guard rejects `*`.

## Reference docs

- `docs/ARCHITECTURE.md` — full design, data model, trade-offs.
- `SECURITY.md` — threat model and controls.
- `docs/INTERVIEW.md` — resume bullets + 30 Q&A (no fabricated metrics — a project rule).
- `README.md` — quickstart, MCP usage, endpoint table.
