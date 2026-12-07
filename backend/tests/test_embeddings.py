"""Unit tests for the deterministic local embedder."""

from __future__ import annotations

import math

import pytest

from app.config import settings
from app.services.embeddings.local import LocalEmbedder


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=False))  # vectors are L2-normalized


@pytest.mark.asyncio
async def test_dim_and_normalization():
    emb = LocalEmbedder(settings.embedding_dim)
    v = await emb.embed_query("def with_metaclass(meta, *bases): ...")
    assert len(v) == settings.embedding_dim
    assert math.isclose(math.sqrt(sum(x * x for x in v)), 1.0, rel_tol=1e-5)


@pytest.mark.asyncio
async def test_deterministic():
    emb = LocalEmbedder(settings.embedding_dim)
    a = await emb.embed_query("portable metaclass helper")
    b = await emb.embed_query("portable metaclass helper")
    assert a == b


@pytest.mark.asyncio
async def test_empty_text_is_unit_vector():
    emb = LocalEmbedder(settings.embedding_dim)
    v = await emb.embed_query("")
    assert math.isclose(sum(x * x for x in v), 1.0, rel_tol=1e-5)


@pytest.mark.asyncio
async def test_similar_text_closer_than_dissimilar():
    emb = LocalEmbedder(settings.embedding_dim)
    q = await emb.embed_query("with_metaclass sets a metaclass portably")
    near = await emb.embed_query("with_metaclass metaclass portable base class")
    far = await emb.embed_query("unrelated database connection pooling retries")
    assert _cos(q, near) > _cos(q, far)
