"""Turn parsed symbols + source into embeddable chunks.

Chunking is symbol-aware: one chunk per function/method keeps each unit of
behavior retrievable on its own. Classes contribute a header chunk (so the
class shows up) while their methods are chunked separately to avoid
duplicating large bodies. Files with no symbols fall back to line windows.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.constants import SymbolKind
from app.services.ingestion.parser import ParsedSymbol

_WINDOW = 60  # lines, for files/symbols without finer structure
_BIG_SYMBOL_LINES = 200
_CLASS_HEADER_LINES = 8


@dataclass
class ChunkData:
    content: str
    content_hash: str
    start_line: int
    end_line: int
    token_count: int
    symbol_qname: str | None


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _mk(path: str, lines: list[str], start: int, end: int, qname: str | None) -> ChunkData:
    body = "\n".join(lines[start - 1 : end])
    header = f"# file: {path}" + (f"\n# symbol: {qname}" if qname else "")
    content = f"{header}\n{body}".strip()
    return ChunkData(
        content=content,
        content_hash=_hash(content),
        start_line=start,
        end_line=end,
        token_count=max(1, len(content) // 4),
        symbol_qname=qname,
    )


def build_chunks(path: str, source: bytes, symbols: list[ParsedSymbol]) -> list[ChunkData]:
    text = source.decode("utf-8", "replace")
    lines = text.split("\n")
    n = len(lines)
    chunks: list[ChunkData] = []

    if not symbols:
        for start in range(1, n + 1, _WINDOW):
            end = min(start + _WINDOW - 1, n)
            if "".join(lines[start - 1 : end]).strip():
                chunks.append(_mk(path, lines, start, end, None))
        return chunks

    # Module-level preamble (imports / top-of-file) before the first symbol.
    first = min(s.start_line for s in symbols)
    if first > 2:
        end = min(first - 1, _WINDOW)
        if "".join(lines[0:end]).strip():
            chunks.append(_mk(path, lines, 1, end, None))

    for sym in symbols:
        start, end = sym.start_line, min(sym.end_line, n)
        if end < start:
            continue
        if sym.kind in (SymbolKind.CLASS, SymbolKind.INTERFACE):
            end = min(start + _CLASS_HEADER_LINES - 1, end)
            chunks.append(_mk(path, lines, start, end, sym.qualified_name))
            continue
        span = end - start + 1
        if span > _BIG_SYMBOL_LINES:
            for ws in range(start, end + 1, _WINDOW * 2):
                we = min(ws + _WINDOW * 2 - 1, end)
                chunks.append(_mk(path, lines, ws, we, sym.qualified_name))
        else:
            chunks.append(_mk(path, lines, start, end, sym.qualified_name))

    # De-duplicate identical chunk bodies.
    seen: set[str] = set()
    unique: list[ChunkData] = []
    for c in chunks:
        if c.content_hash in seen:
            continue
        seen.add(c.content_hash)
        unique.append(c)
    return unique
