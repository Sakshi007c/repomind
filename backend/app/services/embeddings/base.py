from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Embedder(Protocol):
    """Common interface for every embedding provider."""

    dim: int
    name: str

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of documents (code chunks / memories)."""
        ...

    async def embed_query(self, text: str) -> list[float]:
        """Embed a single search query."""
        ...
