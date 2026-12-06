"""Readiness / liveness endpoints that verify datastore connectivity."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.config import settings
from app.db import get_session

router = APIRouter(tags=["meta"])


@router.get("/ready")
async def ready(session: AsyncSession = Depends(get_session)):
    db_ok = True
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "version": __version__,
        "db": db_ok,
        "embedding_provider": settings.embedding_provider,
        "llm_provider": settings.llm_provider,
    }
