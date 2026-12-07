from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class QueryIn(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class CitationOut(BaseModel):
    path: str
    start_line: int
    end_line: int
    status: str
    verified: bool
    symbol: str | None = None
    snippet: str | None = None


class ContextOut(BaseModel):
    label: str
    path: str
    start_line: int
    end_line: int
    symbol: str | None = None
    score: float


class MemoryRefOut(BaseModel):
    """A durable memory that informed an answer (not a verifiable file citation)."""

    id: str
    title: str
    anchor: str | None = None


class AnswerOut(BaseModel):
    question: str
    answer: str
    citations: list[CitationOut]
    contexts: list[ContextOut]
    memories: list[MemoryRefOut] = []
    verified_ratio: float
    grounded: bool
    latency_ms: int
    token_usage: int
    llm_provider: str


class QueryLogOut(BaseModel):
    id: uuid.UUID
    question: str
    answer: str
    verified_ratio: float
    latency_ms: int
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}
