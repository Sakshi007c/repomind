"""Deterministic, dependency-free embeddings.

Uses signed feature hashing over code-aware tokens (identifiers split on
camelCase / snake_case). No network, no API key — good enough for demos,
tests and CI, and lets the whole product run offline. Swap to Voyage/OpenAI
via EMBEDDING_PROVIDER for production-quality semantic retrieval.
"""

from __future__ import annotations

import hashlib
import re

import numpy as np

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CAMEL_RE = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")


def _tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for word in _TOKEN_RE.findall(text):
        tokens.append(word.lower())
        for part in word.split("_"):
            for sub in _CAMEL_RE.findall(part):
                if sub:
                    tokens.append(sub.lower())
    return tokens


def _hash(token: str) -> int:
    return int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "big")


class LocalEmbedder:
    name = "local"

    def __init__(self, dim: int):
        self.dim = dim

    def _embed(self, text: str) -> list[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = _tokenize(text)
        if not tokens:
            vec[0] = 1.0
            return vec.tolist()
        for tok in tokens:
            h = _hash(tok)
            idx = h % self.dim
            sign = 1.0 if (h >> 63) & 1 else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        else:
            vec[0] = 1.0
        return vec.tolist()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._embed(text)
