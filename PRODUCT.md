# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Engineering teams that work on a shared repository with AI coding agents (Cursor, Claude Code, Copilot, Claude Desktop). Several people and several agents need one grounded, durable understanding of the same codebase. Team members index a repo, ask questions about it, browse its symbol graph, record decisions and gotchas as memories, and hand agents a per-repo MCP token so the agents read and write that same memory.

## Product Purpose

RepoMind is a code-knowledge and memory layer for a repository. It indexes a repo into a code graph (tree-sitter symbols, imports, references) plus embeddings, answers questions with file:line citations that it checks against the source before showing them, and exposes the same knowledge to any MCP-speaking agent so context survives switching tools and sessions. Success means a team stops re-explaining its codebase to every tool, and can trust an answer because each citation is marked verified, unverified or hallucinated.

## Positioning

Citations are verified against the source, not just generated; retrieval expands along the code graph (imports/references) rather than returning top-k chunks only; and team memory is a separate high-trust layer that both people and agents write to over MCP.

## Operating Context

- Main app flow: sign in → Repositories (connect a public Git URL, watch indexing progress: queued, cloning, parsing, embedding, ready/failed) → per-repo tabs: Ask, Code graph, Memories, MCP.
- Ask: question box, answer with inline citation chips, a verified-ratio meter, model provider and latency, list of citations with status, memories used, recent-question history.
- Code graph: symbol search and kind filter, symbol detail (signature, docstring, source), graph neighbours (incoming/outgoing edges).
- Memories: semantic search, list of human- and agent-written notes with tags and an optional anchor path, create form.
- MCP: create/revoke per-repo `rmk_…` tokens (plaintext shown once), Claude Desktop config snippet, streamable-HTTP `/mcp` endpoint.
- Runs locally via Docker Compose; frontend deploys to Vercel; backend is FastAPI + Postgres/pgvector + Redis + ARQ worker.

## Capabilities and Constraints

- Frontend stack: React 18, TypeScript, Vite, Tailwind CSS 3, TanStack Query, React Router, lucide-react icons. Existing tests use Vitest + Testing Library.
- Parses Python and JS/TS/TSX. Accepts public GitHub/GitLab/Bitbucket repos; code is read, never executed.
- Works with zero API keys using deterministic local providers; Voyage embeddings and Claude synthesis are optional.
- Free tier: per-user daily query cap (default 200).
- Stage: MVP in progress.

## Brand Commitments

Name: RepoMind. No logo asset, tagline or brand palette has been made binding.

## Evidence on Hand

- README and `docs/` describe architecture and MCP tools (`search_code`, `explain_symbol`, `related`, `get_memory`, `save_memory`).
- No customers, testimonials, benchmarks, usage numbers or pricing exist. Do not fabricate any. Example data shown in marketing must be labelled as an example.

## Product Principles

1. Trust is shown, not claimed: verification status is visible wherever a citation appears.
2. One memory for people and agents: anything a person can see, an agent can reach over MCP, and vice versa.
3. Tool-agnostic: no surface should imply RepoMind belongs to one editor or one model vendor.
4. Plain, precise language for engineers; no hype.
