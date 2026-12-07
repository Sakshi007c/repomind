"""Claude-backed grounded synthesis via the Anthropic SDK."""

from __future__ import annotations

from anthropic import AsyncAnthropic

from app.config import settings
from app.errors import UpstreamError
from app.logging_config import get_logger
from app.services.llm.base import LLMResult, MemoryContext, RetrievedContext
from app.services.llm.prompt import SYSTEM_PROMPT, build_user_prompt

log = get_logger("app.llm.anthropic")


class AnthropicLLM:
    name = "anthropic"

    def __init__(self):
        if not settings.anthropic_api_key:
            raise UpstreamError("ANTHROPIC_API_KEY is not set")
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def synthesize(
        self,
        question: str,
        contexts: list[RetrievedContext],
        memories: list[MemoryContext] | None = None,
    ) -> LLMResult:
        try:
            resp = await self._client.messages.create(
                model=settings.anthropic_model,
                max_tokens=settings.llm_max_tokens,
                system=SYSTEM_PROMPT,
                output_config={"effort": settings.anthropic_effort},
                messages=[
                    {"role": "user", "content": build_user_prompt(question, contexts, memories)}
                ],
            )
        except Exception as exc:  # pragma: no cover - network dependent
            log.warning("anthropic synthesis failed: %s", exc)
            raise UpstreamError(f"LLM synthesis failed: {exc}") from exc

        text = "".join(
            block.text for block in resp.content if getattr(block, "type", None) == "text"
        ).strip()
        usage = (resp.usage.input_tokens or 0) + (resp.usage.output_tokens or 0)
        return LLMResult(text=text, token_usage=usage)
