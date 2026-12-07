"""Durable memory layer.

A memory is a grounded note written by a human (dashboard) or an AI agent
(MCP). Memories are embedded so they can be recalled semantically and merged
into grounded answers as a *separate, high-trust context class* — they are
deliberately NOT treated as verifiable file citations (see retrieval pipeline).
"""

from __future__ import annotations

import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AuthorType, MemorySource
from app.errors import NotFoundError, ValidationError
from app.models import File, Memory, Symbol
from app.services.embeddings import get_embedder


def _embed_text(title: str, body: str) -> str:
    return f"{title}\n{body}"


async def _resolve_anchor(
    session: AsyncSession,
    repo_id: uuid.UUID,
    anchor_symbol_id: uuid.UUID | None,
    anchor_path: str | None,
) -> tuple[uuid.UUID | None, str | None]:
    if anchor_symbol_id is None:
        return None, anchor_path
    row = (
        await session.execute(
            select(File.path)
            .join(Symbol, Symbol.file_id == File.id)
            .where(Symbol.repo_id == repo_id, Symbol.id == anchor_symbol_id)
        )
    ).first()
    if row is None:
        raise ValidationError("anchor_symbol_id does not belong to this repository")
    # Prefer an explicit path, else derive from the anchored symbol's file.
    return anchor_symbol_id, anchor_path or row[0]


async def create_memory(
    session: AsyncSession,
    repo_id: uuid.UUID,
    *,
    title: str,
    body: str,
    tags: list[str] | None = None,
    anchor_symbol_id: uuid.UUID | None = None,
    anchor_path: str | None = None,
    author_type: str = AuthorType.HUMAN,
    author_id: str | None = None,
    source: str = MemorySource.DASHBOARD,
) -> Memory:
    anchor_symbol_id, anchor_path = await _resolve_anchor(
        session, repo_id, anchor_symbol_id, anchor_path
    )
    embedder = get_embedder()
    vec = (await embedder.embed_documents([_embed_text(title, body)]))[0]

    memory = Memory(
        repo_id=repo_id,
        author_type=str(author_type),
        author_id=author_id,
        source=str(source),
        title=title.strip(),
        body=body.strip(),
        tags=[t.strip() for t in (tags or []) if t.strip()],
        anchor_symbol_id=anchor_symbol_id,
        anchor_path=anchor_path,
        embedding=vec,
    )
    session.add(memory)
    await session.flush()
    return memory


async def list_memories(
    session: AsyncSession, repo_id: uuid.UUID, limit: int = 50
) -> list[Memory]:
    limit = max(1, min(limit, 200))
    rows = await session.scalars(
        select(Memory)
        .where(Memory.repo_id == repo_id)
        .order_by(desc(Memory.created_at))
        .limit(limit)
    )
    return list(rows)


async def get_memory(
    session: AsyncSession, repo_id: uuid.UUID, memory_id: uuid.UUID
) -> Memory:
    memory = (
        await session.execute(
            select(Memory).where(Memory.repo_id == repo_id, Memory.id == memory_id)
        )
    ).scalar_one_or_none()
    if memory is None:
        raise NotFoundError("Memory not found")
    return memory


async def delete_memory(
    session: AsyncSession, repo_id: uuid.UUID, memory_id: uuid.UUID
) -> None:
    memory = await get_memory(session, repo_id, memory_id)
    await session.delete(memory)


async def search_memories(
    session: AsyncSession, repo_id: uuid.UUID, query: str, limit: int = 5
) -> list[tuple[Memory, float]]:
    """Semantic recall: nearest memories by cosine distance. Score in [0, 1]."""
    limit = max(1, min(limit, 50))
    embedder = get_embedder()
    q_vec = await embedder.embed_query(query)
    dist = Memory.embedding.cosine_distance(q_vec).label("dist")
    rows = (
        await session.execute(
            select(Memory, dist)
            .where(Memory.repo_id == repo_id)
            .order_by(dist)
            .limit(limit)
        )
    ).all()
    return [(row[0], max(0.0, 1.0 - float(row[1]))) for row in rows]
