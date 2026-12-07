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

## MCP server (tool-agnostic layer)

Any MCP-speaking agent (Claude Desktop, Cursor, …) can read and write RepoMind's
knowledge, so context survives tool and session switches. A per-repo API token
(`rmk_…`) authenticates the client **and names the repo** — no repo id is passed.

Mint a token (dashboard or API), then run the server:

```bash
# stdio (how local agents launch it) — token binds the whole process to one repo
REPOMIND_API_TOKEN=rmk_xxx python -m app.mcp

# streamable-HTTP (remote agents) — token sent per request as a Bearer header
python -m app.mcp --http --port 9000    # agent connects to http://host:9000/mcp
```

Tools exposed: `search_code` (ranked snippets with `[path:Lx-Ly]` citations),
`explain_symbol`, `related` (code-graph neighbours), `get_memory` (semantic recall),
`save_memory` (persist a durable note, authored as an agent). All reuse the same
services the dashboard uses, so there is one source of truth.

Example Claude Desktop config:

```json
{ "mcpServers": { "repomind": {
  "command": "python", "args": ["-m", "app.mcp"],
  "cwd": "/path/to/repomind/backend",
  "env": { "REPOMIND_API_TOKEN": "rmk_xxx" }
} } }
```

## Key HTTP endpoints

| Method & path | Purpose |
|---|---|
| `POST /api/repos` · `GET /api/repos/{id}` | create / inspect an indexed repo |
| `POST /api/repos/{id}/query` | grounded answer + verified citations (+ merged memories) |
| `GET /api/repos/{id}/symbols?q=` | search symbols; `/{symbol_id}` for source; `/related` for graph |
| `GET/POST/DELETE /api/repos/{id}/memories` | durable memory CRUD + `/memories/search` |
| `POST/GET/DELETE /api/repos/{id}/tokens` | mint (plaintext once) / list / revoke MCP tokens |

## Status

- [x] **M1** — monorepo, infra, schema + pgvector, health
- [x] **M2** — ingestion (clone → tree-sitter → chunk → embed)
- [x] **M3** — retrieval + grounded Q&A + citation verification
- [x] **M4** — memory layer + MCP server + symbol browse API
- [x] **M5** — React dashboard (auth, connect repo, ask with rendered citations, code graph, memories, MCP token)
- [x] **M6** — tests (pytest + vitest), seed demo, deploy configs + CI, security pass, docs

## Tests, seed & docs

```bash
make seed        # idempotent demo: user + indexed public repo + sample memories + MCP token
make test        # backend pytest (isolated repomind_test DB, pgvector)
cd frontend && npm test   # vitest: citation/memory rendering, error + format helpers
```

CI runs backend (ruff + pytest on a pgvector Postgres) and frontend (tsc + vitest +
build) on every push/PR — see [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

- **Architecture** — [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- **Security model** — [`SECURITY.md`](SECURITY.md)
- **Deploy (Railway + Vercel)** — [`DEPLOY.md`](DEPLOY.md)
- **Interview & resume pack** — [`docs/INTERVIEW.md`](docs/INTERVIEW.md)

## License

MIT
