"""Shared FastAPI dependencies: current user, repo ownership."""

from __future__ import annotations

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db import get_session
from app.errors import AuthError, NotFoundError
from app.models import Repository, User
from app.services.token_service import resolve_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> User:
    if creds is None or not creds.credentials:
        raise AuthError("Missing bearer token")
    subject = decode_access_token(creds.credentials)
    try:
        user_id = uuid.UUID(subject)
    except ValueError:
        raise AuthError("Invalid token subject") from None
    user = await session.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("User not found or inactive")
    return user


async def get_owned_repo(
    repo_id: uuid.UUID,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Repository:
    repo = await session.get(Repository, repo_id)
    if repo is None or repo.user_id != user.id:
        raise NotFoundError("Repository not found")
    return repo


async def get_repo_by_token(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> Repository:
    """Authenticate a programmatic client by its per-repo `rmk_` API token.

    Unlike get_owned_repo, there is no repo id in the path and no JWT user: the
    token itself names the repository it unlocks.
    """
    if creds is None or not creds.credentials:
        raise AuthError("Missing API token")
    return await resolve_token(session, creds.credentials)
