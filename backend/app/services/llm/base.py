from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class RetrievedContext:
    """One evidence snippet passed to the LLM for grounded synthesis."""

    label: str          # e.g. "path/to/file.py:L10-L25"
    path: str
    start_line: int
    end_line: int
    symbol: str | None
    content: str
    score: float


@dataclass
class LLMResult:
    text: str
    token_usage: int


class LLMClient(Protocol):
    name: str

    async def synthesize(self, question: str, contexts: list[RetrievedContext]) -> LLMResult:
        """Answer the question grounded ONLY in contexts, citing [path:Lx-Ly]."""
        ...
