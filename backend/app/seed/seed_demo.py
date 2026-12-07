"""Seed a demo workspace: `make seed` (python -m app.seed.seed_demo).

Idempotent. Creates (or reuses) a demo user, connects + indexes a small public
repository inline (no worker needed), attaches a few sample memories, and mints
a fresh MCP token which it prints so you can wire up an agent immediately.

Design notes
------------
* Runs the ingestion pipeline *in-process* so the demo works without ARQ/Redis.
* Degrades gracefully offline: if the clone fails (no network), the user, repo
  row, memories and token are still created — only code indexing is skipped —
  so the dashboard and MCP auth remain demoable.
* The repo is configurable via SEED_REPO_URL; the default is intentionally tiny
  (single-module, pure-Python) so a full index finishes in a few seconds.
"""

from __future__ import annotations

import asyncio
import os
import sys

from sqlalchemy import delete, select

from app.constants import AuthorType, MemorySource, RepoStatus
from app.db import SessionLocal
from app.models import ApiToken, Repository, Symbol, User
from app.services import memory_service, token_service
from app.services.auth_service import register_user
from app.services.ingestion.cloner import normalize_repo_url
from app.services.ingestion.pipeline import ingest_repository

DEMO_EMAIL = os.getenv("SEED_EMAIL", "demo@repomind.dev")
DEMO_PASSWORD = os.getenv("SEED_PASSWORD", "demo-password-123")
DEMO_REPO_URL = os.getenv("SEED_REPO_URL", "https://github.com/benjaminp/six")
TOKEN_NAME = "demo-seed"


def _log(msg: str) -> None:
    print(f"  {msg}", flush=True)


async def _get_or_create_user(session) -> User:
    user = await session.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user:
        _log(f"user exists: {user.email}")
        return user
    user = await register_user(session, DEMO_EMAIL, DEMO_PASSWORD, display_name="Demo User")
    await session.flush()
    _log(f"created user: {user.email} (password: {DEMO_PASSWORD})")
    return user


async def _get_or_create_repo(session, user: User) -> Repository:
    _clone_url, name = normalize_repo_url(DEMO_REPO_URL)
    repo = await session.scalar(
        select(Repository).where(Repository.user_id == user.id, Repository.name == name)
    )
    if repo:
        _log(f"repo exists: {repo.name} (status={repo.status})")
        return repo
    repo = Repository(
        user_id=user.id,
        name=name,
        remote_url=DEMO_REPO_URL,
        default_branch="",
        status=RepoStatus.QUEUED,
        progress=0,
    )
    session.add(repo)
    await session.flush()
    _log(f"connected repo: {repo.name}")
    return repo


async def _index_repo(session, repo: Repository) -> None:
    """Run the pipeline inline. Never raises: the pipeline records FAILED itself."""
    if repo.status == RepoStatus.READY:
        _log(f"repo already indexed ({repo.file_count} files, {repo.chunk_count} chunks)")
        return
    _log(f"indexing {repo.remote_url} inline (this can take a few seconds)…")
    await ingest_repository(session, repo.id)
    await session.refresh(repo)
    if repo.status == RepoStatus.READY:
        _log(
            f"indexed: {repo.file_count} files, {repo.symbol_count} symbols, "
            f"{repo.chunk_count} chunks"
        )
    else:
        _log(f"⚠ indexing did not complete (status={repo.status}): {repo.error or 'unknown'}")
        _log("  (likely offline — user, memories and token are still usable)")


async def _seed_memories(session, repo: Repository) -> int:
    existing = await memory_service.list_memories(session, repo.id)
    if existing:
        _log(f"memories exist: {len(existing)} (skipping)")
        return len(existing)

    # Anchor one memory to a real symbol when indexing produced any.
    anchor_symbol = await session.scalar(
        select(Symbol).where(Symbol.repo_id == repo.id).limit(1)
    )

    samples = [
        {
            "title": "Why we vendor compatibility shims",
            "body": (
                "This module is deliberately dependency-free so it can be vendored "
                "into other projects. Keep it importable on a bare interpreter."
            ),
            "tags": ["architecture", "constraints"],
            "author_type": AuthorType.HUMAN,
            "source": MemorySource.DASHBOARD,
        },
        {
            "title": "Release process",
            "body": "Cut releases by tagging vX.Y.Z and pushing; CI publishes to PyPI.",
            "tags": ["ops", "release"],
            "author_type": AuthorType.HUMAN,
            "source": MemorySource.DASHBOARD,
        },
        {
            "title": "Agent note: metaclass helper is the tricky bit",
            "body": (
                "with_metaclass builds a temporary metaclass so the real one is applied "
                "the first time the class is used — the portable Py2/Py3 trick."
            ),
            "tags": ["gotcha"],
            "author_type": AuthorType.AGENT,
            "source": MemorySource.MCP,
        },
    ]
    for i, m in enumerate(samples):
        await memory_service.create_memory(
            session,
            repo.id,
            title=m["title"],
            body=m["body"],
            tags=m["tags"],
            author_type=m["author_type"],
            source=m["source"],
            # Anchor only the last (symbol-specific) note, if we have a symbol.
            anchor_symbol_id=anchor_symbol.id if (anchor_symbol and i == len(samples) - 1) else None,
        )
    _log(f"created {len(samples)} sample memories")
    return len(samples)


async def _mint_token(session, repo: Repository) -> str:
    # Drop any prior seed token so the freshly printed one is the only live seed token.
    await session.execute(
        delete(ApiToken).where(ApiToken.repo_id == repo.id, ApiToken.name == TOKEN_NAME)
    )
    _token, plaintext = await token_service.create_token(session, repo, name=TOKEN_NAME)
    await session.flush()
    _log("minted MCP token")
    return plaintext


def _print_summary(repo: Repository, token: str, mem_count: int) -> None:
    bar = "─" * 64
    print("\n" + bar)
    print("  RepoMind demo seeded")
    print(bar)
    print(f"  Dashboard login : {DEMO_EMAIL}  /  {DEMO_PASSWORD}")
    print(f"  Demo repo       : {repo.name}  (status: {repo.status})")
    print(f"  Memories        : {mem_count}")
    print(f"  MCP token       : {token}")
    print(bar)
    print("  Try it:")
    print("    • Dashboard  →  make fe-dev  then log in and open the repo")
    print('    • Ask        →  "How does with_metaclass work?"')
    print(f"    • MCP (stdio)→  REPOMIND_API_TOKEN={token} make mcp")
    print(bar + "\n", flush=True)


async def seed() -> None:
    async with SessionLocal() as session:
        print("Seeding RepoMind demo…", flush=True)
        user = await _get_or_create_user(session)
        repo = await _get_or_create_repo(session, user)
        await session.commit()

        await _index_repo(session, repo)
        await session.commit()

        mem_count = await _seed_memories(session, repo)
        token = await _mint_token(session, repo)
        await session.commit()

        _print_summary(repo, token, mem_count)


def main() -> None:
    try:
        asyncio.run(seed())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:  # pragma: no cover - top-level guard
        print(f"Seed failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
