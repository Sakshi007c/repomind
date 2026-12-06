from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class RepoCreateIn(BaseModel):
    remote_url: str = Field(min_length=6, max_length=1024)
    branch: str | None = Field(default=None, max_length=255)


class RepoOut(BaseModel):
    id: uuid.UUID
    name: str
    remote_url: str
    default_branch: str
    status: str
    progress: int
    status_detail: str | None
    error: str | None
    file_count: int
    symbol_count: int
    chunk_count: int
    last_indexed_sha: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
