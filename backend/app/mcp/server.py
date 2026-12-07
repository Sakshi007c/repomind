"""The RepoMind MCP server and its tools.

Authentication: every call is scoped to exactly one repository by a per-repo
`rmk_` API token. The token names the repo, so no tool takes a repo id.

  - stdio transport (default):  the token is read once from REPOMIND_API_TOKEN.
    This is how local agents (Claude Desktop, Cursor, ...) launch the server.
  - streamable-HTTP transport:  the token is read per request from the
    `Authorization: Bearer rmk_...` header (run stateless so requests don't
    share a session). Lets a hosted RepoMind serve remote agents.

Tools reuse the existing services in-process against a fresh DB session, so MCP
and the dashboard share one source of truth.
"""

from __future__ import annotations

import contextvars
import os

from mcp.server.mcpserver import MCPServer

from app import __version__
from app.db import SessionLocal
from app.errors import AppError
from app.logging_config import get_logger
from app.models import Repository
from app.services import memory_service, symbol_service, token_service
from app.services.retrieval.pipeline import search_contexts

log = get_logger("app.mcp")

# Per-request `rmk_` token, set by the HTTP middleware (one task per request).
_raw_token: contextvars.ContextVar[str | None] = contextvars.ContextVar("rmk_token", default=None)
# Process-wide token for stdio, where the whole server is bound to one repo.
# A plain global (not a ContextVar) so it is visible from the SDK's request tasks
# regardless of how they were spawned. Never set in HTTP mode.
_stdio_token: str | None = None

_INSTRUCTIONS = (
    "RepoMind gives you grounded, verifiable knowledge about one code repository, "
    "plus a durable memory you can read and write. Use search_code to find relevant "
    "source with exact [path:Lstart-Lend] locations; explain_symbol and related to "
    "navigate the code graph; get_memory to recall team/agent notes before answering; "
    "and save_memory to persist a durable finding so it survives tool/session switches. "
    "Always ground code claims in the citations search_code returns."
)


def _set_token(token: str | None) -> None:
    _raw_token.set(token)


async def _resolve_repo(session) -> Repository:
    # Per-request token (HTTP) takes priority; otherwise the process-wide stdio
    # token. The global avoids depending on ContextVar propagation across the
    # SDK's request tasks for the single-token stdio case.
    token = _raw_token.get() or _stdio_token
    if not token:
        raise ValueError(
            "No RepoMind API token provided. Set REPOMIND_API_TOKEN (stdio) or send "
            "an 'Authorization: Bearer rmk_...' header (HTTP)."
        )
    try:
        return await token_service.resolve_token(session, token)
    except AppError as exc:
        raise ValueError(str(exc)) from exc


async def _resolve_symbol(session, repo_id, name: str):
    """Best-effort name -> (symbol, path): exact qname, then exact name, else first."""
    rows = await symbol_service.list_symbols(session, repo_id, q=name, limit=50)
    if not rows:
        return None
    for sym, path in rows:
        if sym.qualified_name == name:
            return sym, path
    low = name.lower()
    for sym, path in rows:
        if sym.name.lower() == low:
            return sym, path
    return rows[0]


def _strip_header(content: str) -> str:
    return "\n".join(
        ln for ln in content.splitlines()
        if not ln.lstrip().startswith(("# file:", "# symbol:"))
    ).strip()


def build_mcp() -> MCPServer:
    mcp = MCPServer(
        name="repomind",
        title="RepoMind",
        instructions=_INSTRUCTIONS,
        version=__version__,
    )

    @mcp.tool(
        description=(
            "Search the repository's indexed code for a natural-language or keyword "
            "query. Returns ranked snippets with exact [path:Lstart-Lend] locations you "
            "can cite. Use this before answering any question about the code."
        )
    )
    async def search_code(query: str, limit: int = 8) -> dict:
        async with SessionLocal() as session:
            repo = await _resolve_repo(session)
            contexts = await search_contexts(session, repo, query, limit=limit)
            await session.commit()
        return {
            "repo": repo.name,
            "query": query,
            "results": [
                {
                    "citation": f"[{c.label}]",
                    "path": c.path,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "symbol": c.symbol,
                    "score": c.score,
                    "code": _strip_header(c.content),
                }
                for c in contexts
            ],
        }

    @mcp.tool(
        description=(
            "Look up a symbol (function/class/method) by name or fully-qualified name and "
            "return its kind, location, docstring and source. Use after search_code to read "
            "a definition in full."
        )
    )
    async def explain_symbol(name: str) -> dict:
        async with SessionLocal() as session:
            repo = await _resolve_repo(session)
            found = await _resolve_symbol(session, repo.id, name)
            if found is None:
                await session.commit()
                return {"found": False, "message": f"No symbol matching '{name}' in {repo.name}."}
            sym, _path = found
            symbol, path, source = await symbol_service.get_symbol(session, repo.id, sym.id)
            await session.commit()
        return {
            "found": True,
            "id": str(symbol.id),
            "name": symbol.name,
            "qualified_name": symbol.qualified_name,
            "kind": symbol.kind,
            "citation": f"[{path}:L{symbol.start_line}-L{symbol.end_line}]",
            "path": path,
            "start_line": symbol.start_line,
            "end_line": symbol.end_line,
            "signature": symbol.signature,
            "docstring": symbol.docstring,
            "source": source,
        }

    @mcp.tool(
        description=(
            "List graph neighbours of a symbol (callers, callees, imports, containment) via "
            "the code graph. Use to understand how a symbol connects to the rest of the repo."
        )
    )
    async def related(name: str, limit: int = 20) -> dict:
        async with SessionLocal() as session:
            repo = await _resolve_repo(session)
            found = await _resolve_symbol(session, repo.id, name)
            if found is None:
                await session.commit()
                return {"found": False, "message": f"No symbol matching '{name}' in {repo.name}."}
            sym, _path = found
            rows = await symbol_service.related_symbols(session, repo.id, sym.id, limit=limit)
            await session.commit()
        return {
            "found": True,
            "symbol": sym.qualified_name,
            "neighbours": [
                {
                    "direction": direction,
                    "edge_type": edge_type,
                    "name": n.name,
                    "qualified_name": n.qualified_name,
                    "kind": n.kind,
                    "citation": f"[{p}:L{n.start_line}-L{n.end_line}]",
                }
                for n, p, edge_type, direction in rows
            ],
        }

    @mcp.tool(
        description=(
            "Recall durable memories (team/agent notes) relevant to a query, ranked by "
            "semantic similarity. Check this before answering so you reuse prior knowledge "
            "instead of rediscovering it."
        )
    )
    async def get_memory(query: str, limit: int = 5) -> dict:
        async with SessionLocal() as session:
            repo = await _resolve_repo(session)
            hits = await memory_service.search_memories(session, repo.id, query, limit=limit)
            await session.commit()
        return {
            "repo": repo.name,
            "query": query,
            "memories": [
                {
                    "id": str(mem.id),
                    "title": mem.title,
                    "body": mem.body,
                    "tags": mem.tags,
                    "author_type": mem.author_type,
                    "anchor_path": mem.anchor_path,
                    "score": round(score, 4),
                }
                for mem, score in hits
            ],
        }

    @mcp.tool(
        description=(
            "Save a durable memory about this repository so it survives tool and session "
            "switches. Use for decisions, gotchas, conventions or answers worth keeping. "
            "Optionally anchor it to a file path. Returns the stored memory id."
        )
    )
    async def save_memory(
        title: str, body: str, tags: list[str] | None = None, anchor_path: str | None = None
    ) -> dict:
        from app.constants import AuthorType, MemorySource

        async with SessionLocal() as session:
            repo = await _resolve_repo(session)
            mem = await memory_service.create_memory(
                session,
                repo.id,
                title=title,
                body=body,
                tags=tags or [],
                anchor_path=anchor_path,
                author_type=AuthorType.AGENT,
                author_id="mcp",
                source=MemorySource.MCP,
            )
            await session.commit()
            mem_id = str(mem.id)
        return {"saved": True, "id": mem_id, "title": title, "repo": repo.name}

    return mcp


def run_stdio() -> None:
    """Run the MCP server over stdio, binding the token from REPOMIND_API_TOKEN."""
    import anyio

    global _stdio_token
    _stdio_token = os.environ.get("REPOMIND_API_TOKEN")
    if not _stdio_token:
        log.warning("REPOMIND_API_TOKEN is not set; tool calls will fail until it is.")
    mcp = build_mcp()
    log.info("RepoMind MCP server starting (stdio)")
    anyio.run(mcp.run_stdio_async)


def http_app(path: str = "/mcp"):
    """Return a stateless streamable-HTTP ASGI app with per-request token auth.

    Each request's `Authorization: Bearer rmk_...` header is bound to the call
    via a context variable. Stateless so requests never share a session.
    """
    from starlette.middleware.base import BaseHTTPMiddleware

    mcp = build_mcp()
    app = mcp.streamable_http_app(streamable_http_path=path, stateless_http=True)

    class _TokenMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            auth = request.headers.get("authorization", "")
            token = auth[7:].strip() if auth.lower().startswith("bearer ") else None
            _set_token(token)
            return await call_next(request)

    app.add_middleware(_TokenMiddleware)
    return app
