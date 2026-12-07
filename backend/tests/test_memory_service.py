"""Tests for the durable memory service."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AuthorType, MemorySource
from app.errors import NotFoundError, ValidationError
from app.models import File, Symbol
from app.services import memory_service

pytestmark = pytest.mark.asyncio


async def _make_symbol(session: AsyncSession, repo_id) -> Symbol:
    f = File(repo_id=repo_id, path="six.py", language="python", blob_sha="x", loc=10)
    session.add(f)
    await session.flush()
    sym = Symbol(
        repo_id=repo_id,
        file_id=f.id,
        kind="function",
        name="with_metaclass",
        qualified_name="six.py::with_metaclass",
        start_line=1,
        end_line=10,
    )
    session.add(sym)
    await session.commit()
    return sym


async def test_create_list_get_delete(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    mem = await memory_service.create_memory(
        db_session, repo.id, title="Note A", body="body", tags=["x", "y"]
    )
    await db_session.commit()
    assert mem.author_type == AuthorType.HUMAN
    assert mem.tags == ["x", "y"]

    listed = await memory_service.list_memories(db_session, repo.id)
    assert len(listed) == 1

    got = await memory_service.get_memory(db_session, repo.id, mem.id)
    assert got.title == "Note A"

    await memory_service.delete_memory(db_session, repo.id, mem.id)
    await db_session.commit()
    assert await memory_service.list_memories(db_session, repo.id) == []


async def test_get_missing_raises(db_session: AsyncSession, repo_and_user):
    import uuid

    _user, repo = repo_and_user
    with pytest.raises(NotFoundError):
        await memory_service.get_memory(db_session, repo.id, uuid.uuid4())


async def test_anchor_symbol_backfills_path(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    sym = await _make_symbol(db_session, repo.id)
    mem = await memory_service.create_memory(
        db_session, repo.id, title="Anchored", body="b", anchor_symbol_id=sym.id
    )
    await db_session.commit()
    assert mem.anchor_symbol_id == sym.id
    assert mem.anchor_path == "six.py"


async def test_anchor_from_other_repo_rejected(db_session: AsyncSession, repo_and_user):
    import uuid

    _user, repo = repo_and_user
    with pytest.raises(ValidationError):
        await memory_service.create_memory(
            db_session, repo.id, title="bad", body="b", anchor_symbol_id=uuid.uuid4()
        )


async def test_search_ranks_relevant_first(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    await memory_service.create_memory(
        db_session, repo.id, title="Metaclass helper",
        body="with_metaclass sets a metaclass portably across python versions",
        source=MemorySource.MCP, author_type=AuthorType.AGENT,
    )
    await memory_service.create_memory(
        db_session, repo.id, title="Release process",
        body="tag and push to pypi to cut a release",
    )
    await db_session.commit()

    hits = await memory_service.search_memories(
        db_session, repo.id, "how to set a metaclass portably", limit=2
    )
    assert hits[0][0].title == "Metaclass helper"
    assert hits[0][1] >= hits[1][1]  # score descending
