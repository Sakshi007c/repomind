"""Aggregate API router. Feature routers are added as milestones land."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import auth, memory, meta, query, repositories, symbols, tokens

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(repositories.router, prefix="/repos", tags=["repos"])
api_router.include_router(query.router, prefix="/repos", tags=["query"])
api_router.include_router(symbols.router, prefix="/repos", tags=["symbols"])
api_router.include_router(memory.router, prefix="/repos", tags=["memory"])
api_router.include_router(tokens.router, prefix="/repos", tags=["tokens"])
