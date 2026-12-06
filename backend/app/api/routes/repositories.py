from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_owned_repo
from app.db import get_session
from app.models import Repository, User
from app.schemas.repository import RepoCreateIn, RepoOut
from app.services import repo_service

router = APIRouter()


@router.post("", response_model=RepoOut, status_code=201)
async def create_repository(
    body: RepoCreateIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    repo = await repo_service.create_repo(session, user, body.remote_url, body.branch)
    return repo


@router.get("", response_model=list[RepoOut])
async def list_repositories(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await repo_service.list_repos(session, user)


@router.get("/{repo_id}", response_model=RepoOut)
async def get_repository(repo: Repository = Depends(get_owned_repo)):
    return repo


@router.post("/{repo_id}/reindex", response_model=RepoOut)
async def reindex_repository(
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    return await repo_service.reindex_repo(session, repo)


@router.delete("/{repo_id}", status_code=204)
async def delete_repository(
    repo: Repository = Depends(get_owned_repo),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await repo_service.delete_repo(session, repo, user)
