from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TokenCreateIn(BaseModel):
    name: str = Field(default="mcp", min_length=1, max_length=120)


class TokenOut(BaseModel):
    id: uuid.UUID
    name: str
    token_prefix: str
    last_used_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenCreatedOut(TokenOut):
    """Returned once at creation — carries the plaintext token, shown only here."""

    token: str
