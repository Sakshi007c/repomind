"""FastAPI application entrypoint."""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.router import api_router
from app.config import settings
from app.errors import AppError
from app.logging_config import configure_logging, get_logger, request_id_ctx

configure_logging("DEBUG" if settings.debug else "INFO")
log = get_logger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("RepoMind API starting (env=%s, embeddings=%s, llm=%s)",
             settings.app_env, settings.embedding_provider, settings.llm_provider)
    yield
    log.info("RepoMind API shutting down")


app = FastAPI(
    title=settings.api_title,
    version=__version__,
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    request_id_ctx.set(rid)
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    response.headers["x-request-id"] = rid
    response.headers["x-response-time-ms"] = f"{elapsed:.1f}"
    log.info("%s %s -> %s (%.1fms)", request.method, request.url.path,
             response.status_code, elapsed)
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


app.include_router(api_router, prefix="/api")


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "version": __version__}
