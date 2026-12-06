from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.constants import RepoStatus
from app.errors import ForbiddenError
from app.models import Repository, User
from app.services.ingestion.cloner import normalize_repo_url
from app.services.queue import enqueue_ingest


async def create_repo(
    session: AsyncSession, user: User, remote_url: str, branch: str | None
) -> Repository:
    # Early validation gives the user immediate feedback on a bad URL/host.
    clone_url, name = normalize_repo_url(remote_url)

    count = await session.scalar(
        select(func.count(Repository.id)).where(Repository.user_id == user.id)
    )
    if count is not None and count >= settings.free_tier_max_repos:
        raise ForbiddenError(
            f"Repository limit reached ({settings.free_tier_max_repos}). Delete one to add another."
        )

    repo = Repository(
        user_id=user.id,
        name=name,
        remote_url=remote_url.strip(),
        default_branch=branch or "",
        status=RepoStatus.QUEUED,
        progress=0,
    )
    session.add(repo)
    await session.flush()
    await enqueue_ingest(repo.id)
    return repo


async def list_repos(session: AsyncSession, user: User) -> list[Repository]:
    result = await session.scalars(
        select(Repository)
        .where(Repository.user_id == user.id)
        .order_by(Repository.created_at.desc())
    )
    return list(result)


async def reindex_repo(session: AsyncSession, repo: Repository) -> Repository:
    repo.status = RepoStatus.QUEUED
    repo.progress = 0
    repo.error = None
    repo.status_detail = "Re-index queued"
    await session.flush()
    await enqueue_ingest(repo.id)
    return repo


async def delete_repo(session: AsyncSession, repo: Repository, user: User) -> None:
    if repo.user_id != user.id:
        raise ForbiddenError("Not your repository")
    await session.delete(repo)
