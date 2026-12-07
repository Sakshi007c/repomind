"""Tests for per-repo API token service."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import AuthError, NotFoundError
from app.services import token_service

pytestmark = pytest.mark.asyncio


async def test_create_resolve_revoke(db_session: AsyncSession, repo_and_user):
    _user, repo = repo_and_user
    token, plaintext = await token_service.create_token(db_session, repo, name="mcp")
    await db_session.commit()
    assert plaintext.startswith("rmk_")
    assert token.token_prefix == plaintext[:12]
    assert token.last_used_at is None

    resolved = await token_service.resolve_token(db_session, plaintext)
    await db_session.commit()
    assert resolved.id == repo.id

    # resolving stamps last_used_at
    rows = await token_service.list_tokens(db_session, repo.id)
    assert rows[0].last_used_at is not None

    await token_service.revoke_token(db_session, repo.id, token.id)
    await db_session.commit()
    with pytest.raises(AuthError):
        await token_service.resolve_token(db_session, plaintext)


async def test_bad_token_rejected(db_session: AsyncSession, repo_and_user):
    with pytest.raises(AuthError):
        await token_service.resolve_token(db_session, "rmk_not_real")
    with pytest.raises(AuthError):
        await token_service.resolve_token(db_session, "garbage")


async def test_revoke_missing_raises(db_session: AsyncSession, repo_and_user):
    import uuid

    _user, repo = repo_and_user
    with pytest.raises(NotFoundError):
        await token_service.revoke_token(db_session, repo.id, uuid.uuid4())
