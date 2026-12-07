from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_owned_repo
from app.db import get_session
from app.models import Repository
from app.schemas.token import TokenCreatedOut, TokenCreateIn, TokenOut
from app.services import token_service

router = APIRouter()


@router.post("/{repo_id}/tokens", response_model=TokenCreatedOut, status_code=201)
async def create_token(
    body: TokenCreateIn,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    token, plaintext = await token_service.create_token(session, repo, name=body.name)
    return TokenCreatedOut(**TokenOut.model_validate(token).model_dump(), token=plaintext)


@router.get("/{repo_id}/tokens", response_model=list[TokenOut])
async def list_tokens(
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    return await token_service.list_tokens(session, repo.id)


@router.delete("/{repo_id}/tokens/{token_id}", status_code=204)
async def revoke_token(
    token_id: uuid.UUID,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    await token_service.revoke_token(session, repo.id, token_id)
