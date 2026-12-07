"""Unit tests for citation verification — the product's trust promise."""

from __future__ import annotations

from app.services.llm.base import RetrievedContext
from app.services.retrieval.verify import verify_citations


def _ctx(path: str, start: int, end: int) -> RetrievedContext:
    return RetrievedContext(
        label=f"{path}:L{start}-L{end}",
        path=path,
        start_line=start,
        end_line=end,
        symbol=None,
        content=f"# file: {path}\ncode body here",
        score=1.0,
    )


def test_verified_citation_counts_toward_ratio():
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "The logic lives in [app/a.py:L12-L15]."
    citations, ratio = verify_citations(answer, contexts, {"app/a.py"})
    assert len(citations) == 1
    assert citations[0].status == "verified"
    assert citations[0].verified is True
    assert ratio == 1.0


def test_unverified_source_when_file_exists_but_range_not_retrieved():
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "See [app/a.py:L400-L410]."  # real file, range not in evidence
    citations, ratio = verify_citations(answer, contexts, {"app/a.py"})
    assert citations[0].status == "unverified_source"
    assert citations[0].verified is False
    assert ratio == 0.0


def test_hallucinated_when_path_absent_from_repo():
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "As implemented in [totally/made_up.py:L1-L5]."
    citations, ratio = verify_citations(answer, contexts, {"app/a.py"})
    assert citations[0].status == "hallucinated"
    assert ratio == 0.0


def test_mixed_answer_ratio_is_fraction_verified():
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "Real [app/a.py:L11-L12] and fake [ghost.py:L1-L2]."
    citations, ratio = verify_citations(answer, contexts, {"app/a.py"})
    statuses = {c.status for c in citations}
    assert statuses == {"verified", "hallucinated"}
    assert ratio == 0.5


def test_memory_tokens_do_not_pollute_verified_ratio():
    # [memory:<id>] must never be parsed as a file citation.
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "Per team note [memory:abc-123], see [app/a.py:L11-L12]."
    citations, ratio = verify_citations(answer, contexts, {"app/a.py"})
    assert len(citations) == 1  # only the file citation
    assert ratio == 1.0


def test_no_citations_gives_zero_ratio():
    citations, ratio = verify_citations("No references here.", [], set())
    assert citations == []
    assert ratio == 0.0


def test_duplicate_citations_counted_once():
    contexts = [_ctx("app/a.py", 10, 20)]
    answer = "[app/a.py:L11-L12] and again [app/a.py:L11-L12]."
    citations, _ = verify_citations(answer, contexts, {"app/a.py"})
    assert len(citations) == 1
