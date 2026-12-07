"""Symbol browse / graph-neighbour queries.

Backs the dashboard code browser and the MCP `explain_symbol` / `related`
tools. Every query is scoped by `repo_id`; a symbol id that belongs to another
repository is treated as not found.
"""

from __future__ import annotations

import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import NotFoundError
from app.models import Chunk, File, Symbol, SymbolEdge

_SOURCE_MAX_CHARS = 8000


def _strip_chunk_header(content: str) -> str:
    """Drop the injected '# file:' / '# symbol:' header lines added at chunking."""
    return "\n".join(
        ln for ln in content.splitlines()
        if not ln.lstrip().startswith(("# file:", "# symbol:"))
    ).strip()


async def list_symbols(
    session: AsyncSession,
    repo_id: uuid.UUID,
    q: str | None = None,
    kind: str | None = None,
    limit: int = 50,
) -> list[tuple[Symbol, str]]:
    """Return (symbol, file_path) pairs, optionally filtered by name/qualified_name/kind."""
    limit = max(1, min(limit, 200))
    stmt = (
        select(Symbol, File.path)
        .join(File, File.id == Symbol.file_id)
        .where(Symbol.repo_id == repo_id)
    )
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Symbol.name.ilike(like), Symbol.qualified_name.ilike(like))
        )
    if kind:
        stmt = stmt.where(Symbol.kind == kind.lower().strip())
    # Classes/functions before module-level noise; then alphabetical, stable by line.
    stmt = stmt.order_by(Symbol.name.asc(), Symbol.start_line.asc()).limit(limit)
    return [(row[0], row[1]) for row in (await session.execute(stmt)).all()]


async def get_symbol(
    session: AsyncSession, repo_id: uuid.UUID, symbol_id: uuid.UUID
) -> tuple[Symbol, str, str | None]:
    """Return (symbol, file_path, reconstructed_source) for one symbol in a repo."""
    row = (
        await session.execute(
            select(Symbol, File.path)
            .join(File, File.id == Symbol.file_id)
            .where(Symbol.repo_id == repo_id, Symbol.id == symbol_id)
        )
    ).first()
    if row is None:
        raise NotFoundError("Symbol not found")
    symbol, path = row[0], row[1]

    chunks = list(
        (
            await session.scalars(
                select(Chunk)
                .where(Chunk.repo_id == repo_id, Chunk.symbol_id == symbol_id)
                .order_by(Chunk.start_line.asc())
            )
        ).all()
    )
    source: str | None = None
    if chunks:
        parts = [_strip_chunk_header(c.content) for c in chunks]
        source = "\n".join(p for p in parts if p).strip()[:_SOURCE_MAX_CHARS] or None
    return symbol, path, source


async def related_symbols(
    session: AsyncSession, repo_id: uuid.UUID, symbol_id: uuid.UUID, limit: int = 30
) -> list[tuple[Symbol, str, str, str]]:
    """Return graph neighbours as (neighbour_symbol, file_path, edge_type, direction).

    Direction is relative to the given symbol: 'outgoing' when it is the edge
    source, 'incoming' when it is the destination.
    """
    limit = max(1, min(limit, 100))
    # Confirm the symbol belongs to this repo before expanding the graph.
    exists = await session.scalar(
        select(Symbol.id).where(Symbol.repo_id == repo_id, Symbol.id == symbol_id)
    )
    if exists is None:
        raise NotFoundError("Symbol not found")

    edges = list(
        (
            await session.scalars(
                select(SymbolEdge).where(
                    SymbolEdge.repo_id == repo_id,
                    or_(
                        SymbolEdge.src_symbol_id == symbol_id,
                        SymbolEdge.dst_symbol_id == symbol_id,
                    ),
                )
            )
        ).all()
    )

    # Map each neighbour to the first edge that reaches it (dedupe by neighbour).
    neighbour_meta: dict[uuid.UUID, tuple[str, str]] = {}
    for e in edges:
        if e.src_symbol_id == symbol_id:
            nid, direction = e.dst_symbol_id, "outgoing"
        else:
            nid, direction = e.src_symbol_id, "incoming"
        if nid == symbol_id or nid in neighbour_meta:
            continue
        neighbour_meta[nid] = (e.edge_type, direction)
        if len(neighbour_meta) >= limit:
            break

    if not neighbour_meta:
        return []

    rows = (
        await session.execute(
            select(Symbol, File.path)
            .join(File, File.id == Symbol.file_id)
            .where(Symbol.repo_id == repo_id, Symbol.id.in_(list(neighbour_meta)))
        )
    ).all()

    out: list[tuple[Symbol, str, str, str]] = []
    for sym, path in rows:
        edge_type, direction = neighbour_meta[sym.id]
        out.append((sym, path, edge_type, direction))
    # Stable order: outgoing first, then by name.
    out.sort(key=lambda t: (t[3] != "outgoing", t[0].name))
    return out
