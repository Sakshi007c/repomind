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
class MemoryContext:
    """A durable team/agent note recalled for a question.

    Memories are a *separate, high-trust* context class: the model may rely on
    them, but they are NOT verifiable file citations and never count toward
    verified_ratio. They are cited as [memory:<id>] (not [path:Lx-Ly]).
    """

    id: str
    title: str
    body: str
    anchor: str | None  # anchor_path or anchored symbol, for context only


@dataclass
class LLMResult:
    text: str
    token_usage: int


class LLMClient(Protocol):
    name: str

    async def synthesize(
        self,
        question: str,
        contexts: list[RetrievedContext],
        memories: list[MemoryContext] | None = None,
    ) -> LLMResult:
        """Answer the question grounded ONLY in contexts (cite [path:Lx-Ly]).

        `memories` are trusted notes the model may use and cite as [memory:<id>];
        they are not file-verifiable.
        """
        ...
