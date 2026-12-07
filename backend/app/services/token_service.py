"""Per-repo API tokens for MCP / programmatic clients.

A token is an opaque `rmk_...` string. Only its SHA-256 hash is stored; the
plaintext is returned exactly once, at creation. Presenting a valid token
authenticates a client *as that repository* — the MCP server never needs a
repo id, because the token already names one.
"""

from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_api_token, hash_api_token
from app.errors import AuthError, NotFoundError
from app.models import ApiToken, Repository


async def create_token(
    session: AsyncSession, repo: Repository, name: str = "mcp"
) -> tuple[ApiToken, str]:
    """Create a token for a repo. Returns (token_row, plaintext)."""
    plaintext, prefix, token_hash = generate_api_token()
    token = ApiToken(
        user_id=repo.user_id,
        repo_id=repo.id,
        name=name.strip() or "mcp",
        token_prefix=prefix,
        token_hash=token_hash,
    )
    session.add(token)
    await session.flush()
    return token, plaintext


async def list_tokens(session: AsyncSession, repo_id: uuid.UUID) -> list[ApiToken]:
    rows = await session.scalars(
        select(ApiToken)
        .where(ApiToken.repo_id == repo_id)
        .order_by(desc(ApiToken.created_at))
    )
    return list(rows)


async def revoke_token(
    session: AsyncSession, repo_id: uuid.UUID, token_id: uuid.UUID
) -> None:
    token = (
        await session.execute(
            select(ApiToken).where(ApiToken.repo_id == repo_id, ApiToken.id == token_id)
        )
    ).scalar_one_or_none()
    if token is None:
        raise NotFoundError("Token not found")
    await session.delete(token)


async def resolve_token(session: AsyncSession, raw_token: str) -> Repository:
    """Resolve a plaintext `rmk_...` token to its repository, or raise AuthError.

    Updates last_used_at as a side effect. Used by the API dependency and by the
    MCP server to authenticate every call.
    """
    raw = (raw_token or "").strip()
    if not raw.startswith("rmk_"):
        raise AuthError("Invalid API token")
    token_hash = hash_api_token(raw)
    token = (
        await session.execute(select(ApiToken).where(ApiToken.token_hash == token_hash))
    ).scalar_one_or_none()
    if token is None:
        raise AuthError("Invalid API token")

    repo = await session.get(Repository, token.repo_id)
    if repo is None:
        raise AuthError("Token's repository no longer exists")

    token.last_used_at = dt.datetime.now(dt.UTC)
    await session.flush()
    return repo
