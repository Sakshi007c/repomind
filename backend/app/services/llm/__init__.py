"""Pluggable answer-synthesis providers (local stub / Anthropic Claude / OpenAI GPT)."""

from __future__ import annotations

from functools import lru_cache

from app.config import settings
from app.services.llm.base import LLMClient, LLMResult
from app.services.llm.local import LocalLLM


@lru_cache
def get_llm() -> LLMClient:
    if settings.llm_provider == "local":
        return LocalLLM()
    if settings.llm_provider == "anthropic":
        from app.services.llm.anthropic_client import AnthropicLLM

        return AnthropicLLM()
    if settings.llm_provider == "openai":
        from app.services.llm.openai_client import OpenAILLM

        return OpenAILLM()
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.llm_provider}")


__all__ = ["LLMClient", "LLMResult", "get_llm"]
