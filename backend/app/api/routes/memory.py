from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_owned_repo
from app.constants import AuthorType, MemorySource
from app.db import get_session
from app.models import Repository, User
from app.schemas.memory import MemoryCreateIn, MemoryHit, MemoryOut, MemorySearchIn
from app.services import memory_service

router = APIRouter()


@router.post("/{repo_id}/memories", response_model=MemoryOut, status_code=201)
async def create_memory(
    body: MemoryCreateIn,
    repo: Repository = Depends(get_owned_repo),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await memory_service.create_memory(
        session,
        repo.id,
        title=body.title,
        body=body.body,
        tags=body.tags,
        anchor_symbol_id=body.anchor_symbol_id,
        anchor_path=body.anchor_path,
        author_type=AuthorType.HUMAN,
        author_id=user.email,
        source=MemorySource.DASHBOARD,
    )


@router.get("/{repo_id}/memories", response_model=list[MemoryOut])
async def list_memories(
    limit: int = Query(default=50, ge=1, le=200),
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    return await memory_service.list_memories(session, repo.id, limit=limit)


@router.post("/{repo_id}/memories/search", response_model=list[MemoryHit])
async def search_memories(
    body: MemorySearchIn,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    hits = await memory_service.search_memories(session, repo.id, body.query, limit=body.limit)
    return [
        MemoryHit(**MemoryOut.model_validate(mem).model_dump(), score=round(score, 4))
        for mem, score in hits
    ]


@router.get("/{repo_id}/memories/{memory_id}", response_model=MemoryOut)
async def get_memory(
    memory_id: uuid.UUID,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    return await memory_service.get_memory(session, repo.id, memory_id)


@router.delete("/{repo_id}/memories/{memory_id}", status_code=204)
async def delete_memory(
    memory_id: uuid.UUID,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    await memory_service.delete_memory(session, repo.id, memory_id)
