"""Ingestion orchestrator: clone -> parse -> code graph -> chunk -> embed.

Runs inside the ARQ worker with its own DB session. Progress and status are
committed at each phase so the dashboard can poll live state.
"""

from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import EdgeType, RepoStatus
from app.logging_config import get_logger
from app.models import Chunk, File, Repository, Symbol, SymbolEdge
from app.services.embeddings import get_embedder
from app.services.ingestion import cloner
from app.services.ingestion.chunker import build_chunks
from app.services.ingestion.parser import parse_source
from app.services.ingestion.walker import iter_source_files

log = get_logger("app.ingestion.pipeline")

_MAX_REF_CANDIDATES = 8   # skip names that resolve to more than this (too common)
_MAX_REFS_PER_SYMBOL = 25
_EMBED_BATCH = 128


async def _set_status(
    session: AsyncSession, repo: Repository, status: str, progress: int, detail: str = ""
) -> None:
    repo.status = status
    repo.progress = progress
    repo.status_detail = detail
    await session.commit()


async def _clear_existing(session: AsyncSession, repo_id: uuid.UUID) -> None:
    # Re-index: wipe prior graph/chunks (cascades handle children).
    await session.execute(delete(Chunk).where(Chunk.repo_id == repo_id))
    await session.execute(delete(SymbolEdge).where(SymbolEdge.repo_id == repo_id))
    await session.execute(delete(Symbol).where(Symbol.repo_id == repo_id))
    await session.execute(delete(File).where(File.repo_id == repo_id))
    await session.commit()


async def ingest_repository(session: AsyncSession, repo_id: uuid.UUID) -> None:
    repo = await session.get(Repository, repo_id)
    if repo is None:
        log.error("repo %s not found", repo_id)
        return

    workdir: str | None = None
    try:
        await _clear_existing(session, repo_id)
        await _set_status(session, repo, RepoStatus.CLONING, 5, "Cloning repository")

        clone_url, name = cloner.normalize_repo_url(repo.remote_url)
        repo.name = name
        cloned = await cloner.clone_repo(clone_url, repo.default_branch or None)
        workdir = cloned.workdir
        repo.last_indexed_sha = cloned.head_sha
        repo.default_branch = cloned.default_branch

        # --- Parse phase ---
        await _set_status(session, repo, RepoStatus.PARSING, 25, "Parsing source files")
        file_rows: dict[str, File] = {}
        parsed_by_file: dict[str, list] = {}

        for relpath, language, data in iter_source_files(workdir):
            blob_sha = hashlib.sha256(data).hexdigest()
            loc = data.count(b"\n") + 1
            f = File(
                id=uuid.uuid4(), repo_id=repo_id, path=relpath,
                language=language, blob_sha=blob_sha, loc=loc,
            )
            session.add(f)
            file_rows[relpath] = f
            parsed_by_file[relpath] = parse_source(relpath, language, data)

        await session.flush()

        # --- Symbols ---
        qname_to_symbol: dict[str, Symbol] = {}
        name_to_qnames: dict[str, list[str]] = {}
        for relpath, parsed in parsed_by_file.items():
            f = file_rows[relpath]
            for ps in parsed:
                sym = Symbol(
                    id=uuid.uuid4(), repo_id=repo_id, file_id=f.id,
                    kind=ps.kind, name=ps.name, qualified_name=ps.qualified_name,
                    signature=ps.signature, docstring=ps.docstring,
                    start_line=ps.start_line, end_line=ps.end_line,
                )
                session.add(sym)
                qname_to_symbol[ps.qualified_name] = sym
                name_to_qnames.setdefault(ps.name, []).append(ps.qualified_name)
        await session.flush()

        # --- Edges (CONTAINS + REFERENCE) ---
        await _set_status(session, repo, RepoStatus.PARSING, 45, "Building code graph")
        edge_keys: set[tuple] = set()
        for parsed in parsed_by_file.values():
            for ps in parsed:
                src = qname_to_symbol.get(ps.qualified_name)
                if src is None:
                    continue
                if ps.parent_qname and ps.parent_qname in qname_to_symbol:
                    parent = qname_to_symbol[ps.parent_qname]
                    key = (parent.id, src.id, EdgeType.CONTAINS)
                    if key not in edge_keys:
                        edge_keys.add(key)
                        session.add(SymbolEdge(
                            id=uuid.uuid4(), repo_id=repo_id,
                            src_symbol_id=parent.id, dst_symbol_id=src.id,
                            edge_type=EdgeType.CONTAINS,
                        ))
                refs = 0
                for ref_name in ps.referenced_names:
                    candidates = name_to_qnames.get(ref_name)
                    if not candidates or len(candidates) > _MAX_REF_CANDIDATES:
                        continue
                    for cand_qname in candidates:
                        if cand_qname == ps.qualified_name:
                            continue
                        dst = qname_to_symbol[cand_qname]
                        key = (src.id, dst.id, EdgeType.REFERENCE)
                        if key in edge_keys:
                            continue
                        edge_keys.add(key)
                        session.add(SymbolEdge(
                            id=uuid.uuid4(), repo_id=repo_id,
                            src_symbol_id=src.id, dst_symbol_id=dst.id,
                            edge_type=EdgeType.REFERENCE,
                        ))
                        refs += 1
                        if refs >= _MAX_REFS_PER_SYMBOL:
                            break
                    if refs >= _MAX_REFS_PER_SYMBOL:
                        break
        await session.commit()

        # --- Chunk + embed ---
        await _set_status(session, repo, RepoStatus.EMBEDDING, 65, "Embedding code")
        all_chunks: list[tuple[str, object]] = []  # (relpath, ChunkData)
        for relpath, _lang, data in iter_source_files(workdir):
            parsed = parsed_by_file.get(relpath, [])
            for ch in build_chunks(relpath, data, parsed):
                all_chunks.append((relpath, ch))

        embedder = get_embedder()
        total = len(all_chunks)
        for i in range(0, total, _EMBED_BATCH):
            batch = all_chunks[i : i + _EMBED_BATCH]
            vectors = await embedder.embed_documents([c.content for _r, c in batch])
            for (relpath, ch), vec in zip(batch, vectors, strict=True):
                f = file_rows.get(relpath)
                if f is None:
                    continue
                sym = qname_to_symbol.get(ch.symbol_qname) if ch.symbol_qname else None
                session.add(Chunk(
                    id=uuid.uuid4(), repo_id=repo_id, file_id=f.id,
                    symbol_id=sym.id if sym else None,
                    content=ch.content, content_hash=ch.content_hash,
                    start_line=ch.start_line, end_line=ch.end_line,
                    token_count=ch.token_count, embedding=vec,
                ))
            await session.commit()
            if total:
                pct = 65 + int(30 * min(i + _EMBED_BATCH, total) / total)
                repo.progress = pct
                await session.commit()

        repo.file_count = len(file_rows)
        repo.symbol_count = len(qname_to_symbol)
        repo.chunk_count = total
        await _set_status(session, repo, RepoStatus.READY, 100, "Indexed")
        log.info("indexed %s: %d files, %d symbols, %d chunks",
                 repo.name, repo.file_count, repo.symbol_count, repo.chunk_count)

    except Exception as exc:
        log.exception("ingestion failed for repo %s", repo_id)
        await session.rollback()
        repo = await session.get(Repository, repo_id)
        if repo:
            repo.status = RepoStatus.FAILED
            repo.error = str(exc)[:1000]
            repo.status_detail = "Ingestion failed"
            await session.commit()
    finally:
        if workdir:
            cloner.cleanup(workdir)
