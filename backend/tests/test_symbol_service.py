"""Tests for symbol browse / graph-neighbour service."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import NotFoundError
from app.models import Chunk, File, Symbol, SymbolEdge
from app.services import symbol_service
from app.services.embeddings import get_embedder

pytestmark = pytest.mark.asyncio


async def _seed_graph(session: AsyncSession, repo_id):
    f = File(repo_id=repo_id, path="six.py", language="python", blob_sha="x", loc=50)
    session.add(f)
    await session.flush()

    caller = Symbol(
        repo_id=repo_id, file_id=f.id, kind="function", name="with_metaclass",
        qualified_name="six.py::with_metaclass", signature="with_metaclass(meta, *bases)",
        start_line=10, end_line=20,
    )
    callee = Symbol(
        repo_id=repo_id, file_id=f.id, kind="class", name="Meta",
        qualified_name="six.py::Meta", start_line=30, end_line=35,
    )
    session.add_all([caller, callee])
    await session.flush()

    session.add(
        SymbolEdge(
            repo_id=repo_id, src_symbol_id=caller.id, dst_symbol_id=callee.id,
            edge_type="reference",
        )
    )
    emb = (await get_embedder().embed_documents(["# file: six.py\n# symbol: six.py::with_metaclass\ndef with_metaclass(): ..."]))[0]
    session.add(
        Chunk(
            repo_id=repo_id, file_id=f.id, symbol_id=caller.id,
            content="# file: six.py\n# symbol: six.py::with_metaclass\ndef with_metaclass(meta, *bases):\n    pass",
            content_hash="h1", start_line=10, end_line=20, token_count=10, embedding=emb,
        )
    )
    await session.commit()
    return caller, callee


async def test_list_and_filter(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    await _seed_graph(db_session, repo.id)

    all_syms = await symbol_service.list_symbols(db_session, repo.id)
    assert len(all_syms) == 2

    hits = await symbol_service.list_symbols(db_session, repo.id, q="metaclass")
    assert [s.name for s, _ in hits] == ["with_metaclass"]

    classes = await symbol_service.list_symbols(db_session, repo.id, kind="class")
    assert [s.name for s, _ in classes] == ["Meta"]


async def test_get_symbol_includes_source(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    caller, _ = await _seed_graph(db_session, repo.id)
    sym, path, source = await symbol_service.get_symbol(db_session, repo.id, caller.id)
    assert path == "six.py"
    assert source is not None
    # chunk header lines are stripped from the reconstructed source
    assert "# file:" not in source
    assert "def with_metaclass" in source


async def test_related_direction(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    caller, callee = await _seed_graph(db_session, repo.id)

    out = await symbol_service.related_symbols(db_session, repo.id, caller.id)
    assert len(out) == 1
    nsym, _p, etype, direction = out[0]
    assert nsym.id == callee.id and etype == "reference" and direction == "outgoing"

    inc = await symbol_service.related_symbols(db_session, repo.id, callee.id)
    assert inc[0][3] == "incoming"


async def test_get_missing_symbol_raises(db_session: AsyncSession, repo_and_user):
    import uuid

    _user, repo = repo_and_user
    with pytest.raises(NotFoundError):
        await symbol_service.get_symbol(db_session, repo.id, uuid.uuid4())
