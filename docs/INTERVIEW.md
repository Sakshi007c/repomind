# RepoMind — Interview & Resume Pack

A talking-points kit for presenting RepoMind: a grounded, tool-agnostic
code-knowledge & memory layer with machine-verified citations and an MCP surface.

> **On metrics:** this project ships no fabricated numbers. Bracketed blanks like
> `[N]` are for you to fill from your own runs (e.g. index time on a repo you tried,
> `verified_ratio` on a sample question). Never quote a number you didn't measure.

---

## Resume bullets

Pick 3–4; tune the verbs to the role (backend vs. AI engineering).

- **Designed and built RepoMind**, a tool-agnostic code-knowledge layer that indexes
  a Git repo into a **verified code graph + pgvector embeddings** and answers
  "how does X work?" with citations it **checks against source** — hallucinated or
  out-of-evidence citations are labeled, not trusted.
- Built an **async FastAPI** backend (SQLAlchemy 2 + asyncpg, Alembic) with an **ARQ**
  worker that runs a **tree-sitter → chunk → embed** ingestion pipeline over Python
  and JS/TS, persisting a symbol graph (`contains`/`reference` edges) in **Postgres 16
  + pgvector (HNSW, cosine, 1024-dim)**.
- Implemented a **hybrid retrieval pipeline** (vector + lexical) with **code-graph
  expansion** along symbol edges, so answers include cross-file dependencies that
  top-k RAG misses, plus a **citation-verification** stage that computes a
  `verified_ratio` from source-checked line ranges.
- Exposed the knowledge layer over **MCP** (stdio + streamable-HTTP) with per-repo
  opaque tokens, so any agent (Claude Desktop, Cursor, …) reads/writes the same
  ground truth and **durable memory survives tool/session switches**.
- Made the system **run with zero external API keys** via deterministic local
  embedding/LLM providers (swappable for Voyage + Claude), enabling **offline demos
  and reproducible CI**; shipped **pytest + vitest** suites and a GitHub Actions
  pipeline with a pgvector Postgres service.
- Hardened for production: centralized **owner-scoped authorization** (404-not-403),
  **SSRF-guarded** repo cloning (host allow-list, no shell), bcrypt/JWT auth,
  hashed MCP tokens, and a **fail-fast config guard** that refuses weak secrets or
  wildcard CORS in production.

### 30-second pitch

> "AI coding tools forget context when you switch tools, and RAG over a big repo
> hallucinates citations and misses multi-file dependencies. RepoMind fixes both:
> it indexes a repo into a code graph plus embeddings in Postgres, answers questions
> by retrieving *and verifying every citation against the source*, expands retrieval
> along the dependency graph, and exposes all of it over MCP so any agent shares one
> source of truth. It runs with no API keys for demos and upgrades to Voyage + Claude
> for production."

---

## Q&A (30)

### System design & architecture

**1. What problem does RepoMind actually solve?**
Two linked problems. (a) *Context loss across tools* — assistants don't share state,
so decisions and explanations get re-derived every session. (b) *Ungrounded RAG* —
plain top-k retrieval over a repo hallucinates citations and misses dependencies that
live in other files. RepoMind answers with verified citations and a code graph, and
exposes the knowledge over MCP so it's shared.

**2. Give the one-paragraph architecture.**
A React SPA and MCP agents talk to an async FastAPI API. The API uses Postgres 16 +
pgvector for both the code graph and the vectors, and Redis for an ARQ job queue and
a short answer cache. An ARQ worker clones a repo, parses it with tree-sitter into
symbols and edges, chunks and embeds it. Retrieval is hybrid (vector + lexical) with
graph expansion, then an LLM synthesizes an answer whose citations are verified
against the retrieved source.

**3. Why split into an API and a worker?**
Different resource profiles and failure modes. The API is latency-sensitive, stateless,
and scales horizontally. Ingestion is CPU-bound (parsing + embedding) and long-running;
putting it behind a queue keeps request latency flat and lets me scale the worker
independently. Same Docker image, different start command.

**4. Walk me through what happens when a user connects a repo.**
`POST /api/repos` validates the URL (scheme, no creds, host allow-list) and enqueues an
ARQ job, returning immediately with status `queued`. The worker transitions the repo
through `cloning → parsing → embedding → ready`, writing `progress` so the dashboard
shows a live bar. On failure it records `failed` + the error; the temp clone is always
cleaned up.

**5. Why one Postgres for graph *and* vectors instead of a dedicated vector/graph DB?**
At MVP scale pgvector's HNSW is fast enough, and a single store gives transactional
consistency between the graph and the vectors (they're written in the same ingestion
transaction). It's one thing to operate, back up, and reason about. I'd revisit if
vector volume vastly outgrew the relational side, or if I needed graph queries deeper
than a few hops.

### Databases & vectors

**6. How are embeddings stored and searched?**
As a pgvector `vector(1024)` column on `chunks` (and `memories`), with an **HNSW** index
using `vector_cosine_ops`. HNSW is an approximate-nearest-neighbor graph index: it
trades a tiny bit of recall for sub-linear search that stays fast as rows grow.

**7. Why cosine distance, and why normalize?**
Embeddings are **L2-normalized** on write, so cosine similarity reduces to a dot product
and magnitude differences don't skew ranking. Cosine is the standard for semantic
similarity of text/code embeddings.

**8. HNSW vs IVFFlat — why HNSW?**
HNSW gives better recall/latency without needing a training/`lists` tuning step or a
populated table to build well, so it behaves predictably as a repo grows incrementally.
IVFFlat can use less memory and build faster, but needs tuning and a representative
sample. For an interactive, incrementally-indexed product HNSW is the safer default.

**9. How do you keep the embedding dimension consistent?**
`EMBEDDING_DIM` (1024) is config; the column type and every provider must agree. The
local provider produces 1024-dim vectors deterministically; Voyage's `voyage-code-3`
matches. Changing providers to a different dimension is a migration, not a runtime flip.

**10. How does the schema represent the code graph?**
`symbols` holds nodes (functions/classes/… with qualified name + line span). `symbol_edges`
holds `(src_symbol_id, dst_symbol_id, edge_type)` where `edge_type` is `contains`
(parent→child) or `reference` (resolved name use). That adjacency list is what retrieval
hops across.

**11. How do migrations work?**
Alembic. The backend runs `alembic upgrade head` on boot (baked into the Railway start
command and docker-compose), so a deploy always migrates before serving. The worker does
not migrate — only one process should.

### Ingestion & parsing

**12. Why tree-sitter instead of regex or language-specific ASTs?**
tree-sitter gives real, error-tolerant parse trees across many languages with one
interface, so I get accurate symbol boundaries (needed for line-range citations) for
Python and JS/TS/TSX without a parser per language. It's fast and incremental by design.

**13. How do you chunk code, and why does it matter?**
Chunks are **symbol-aligned** (a function/class region), not fixed-size windows, and each
chunk is prefixed with a `# file:` / `# symbol:` header. Symbol alignment means a citation
maps to a real code unit and its line range is meaningful to verify; the header gives the
embedder and the LLM provenance. The header is stripped before display.

**14. How are `reference` edges resolved without full type analysis?**
Each parsed symbol exposes the names it references; I resolve those against the map of
known qualified names, with bounded fan-out (cap candidates and refs per symbol) to avoid
quadratic edge explosions on common names. It's a pragmatic heuristic, not a type checker —
good enough to expand retrieval, cheap enough to run on every index.

**15. Is ingestion idempotent?**
Yes — a re-index clears the repo's existing files/symbols/edges/chunks first, then rebuilds.
That makes re-runs and the seed script safe, and means a partial failure can be retried
cleanly.

### Retrieval, RAG & verification

**16. Walk through answering a question.**
Embed the question → hybrid retrieve (vector ANN ∪ lexical) → expand along graph edges for
the top symbols → rank and trim to a token budget → merge top memories as a separate
context → LLM synthesizes with the citation contract → verify every citation against the
retrieved source → persist to `query_logs`.

**17. Why hybrid retrieval instead of pure vector search?**
Vectors capture paraphrase ("retry logic") but can blur exact identifiers; lexical catches
the exact symbol name a developer typed. Unioning them improves recall on both natural-
language and code-literal queries.

**18. What's the single most important idea in the project?**
**Citation verification.** After the LLM answers, I parse each `[path:Lx-Ly]` and classify
it: `verified` (overlaps a chunk we actually supplied), `unverified_source` (file exists,
range not in evidence), or `hallucinated` (path not in repo). Only `verified` counts toward
`verified_ratio`. The product's promise is that a fabricated citation is *labeled*, not
trusted.

**19. How is `verified_ratio` computed exactly?**
`verified_count / total_citations` over the parsed code citations (deduped). No citations →
`0.0`. It's independent of the LLM provider, so the trust layer is the same offline or with
Claude.

**20. How does graph expansion change answers vs. plain RAG?**
Plain top-k returns chunks that *look* similar. Graph expansion also pulls the callers/
callees of a matched symbol, so a "how does X work?" answer can include the helper X calls
in another file — the multi-file dependency that pure similarity search drops.

**21. Why let the LLM cite memory as `[memory:<id>]` — doesn't that pollute grounding?**
No, by construction. The code-citation regex `\[…:L\d+-L\d+\]` can't match `[memory:<uuid>]`,
so memory references are surfaced as their own high-trust class and are structurally
excluded from `verified_ratio`. An answer can lean on a team decision without inflating its
code-grounding score. Both a backend and a frontend test assert this.

**22. What stops prompt-injection from indexed code or memories?**
The LLM only *synthesizes*; it can't take actions, and its citations are verified against
source regardless of what the text says. Indexed code is never executed. Memory is scoped
per repo and authored only through authenticated paths. The residual risk is a misleading
answer, which the verification layer and the visible source snippets help the reader catch.

### MCP & the tool-agnostic layer

**23. What is MCP and why build on it?**
The Model Context Protocol is a standard way for agents to call tools and read resources.
Building RepoMind's surface as MCP tools means any MCP client — Claude Desktop, Cursor —
shares the same ground truth, which is the whole "tool-agnostic" point.

**24. What tools do you expose, and how is a request authenticated?**
`search_code`, `explain_symbol`, `related`, `get_memory`, `save_memory` — all reuse the same
services as the dashboard, so there's one source of truth. Auth is a per-repo opaque token
(`rmk_…`): over stdio it's a process-global env var binding the process to one repo; over
streamable-HTTP it's a per-request Bearer header.

**25. Why is the stdio token a process global, not a request-scoped ContextVar?**
Over stdio the whole process serves one repo, and a ContextVar set before the async runtime
didn't reliably propagate to the SDK's request tasks — which risked falling back to the env
token on an HTTP path. Making stdio a module global and keeping the ContextVar strictly for
per-request HTTP removed that footgun.

### Scaling, ops & reliability

**26. Where does this fall over at scale, and what do you do?**
The worker is the bottleneck (parse + embed). I'd scale worker replicas / `max_jobs`, batch
embeddings (already batched), and for very large repos add incremental indexing keyed on
`blob_sha` so only changed files re-embed. On the read side the API is stateless behind a
load balancer; pgvector HNSW and a short Redis answer cache carry query load; beyond that,
read replicas or partitioning by repo.

**27. How do health checks and deploys work?**
`/health` is a dependency-free liveness probe (used by the Railway healthcheck); `/api/ready`
verifies DB connectivity and reports providers. Deploys migrate on boot. CI must be green
(pytest + vitest + build) before merge.

**28. How did you make it testable and CI-friendly without external services?**
Deterministic local providers mean embeddings and answers are reproducible with no keys, so
tests assert exact behavior. Backend tests run against an isolated `repomind_test` pgvector
database (created/truncated per run); CI spins up a pgvector Postgres service container. The
frontend tests render components over jsdom and assert the citation/memory rendering split.

### Security

**29. Biggest security risks and your mitigations?**
(1) *SSRF* from cloning arbitrary URLs → scheme check, inline-credential ban, host allow-list,
argv (no shell), size/time bounds. (2) *AuthZ leaks* → every repo route is owner-scoped and
returns 404 not 403. (3) *Token/credential exposure* → bcrypt passwords, JWT expiry, MCP
tokens stored as sha256. (4) *Misconfiguration* → a production guard refuses weak `JWT_SECRET`,
wildcard CORS, or `DEBUG=true`. And indexed code is never executed.

**30. If you had another two weeks, what would you build next?**
Incremental re-indexing on push (webhook + `blob_sha` diff), secret-scanning/redaction of the
*indexed* content, edge rate-limiting, and an eval harness that scores `verified_ratio` and
answer quality across a question set per repo — so quality changes (new embedder, new model)
are measured, not guessed.

---

## Demo script (2 minutes)

1. `make seed` → shows a demo login + an indexed public repo + an MCP token.
2. Dashboard → open the repo → **Ask** "How does `with_metaclass` work?" → point out
   the **verified citations** and the `verified_ratio` meter.
3. Show a **memory** and ask a question it informs → the memory appears as its own
   high-trust chip, *not* a code citation.
4. Point an MCP client at the token → `search_code` returns the same cited snippets →
   "one source of truth across tools."
