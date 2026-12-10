"""OpenAI / GPT-backed grounded synthesis via the Chat Completions REST API.

Uses httpx directly (like the remote embedders) so no extra SDK dependency is
needed. The system prompt and citation contract are identical to the Anthropic
path — only the HTTP shape differs — so verification and memory handling behave
the same regardless of provider.
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.errors import UpstreamError
from app.logging_config import get_logger
from app.services.llm.base import LLMResult, MemoryContext, RetrievedContext
from app.services.llm.prompt import SYSTEM_PROMPT, build_user_prompt

log = get_logger("app.llm.openai")

_URL = "https://api.openai.com/v1/chat/completions"
_TIMEOUT = httpx.Timeout(90.0, connect=15.0)


class OpenAILLM:
    name = "openai"

    def __init__(self):
        if not settings.openai_api_key:
            raise UpstreamError("OPENAI_API_KEY is not set")
        self._headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

    async def synthesize(
        self,
        question: str,
        contexts: list[RetrievedContext],
        memories: list[MemoryContext] | None = None,
    ) -> LLMResult:
        payload = {
            "model": settings.openai_llm_model,
            # Newer OpenAI models expect max_completion_tokens (o-series require it);
            # it is accepted by the gpt-4o / gpt-4.1 families too.
            "max_completion_tokens": settings.llm_max_tokens,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(question, contexts, memories)},
            ],
        }

        @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=20), reraise=True)
        async def _call() -> dict:
            async with httpx.AsyncClient(timeout=_TIMEOUT, trust_env=True) as client:
                resp = await client.post(_URL, headers=self._headers, json=payload)
                if resp.status_code >= 400:
                    raise UpstreamError(
                        f"openai synthesis failed: {resp.status_code} {resp.text[:300]}"
                    )
                return resp.json()

        try:
            data = await _call()
        except UpstreamError:
            raise
        except Exception as exc:  # pragma: no cover - network dependent
            log.warning("openai synthesis failed: %s", exc)
            raise UpstreamError(f"LLM synthesis failed: {exc}") from exc

        choices = data.get("choices") or []
        text = ""
        if choices:
            text = (choices[0].get("message", {}).get("content") or "").strip()
        usage = (data.get("usage") or {}).get("total_tokens", 0)
        return LLMResult(text=text, token_usage=usage)
