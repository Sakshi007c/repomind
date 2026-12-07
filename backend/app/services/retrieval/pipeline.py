"""Grounded Q&A retrieval pipeline.

Steps: embed query -> hybrid retrieval (vector + lexical) -> graph expansion
along symbol edges -> rank/trim -> LLM synthesis -> citation verification ->
persist QueryLog. Returns a structured answer with per-citation trust status.
"""

from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.logging_config import get_logger
from app.models import Chunk, File, QueryLog, Repository, SymbolEdge
from app.services.embeddings import get_embedder
from app.services.llm import get_llm
from app.services.llm.base import MemoryContext, RetrievedContext
from app.services.memory_service import search_memories
from app.services.retrieval.verify import verify_citations

log = get_logger("app.retrieval")

_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
_GRAPH_NEIGHBOR_CAP = 15
_TOKEN_BUDGET = 6000


@dataclass
class _Cand:
    chunk: Chunk
    score: float
    source: str


def _key_terms(question: str, limit: int = 6) -> list[str]:
    terms = {t for t in _IDENT_RE.findall(question)}
    return sorted(terms, key=len, reverse=True)[:limit]


def _label(path: str, start: int, end: int) -> str:
    return f"{path}:L{start}-L{end}"


def _symbol_from_header(content: str) -> str | None:
    for ln in content.splitlines():
        if ln.lstrip().startswith("# symbol:"):
            return ln.split("# symbol:", 1)[1].strip()
    return None


def _name_of(qname: str | None) -> str | None:
    if not qname:
        return None
    last = qname.split("::")[-1]
    return last.split("#")[0].lower()  # drop any line-disambiguator suffix


async def _vector_search(session: AsyncSession, repo_id, q_vec) -> list[tuple[Chunk, float]]:
    dist = Chunk.embedding.cosine_distance(q_vec).label("dist")
    stmt = (
        select(Chunk, dist)
        .where(Chunk.repo_id == repo_id)
        .order_by(dist)
        .limit(settings.retrieval_vector_k)
    )
    return [(row[0], float(row[1])) for row in (await session.execute(stmt)).all()]


async def _lexical_search(session: AsyncSession, repo_id, terms: list[str]) -> list[Chunk]:
    if not terms:
        return []
    conds = [Chunk.content.ilike(f"%{t}%") for t in terms]
    stmt = (
        select(Chunk)
        .where(Chunk.repo_id == repo_id, or_(*conds))
        .limit(settings.retrieval_lexical_k)
    )
    return list((await session.scalars(stmt)).all())


async def _graph_expand(session: AsyncSession, repo_id, symbol_ids: set[uuid.UUID]) -> list[Chunk]:
    if not symbol_ids:
        return []
    ids = list(symbol_ids)
    stmt = select(SymbolEdge).where(
        SymbolEdge.repo_id == repo_id,
        or_(SymbolEdge.src_symbol_id.in_(ids), SymbolEdge.dst_symbol_id.in_(ids)),
    ).limit(300)
    edges = list((await session.scalars(stmt)).all())

    neighbors: set[uuid.UUID] = set()
    for e in edges:
        for sid in (e.src_symbol_id, e.dst_symbol_id):
            if sid not in symbol_ids:
                neighbors.add(sid)
        if len(neighbors) >= _GRAPH_NEIGHBOR_CAP:
            break
    if not neighbors:
        return []

    stmt = (
        select(Chunk)
        .where(Chunk.repo_id == repo_id, Chunk.symbol_id.in_(list(neighbors)))
        .order_by(Chunk.start_line)
    )
    rows = list((await session.scalars(stmt)).all())
    # one chunk per neighbor symbol
    out, seen = [], set()
    for c in rows:
        if c.symbol_id in seen:
            continue
        seen.add(c.symbol_id)
        out.append(c)
    return out


async def _build_contexts(session: AsyncSession, repo: Repository, question: str) -> list[RetrievedContext]:
    embedder = get_embedder()
    q_vec = await embedder.embed_query(question)

    terms = _key_terms(question)
    terms_lower = [t.lower() for t in terms]

    # Collect candidate chunks from three sources, tracking vector distance & origin.
    vec_score: dict[uuid.UUID, float] = {}
    origin: dict[uuid.UUID, str] = {}
    pool: dict[uuid.UUID, Chunk] = {}

    for chunk, dist in await _vector_search(session, repo.id, q_vec):
        vec_score[chunk.id] = max(0.0, 1.0 - dist)
        origin[chunk.id] = "vector"
        pool[chunk.id] = chunk

    for chunk in await _lexical_search(session, repo.id, terms):
        pool.setdefault(chunk.id, chunk)
        origin.setdefault(chunk.id, "lexical")

    symbol_ids = {c.symbol_id for c in pool.values() if c.symbol_id}
    for chunk in await _graph_expand(session, repo.id, symbol_ids):
        if chunk.id not in pool:
            pool[chunk.id] = chunk
            origin[chunk.id] = "graph"

    # Composite score: semantic + lexical term matches + strong symbol-name match
    # + small graph bonus. This breaks ties the local embedder can't (and sharpens
    # ranking with real embeddings too).
    cands: dict[uuid.UUID, _Cand] = {}
    for cid, chunk in pool.items():
        content_lower = chunk.content.lower()
        term_matches = sum(1 for t in terms_lower if t in content_lower)
        sym_name = _name_of(_symbol_from_header(chunk.content))
        name_hit = bool(sym_name and sym_name in terms_lower)
        score = (
            vec_score.get(cid, 0.0)
            + 0.08 * term_matches
            + (0.5 if name_hit else 0.0)
            + (0.1 if origin[cid] == "graph" else 0.0)
        )
        cands[cid] = _Cand(chunk, score, origin[cid])

    ranked = sorted(cands.values(), key=lambda c: c.score, reverse=True)

    # Resolve file paths / symbol names for the selected chunks.
    file_ids = {c.chunk.file_id for c in ranked}
    files = {
        f.id: f
        for f in (await session.scalars(select(File).where(File.id.in_(list(file_ids))))).all()
    }

    contexts: list[RetrievedContext] = []
    budget = 0
    for cand in ranked:
        if len(contexts) >= settings.retrieval_final_k or budget > _TOKEN_BUDGET:
            break
        f = files.get(cand.chunk.file_id)
        if f is None:
            continue
        symbol_qname = _symbol_from_header(cand.chunk.content)
        contexts.append(
            RetrievedContext(
                label=_label(f.path, cand.chunk.start_line, cand.chunk.end_line),
                path=f.path,
                start_line=cand.chunk.start_line,
                end_line=cand.chunk.end_line,
                symbol=symbol_qname,
                content=cand.chunk.content,
                score=round(cand.score, 4),
            )
        )
        budget += cand.chunk.token_count
    return contexts


async def search_contexts(
    session: AsyncSession, repo: Repository, query: str, limit: int | None = None
) -> list[RetrievedContext]:
    """Public retrieval-only search (no LLM synthesis), for MCP `search_code`.

    Returns ranked code snippets the caller can read or synthesize over itself.
    """
    contexts = await _build_contexts(session, repo, query)
    if limit is not None:
        contexts = contexts[: max(1, limit)]
    return contexts


async def _memory_contexts(
    session: AsyncSession, repo: Repository, question: str
) -> list[MemoryContext]:
    if settings.retrieval_memory_k <= 0:
        return []
    hits = await search_memories(session, repo.id, question, limit=settings.retrieval_memory_k)
    return [
        MemoryContext(
            id=str(mem.id), title=mem.title, body=mem.body, anchor=mem.anchor_path
        )
        for mem, _score in hits
    ]


async def answer_question(
    session: AsyncSession, repo: Repository, question: str, user_id, source: str = "dashboard"
) -> dict:
    t0 = time.perf_counter()
    contexts = await _build_contexts(session, repo, question)
    memories = await _memory_contexts(session, repo, question)

    llm = get_llm()
    result = await llm.synthesize(question, contexts, memories)

    repo_paths = {
        p for (p,) in (
            await session.execute(select(File.path).where(File.repo_id == repo.id))
        ).all()
    }
    citations, verified_ratio = verify_citations(result.text, contexts, repo_paths)
    latency_ms = int((time.perf_counter() - t0) * 1000)

    citation_payload = [
        {
            "path": c.path, "start_line": c.start_line, "end_line": c.end_line,
            "status": c.status, "verified": c.verified, "symbol": c.symbol, "snippet": c.snippet,
        }
        for c in citations
    ]

    session.add(QueryLog(
        id=uuid.uuid4(), repo_id=repo.id, user_id=user_id,
        question=question, answer=result.text, citations=citation_payload,
        verified_ratio=verified_ratio, latency_ms=latency_ms,
        token_usage=result.token_usage, source=source,
    ))

    log.info("query repo=%s ctxs=%d mem=%d citations=%d verified_ratio=%.2f %dms",
             repo.name, len(contexts), len(memories), len(citations), verified_ratio, latency_ms)

    return {
        "question": question,
        "answer": result.text,
        "citations": citation_payload,
        "contexts": [
            {
                "label": c.label, "path": c.path, "start_line": c.start_line,
                "end_line": c.end_line, "symbol": c.symbol, "score": c.score,
            }
            for c in contexts
        ],
        # Memories are a separate, high-trust context class — surfaced distinctly
        # and deliberately excluded from verified_ratio (not file citations).
        "memories": [
            {"id": m.id, "title": m.title, "anchor": m.anchor} for m in memories
        ],
        "verified_ratio": round(verified_ratio, 3),
        "grounded": len(citations) > 0,
        "latency_ms": latency_ms,
        "token_usage": result.token_usage,
        "llm_provider": llm.name,
    }
