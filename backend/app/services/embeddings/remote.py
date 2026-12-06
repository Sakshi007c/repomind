"""Remote embedding providers: Voyage (voyage-code-3) and OpenAI.

Both return 1024-dim vectors (Voyage via `output_dimension`, OpenAI via
`dimensions`). Requests are batched and retried with backoff.
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.errors import UpstreamError

_BATCH = 96
_TIMEOUT = httpx.Timeout(60.0, connect=15.0)


class _BaseRemoteEmbedder:
    name = "remote"

    def __init__(self, dim: int):
        self.dim = dim

    async def _post(self, payload: dict) -> dict:
        @retry(stop=stop_after_attempt(4), wait=wait_exponential(min=1, max=20), reraise=True)
        async def _call() -> dict:
            async with httpx.AsyncClient(timeout=_TIMEOUT, trust_env=True) as client:
                resp = await client.post(self.url, headers=self.headers, json=payload)
                if resp.status_code >= 400:
                    raise UpstreamError(
                        f"{self.name} embeddings failed: {resp.status_code} {resp.text[:200]}"
                    )
                return resp.json()

        return await _call()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), _BATCH):
            out.extend(await self._embed_batch(texts[i : i + _BATCH], is_query=False))
        return out

    async def embed_query(self, text: str) -> list[float]:
        return (await self._embed_batch([text], is_query=True))[0]

    async def _embed_batch(self, texts: list[str], *, is_query: bool) -> list[list[float]]:
        raise NotImplementedError


class VoyageEmbedder(_BaseRemoteEmbedder):
    name = "voyage"
    url = "https://api.voyageai.com/v1/embeddings"

    def __init__(self, dim: int):
        super().__init__(dim)
        if not settings.voyage_api_key:
            raise UpstreamError("VOYAGE_API_KEY is not set")
        self.headers = {"Authorization": f"Bearer {settings.voyage_api_key}"}

    async def _embed_batch(self, texts: list[str], *, is_query: bool) -> list[list[float]]:
        data = await self._post(
            {
                "model": settings.voyage_model,
                "input": texts,
                "input_type": "query" if is_query else "document",
                "output_dimension": self.dim,
            }
        )
        return [item["embedding"] for item in sorted(data["data"], key=lambda d: d["index"])]


class OpenAIEmbedder(_BaseRemoteEmbedder):
    name = "openai"
    url = "https://api.openai.com/v1/embeddings"

    def __init__(self, dim: int):
        super().__init__(dim)
        if not settings.openai_api_key:
            raise UpstreamError("OPENAI_API_KEY is not set")
        self.headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

    async def _embed_batch(self, texts: list[str], *, is_query: bool) -> list[list[float]]:
        data = await self._post(
            {
                "model": settings.openai_embedding_model,
                "input": texts,
                "dimensions": self.dim,
            }
        )
        return [item["embedding"] for item in sorted(data["data"], key=lambda d: d["index"])]
