"""Pluggable embedding providers.

`get_embedder()` returns the provider configured by EMBEDDING_PROVIDER.
All providers return L2-normalized vectors of dimension settings.embedding_dim,
so cosine distance in pgvector behaves consistently across providers.
"""

from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.services.embeddings.base import Embedder
from app.services.embeddings.local import LocalEmbedder


@lru_cache
def get_embedder() -> Embedder:
    provider = settings.embedding_provider
    if provider == "local":
        return LocalEmbedder(settings.embedding_dim)
    if provider == "voyage":
        from app.services.embeddings.remote import VoyageEmbedder

        return VoyageEmbedder(settings.embedding_dim)
    if provider == "openai":
        from app.services.embeddings.remote import OpenAIEmbedder

        return OpenAIEmbedder(settings.embedding_dim)
    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider}")


__all__ = ["Embedder", "get_embedder"]
