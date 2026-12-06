from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_owned_repo
from app.constants import RepoStatus
from app.db import get_session
from app.errors import ConflictError
from app.models import QueryLog, Repository, User
from app.schemas.query import AnswerOut, QueryIn, QueryLogOut
from app.services.retrieval.pipeline import answer_question
from app.services.usage import enforce_query_quota

router = APIRouter()


@router.post("/{repo_id}/query", response_model=AnswerOut)
async def ask(
    body: QueryIn,
    repo: Repository = Depends(get_owned_repo),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if repo.status != RepoStatus.READY:
        raise ConflictError(f"Repository is not ready (status: {repo.status}).")
    await enforce_query_quota(session, user)
    return await answer_question(session, repo, body.question, user.id, source="dashboard")


@router.get("/{repo_id}/queries", response_model=list[QueryLogOut])
async def query_history(
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    rows = await session.scalars(
        select(QueryLog)
        .where(QueryLog.repo_id == repo.id)
        .order_by(desc(QueryLog.created_at))
        .limit(20)
    )
    return list(rows)
