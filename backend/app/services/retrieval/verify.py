"""Citation verification — the product's trust promise.

Parses [path:Lstart-Lend] citations out of an answer and classifies each:
  - verified:          grounded in a snippet we actually retrieved and supplied
  - unverified_source: the file exists but the cited range wasn't in the evidence
  - hallucinated:      the file path does not exist in the repository

Only `verified` counts toward verified_ratio, so a model that fabricates a
citation is caught rather than trusted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.llm.base import RetrievedContext

_CITATION_RE = re.compile(r"\[([^\[\]\n]+?):L(\d+)-L(\d+)\]")


@dataclass
class VerifiedCitation:
    path: str
    start_line: int
    end_line: int
    status: str  # verified | unverified_source | hallucinated
    verified: bool
    symbol: str | None
    snippet: str | None


def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start <= b_end and b_start <= a_end


def _strip_header(content: str) -> str:
    return "\n".join(
        ln for ln in content.splitlines() if not ln.lstrip().startswith(("# file:", "# symbol:"))
    ).strip()


def verify_citations(
    answer: str,
    contexts: list[RetrievedContext],
    repo_file_paths: set[str],
) -> tuple[list[VerifiedCitation], float]:
    by_path: dict[str, list[RetrievedContext]] = {}
    for ctx in contexts:
        by_path.setdefault(ctx.path, []).append(ctx)

    seen: set[tuple[str, int, int]] = set()
    results: list[VerifiedCitation] = []

    for m in _CITATION_RE.finditer(answer):
        path, s, e = m.group(1).strip(), int(m.group(2)), int(m.group(3))
        key = (path, s, e)
        if key in seen:
            continue
        seen.add(key)

        match_ctx = None
        for ctx in by_path.get(path, []):
            if _overlaps(s, e, ctx.start_line, ctx.end_line):
                match_ctx = ctx
                break

        if match_ctx is not None:
            status, verified = "verified", True
            snippet = _strip_header(match_ctx.content)[:600]
            symbol = match_ctx.symbol
        elif path in repo_file_paths:
            status, verified, snippet, symbol = "unverified_source", False, None, None
        else:
            status, verified, snippet, symbol = "hallucinated", False, None, None

        results.append(
            VerifiedCitation(
                path=path, start_line=s, end_line=e,
                status=status, verified=verified, symbol=symbol, snippet=snippet,
            )
        )

    verified_count = sum(1 for c in results if c.verified)
    ratio = verified_count / len(results) if results else 0.0
    return results, ratio
