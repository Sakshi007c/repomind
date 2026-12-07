"""End-to-end retrieval pipeline tests (offline LocalLLM).

The central guarantee under test: team memory is merged into an answer as a
separate, high-trust context class and is deliberately excluded from
verified_ratio, which reflects *code* citations only.
"""

from __future__ import annotations

import re

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Chunk, File, Symbol
from app.services import memory_service
from app.services.embeddings import get_embedder
from app.services.retrieval.pipeline import answer_question

pytestmark = pytest.mark.asyncio

_CITATION_RE = re.compile(r"\[([^\[\]\n]+?):L(\d+)-L(\d+)\]")

_SOURCE = (
    "def connect_timeout(client, retries=3):\n"
    "    # exponential backoff on connect_timeout for the http client\n"
    "    for attempt in range(retries):\n"
    "        try:\n"
    "            return client.connect()\n"
    "        except TimeoutError:\n"
    "            backoff(attempt)\n"
)


async def _seed_code(session: AsyncSession, repo_id) -> None:
    f = File(repo_id=repo_id, path="net/client.py", language="python", blob_sha="s", loc=7)
    session.add(f)
    await session.flush()
    sym = Symbol(
        repo_id=repo_id, file_id=f.id, kind="function", name="connect_timeout",
        qualified_name="net/client.py::connect_timeout", start_line=1, end_line=7,
    )
    session.add(sym)
    await session.flush()

    content = f"# file: net/client.py\n# symbol: net/client.py::connect_timeout\n{_SOURCE}"
    emb = (await get_embedder().embed_documents([content]))[0]
    session.add(
        Chunk(
            repo_id=repo_id, file_id=f.id, symbol_id=sym.id, content=content,
            content_hash="c1", start_line=1, end_line=7, token_count=40, embedding=emb,
        )
    )
    await session.commit()


async def test_answer_cites_code_and_is_verified(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    await _seed_code(db_session, repo.id)

    out = await answer_question(
        db_session, repo, "How does connect_timeout handle retries?", _user.id
    )

    # A real code citation was produced and it verified against the retrieved chunk.
    cites = _CITATION_RE.findall(out["answer"])
    assert ("net/client.py", "1", "7") in cites
    assert out["grounded"] is True
    assert out["verified_ratio"] == 1.0
    assert all(c["verified"] for c in out["citations"])


async def test_memory_merges_without_polluting_verified_ratio(
    db_session: AsyncSession, repo_and_user
):
    _user, repo = repo_and_user
    await _seed_code(db_session, repo.id)
    mem = await memory_service.create_memory(
        db_session, repo.id,
        title="Retries are capped at 3 by ops policy",
        body="connect_timeout retries use exponential backoff, capped at 3 attempts",
    )
    await db_session.commit()

    out = await answer_question(
        db_session, repo, "How does connect_timeout handle retries?", _user.id
    )

    # Memory surfaced as its own class, cited as [memory:<id>].
    assert len(out["memories"]) == 1
    assert out["memories"][0]["id"] == str(mem.id)
    assert f"[memory:{mem.id}]" in out["answer"]

    # The memory citation must NOT be parsed as a code citation...
    code_cites = _CITATION_RE.findall(out["answer"])
    assert all(path != f"memory:{mem.id}" for path, _s, _e in code_cites)
    assert str(mem.id) not in {c["path"] for c in out["citations"]}

    # ...and verified_ratio still reflects only the (verified) code citation.
    assert out["verified_ratio"] == 1.0
    assert all(c["verified"] for c in out["citations"])


async def test_no_evidence_is_ungrounded(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user  # empty repo, no chunks
    out = await answer_question(db_session, repo, "where is the kafka consumer?", _user.id)
    assert out["grounded"] is False
    assert out["verified_ratio"] == 0.0
    assert out["citations"] == []
