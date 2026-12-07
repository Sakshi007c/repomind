# RepoMind — Architecture

> **TL;DR** — RepoMind turns a Git repository into a *verified* knowledge layer:
> a **code graph** (symbols + edges) and **vector embeddings** in Postgres, a
> retrieval pipeline that **checks every citation against source** and **expands
> along code dependencies**, a durable **memory** store, and an **MCP** surface so
> any agent shares the same ground truth. It runs with **zero external keys**
> (deterministic local providers) and upgrades to Voyage + Claude by flipping two
> env vars.

---

## 1. System overview

```
React/TS SPA (Vercel) ─┐
AI agents via MCP      ─┤──▶  FastAPI (API)  ──▶  Postgres 16 + pgvector  (graph + vectors)
                        │        │           └──▶  Redis                   (ARQ queue + cache)
                        │        └──▶ Voyage (embeddings) · Claude (synthesis)   [optional]
                        └──  ARQ worker:  clone → tree-sitter → chunk → embed
```

Two processes, one image:

- **API** (`uvicorn app.main:app`) — auth, repo CRUD, retrieval/Q&A, symbol browse,
  memory CRUD, token management. Stateless; scales horizontally.
- **Worker** (`arq app.worker.WorkerSettings`) — the ingestion pipeline. CPU-bound
  (parsing + embedding); the throughput bottleneck, scaled independently.

Shared state lives entirely in **Postgres** (durable) and **Redis** (ephemeral
queue + short answer cache). Nothing is kept in process memory between requests,
which is what makes the API horizontally scalable.

---

## 2. Data model (Postgres)

| Table | Role | Notes |
| --- | --- | --- |
| `users` | accounts | bcrypt password hash, `is_active` |
| `repositories` | one indexed repo | `status`, `progress`, counts, `last_indexed_sha` |
| `files` | one source file | `path`, `language`, `blob_sha`, `loc` |
| `symbols` | functions/classes/… | `qualified_name`, `start_line`/`end_line`, `signature`, `docstring` |
| `symbol_edges` | the **code graph** | `(src, dst, edge_type)` — `contains`, `reference`, … |
| `chunks` | embedded units | `content`, `embedding vector(1024)`, line span, `symbol_id` |
| `memories` | durable notes | `author_type` (human/agent), `source`, `tags`, `embedding`, optional anchor |
| `api_tokens` | per-repo MCP keys | `token_prefix` (plaintext) + `token_hash` (sha256) |
| `query_logs` | every answer | question, answer, citations JSON, `verified_ratio`, latency |

**Vectors.** `chunks.embedding` and `memories.embedding` are pgvector columns with
an **HNSW** index using **cosine** distance (`vector_cosine_ops`), 1024-dim. HNSW
gives sub-linear ANN search that stays fast as a repo grows; cosine pairs with
**L2-normalized** embeddings so similarity is a plain dot product.

**Why a graph table and not just chunks?** Top-k vector search answers "what looks
similar", not "what this code *depends on*". `symbol_edges` lets retrieval hop from
a matched symbol to its callers/callees — the multi-file-dependency problem plain
RAG misses (see §4).

---

## 3. Ingestion pipeline (worker)

`POST /api/repos` validates the URL and enqueues a job; the worker runs
`ingest_repository(session, repo_id)` through these phases, writing `status`/
`progress` so the dashboard can show live progress:

1. **Clone** (`cloning`, 5%) — shallow git clone into a temp dir. The URL is
   validated first (scheme, no inline creds, **host allow-list** — see §7) and the
   clone is size/time-bounded (`MAX_REPO_MB`, `CLONE_TIMEOUT_SECONDS`).
2. **Parse** (`parsing`, 25%) — walk source files (Python, JS/TS/TSX), parse each
   with **tree-sitter** into `ParsedSymbol`s (kind, name, qualified name, line span,
   signature, docstring, referenced names). Rows: `files`, `symbols`.
3. **Graph** (`parsing`, 45%) — build `symbol_edges`: `CONTAINS` from parent→child
   (class→method), `REFERENCE` by resolving each symbol's referenced names to known
   qualified names (bounded fan-out to avoid quadratic blow-ups).
4. **Chunk + embed** (`embedding`, 65→95%) — `build_chunks` slices source into
   symbol-aligned units, each prefixed with a `# file:` / `# symbol:` **header** so
   the embedding (and later the LLM) knows provenance. Embeddings are computed in
   batches and written to `chunks`.
5. **Ready** (`ready`, 100%) — stamp counts; on any exception the repo is marked
   `failed` with the error, and the temp clone is always cleaned up in `finally`.

The pipeline is **idempotent**: a re-index clears the repo's prior rows first, so
re-running is safe (the seed script relies on this).

---

## 4. Retrieval & grounded Q&A

`answer_question(session, repo, question, user_id)` is the heart of the product:

1. **Embed** the question (same provider as ingestion).
2. **Hybrid retrieve** — union of **vector** search (cosine ANN over `chunks`) and
   **lexical** search (identifier/keyword match). Hybrid beats either alone: vectors
   catch paraphrase, lexical catches exact symbol names the embedder may blur.
3. **Graph expansion** — for the top symbols, pull neighbours along `symbol_edges`
   (bounded by `RETRIEVAL_GRAPH_NEIGHBORS`). *This* is how a "how does X work?"
   answer can include the helper in another file that X calls.
4. **Rank & trim** to a token budget (`RETRIEVAL_FINAL_K`, `_TOKEN_BUDGET`).
5. **Merge memory** — top durable memories (semantic search over `memories`) are
   passed to synthesis as a **separate context class** (see §5).
6. **Synthesize** — the LLM composes an answer that cites code as `[path:Lx-Ly]` and
   memory as `[memory:<id>]`. The default **LocalLLM** is deterministic and
   extractive (no key); `LLM_PROVIDER=anthropic` swaps in Claude with the same
   prompt contract.
7. **Verify** (the trust promise) — `verify_citations` parses every `[path:Lx-Ly]`
   and classifies it:
   - `verified` — the cited range overlaps a chunk we actually retrieved and supplied;
   - `unverified_source` — the file exists but that range wasn't in the evidence;
   - `hallucinated` — the path doesn't exist in the repo.
   Only `verified` counts toward **`verified_ratio`**, so a fabricated citation is
   *caught*, not trusted. The answer, citations and ratio are persisted to
   `query_logs`.

### The citation contract (and why memory can't game it)

Code citations match the regex `\[([^\[\]\n]+?):L(\d+)-L(\d+)\]`. Memory is cited as
`[memory:<uuid>]`, which **cannot** match that pattern — so memories are surfaced as
their own high-trust class and are *structurally* excluded from `verified_ratio`.
A model can lean on team memory without ever inflating the code-grounding score.
(Backend `tests/test_retrieval.py` and frontend `AnswerView.test.tsx` both assert
this separation.)

---

## 5. Memory layer

Durable notes attached to a repo, authored by a **human** (dashboard) or an **agent**
(MCP `save_memory`). Each memory is embedded on write for semantic recall and may be
**anchored** to a symbol (which backfills its `anchor_path`). Memories are a distinct
trust tier: high-trust, human/agent-curated, and never conflated with machine-verified
code citations. This is what lets *context survive tool/session switches* — an agent
writes a decision once; every later session (any tool) reads it back.

---

## 6. MCP surface (tool-agnostic layer)

`app/mcp` exposes the same services as MCP tools so any agent shares one source of
truth:

- `search_code` → ranked snippets with `[path:Lx-Ly]` citations
- `explain_symbol`, `related` → symbol detail + code-graph neighbours
- `get_memory` (semantic recall), `save_memory` (agent-authored note)

Two transports:

- **stdio** (`python -m app.mcp`) — local agents launch the process; the
  `REPOMIND_API_TOKEN` env var binds the whole process to one repo (stored as a
  process-global, deliberately *not* a request ContextVar, so it can't fall back to
  env on a per-request path).
- **streamable-HTTP** (`--http`) — remote agents send the token per request as a
  Bearer header; the server runs stateless.

A per-repo token (`rmk_…`) both authenticates the client **and names the repo**, so
no repo id is ever passed by the agent.

---

## 7. Security model

See [`SECURITY.md`](../SECURITY.md) for the full threat model. Highlights:

- **AuthN** — JWT bearer for humans; opaque `rmk_` tokens for agents (stored as
  sha256, only the 12-char prefix is kept in clear for lookup/display).
- **AuthZ** — every repo-scoped route depends on `get_owned_repo`, which returns
  **404** (not 403) on a non-owned repo, so existence never leaks.
- **SSRF** — repo cloning is gated by scheme check, an inline-credential ban, and a
  **host allow-list** (`ALLOWED_GIT_HOSTS`). Git runs via argv (no shell).
- **Never executes indexed code** — it is only parsed (tree-sitter) and embedded.
- **Production guard** — the settings model refuses to boot in `APP_ENV=production`
  with a default/short `JWT_SECRET`, wildcard CORS, or `DEBUG=true`.

---

## 8. Provider abstraction (zero-key by default)

Embedding and LLM are behind interfaces resolved by env:

| Concern | Local default (no key) | Production |
| --- | --- | --- |
| Embeddings | `LocalEmbedder` (feature-hashed, L2-normalized, deterministic) | `voyage-code-3` / OpenAI |
| Synthesis | `LocalLLM` (extractive, deterministic) | Claude (`claude-opus-5-5`, …) |

This keeps the whole product **demoable and CI-testable offline**, while the exact
same retrieval/verification path runs in production — only the embedding/answer
quality changes.

---

## 9. Testing & CI

- **Backend** — `pytest` with an isolated `repomind_test` database (pgvector enabled,
  truncated per test). Unit tests (verify, security, embeddings, prompt/chunker) +
  DB/service tests (auth API, memory, tokens, symbols) + the end-to-end retrieval
  pipeline (citation + memory separation). `ruff` for lint.
- **Frontend** — `vitest` + Testing Library over jsdom: the citation/memory rendering
  split, the API error helper, and formatters. `tsc --noEmit` typecheck + `vite build`.
- **CI** (`.github/workflows/ci.yml`) — backend job with a pgvector Postgres service;
  frontend job runs tsc + vitest + build on every push/PR.

---

## 10. Key trade-offs

- **Postgres-for-everything (graph + vectors)** over a dedicated vector DB + graph DB:
  one store, transactional consistency between graph and vectors, pgvector's HNSW is
  enough at MVP scale. Revisit if vector volume dwarfs relational.
- **Symbol-aligned chunks** over fixed-size windows: citations map to real code units,
  which is what makes line-range verification meaningful.
- **Deterministic local providers** over mandatory keys: removes the demo/CI barrier
  and makes tests reproducible, at the cost of local answer quality (acceptable since
  the verification layer is provider-independent).
- **Verification as a first-class output** over trusting the model: the product's
  differentiator is that a wrong citation is labeled, not hidden.
