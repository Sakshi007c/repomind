from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class MemoryCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1, max_length=20000)
    tags: list[str] = Field(default_factory=list, max_length=32)
    # Optional anchor into the code graph. Provide at most one; an anchor symbol
    # also back-fills anchor_path from the symbol's file.
    anchor_symbol_id: uuid.UUID | None = None
    anchor_path: str | None = Field(default=None, max_length=1024)


class MemoryOut(BaseModel):
    id: uuid.UUID
    title: str
    body: str
    tags: list[str]
    author_type: str
    author_id: str | None = None
    source: str
    anchor_symbol_id: uuid.UUID | None = None
    anchor_path: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MemorySearchIn(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=50)


class MemoryHit(MemoryOut):
    """A memory returned from semantic search, with its similarity score."""

    score: float
