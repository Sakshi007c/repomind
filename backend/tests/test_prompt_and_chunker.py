"""Unit tests for prompt construction and symbol-aware chunking."""

from __future__ import annotations

from app.services.ingestion.chunker import build_chunks
from app.services.llm.base import MemoryContext, RetrievedContext
from app.services.llm.prompt import SYSTEM_PROMPT, build_user_prompt


def _ctx() -> RetrievedContext:
    return RetrievedContext(
        label="app/a.py:L1-L3",
        path="app/a.py",
        start_line=1,
        end_line=3,
        symbol="app/a.py::f",
        content="# file: app/a.py\ndef f(): ...",
        score=1.0,
    )


def test_system_prompt_states_both_citation_contracts():
    assert "[path:Lstart-Lend]" in SYSTEM_PROMPT
    assert "[memory:<id>]" in SYSTEM_PROMPT


def test_user_prompt_includes_code_context():
    p = build_user_prompt("How does f work?", [_ctx()])
    assert "CODE CONTEXT" in p
    assert "[app/a.py:L1-L3]" in p
    assert "How does f work?" in p


def test_user_prompt_separates_memory_section():
    mem = MemoryContext(id="m1", title="Why f exists", body="Because reasons", anchor="app/a.py")
    p = build_user_prompt("q", [_ctx()], [mem])
    assert "TEAM MEMORY" in p
    assert "[memory:m1]" in p
    # memory body present, but memory is clearly in its own section before code
    assert p.index("TEAM MEMORY") < p.index("CODE CONTEXT")


def test_user_prompt_handles_no_context():
    p = build_user_prompt("q", [])
    assert "no relevant code" in p.lower()


def test_chunker_adds_file_header_and_respects_bounds():
    source = b"\n".join(f"line {i}".encode() for i in range(1, 130))
    chunks = build_chunks("pkg/mod.py", source, [])
    assert len(chunks) >= 2  # 129 lines / 60-line window
    for c in chunks:
        assert c.content.startswith("# file: pkg/mod.py")
        assert 1 <= c.start_line <= c.end_line <= 129
        assert len(c.content_hash) == 64


def test_chunker_dedupes_identical_bodies():
    source = b"same\nsame\nsame"
    chunks = build_chunks("x.py", source, [])
    hashes = [c.content_hash for c in chunks]
    assert len(hashes) == len(set(hashes))
