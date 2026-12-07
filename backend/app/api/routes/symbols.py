from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_owned_repo
from app.db import get_session
from app.models import Repository
from app.schemas.symbol import RelatedEdge, SymbolDetail, SymbolSummary
from app.services import symbol_service

router = APIRouter()


def _summary(symbol, path: str) -> SymbolSummary:
    return SymbolSummary(
        id=symbol.id,
        name=symbol.name,
        qualified_name=symbol.qualified_name,
        kind=symbol.kind,
        path=path,
        start_line=symbol.start_line,
        end_line=symbol.end_line,
        signature=symbol.signature,
    )


@router.get("/{repo_id}/symbols", response_model=list[SymbolSummary])
async def list_symbols(
    q: str | None = Query(default=None, max_length=512),
    kind: str | None = Query(default=None, max_length=32),
    limit: int = Query(default=50, ge=1, le=200),
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    rows = await symbol_service.list_symbols(session, repo.id, q=q, kind=kind, limit=limit)
    return [_summary(sym, path) for sym, path in rows]


@router.get("/{repo_id}/symbols/{symbol_id}", response_model=SymbolDetail)
async def get_symbol(
    symbol_id: uuid.UUID,
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    symbol, path, source = await symbol_service.get_symbol(session, repo.id, symbol_id)
    return SymbolDetail(
        **_summary(symbol, path).model_dump(),
        docstring=symbol.docstring,
        source=source,
    )


@router.get("/{repo_id}/symbols/{symbol_id}/related", response_model=list[RelatedEdge])
async def related_symbols(
    symbol_id: uuid.UUID,
    limit: int = Query(default=30, ge=1, le=100),
    repo: Repository = Depends(get_owned_repo),
    session: AsyncSession = Depends(get_session),
):
    rows = await symbol_service.related_symbols(session, repo.id, symbol_id, limit=limit)
    return [
        RelatedEdge(edge_type=edge_type, direction=direction, symbol=_summary(sym, path))
        for sym, path, edge_type, direction in rows
    ]
