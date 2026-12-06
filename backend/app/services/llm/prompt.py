"""Shared prompt construction for grounded synthesis."""

from __future__ import annotations

from app.services.llm.base import RetrievedContext

SYSTEM_PROMPT = """You are RepoMind, a precise assistant that explains a codebase.

Rules:
- Answer ONLY using the provided CONTEXT snippets. Do not use outside knowledge.
- If the context is insufficient to answer, say so plainly. Never guess.
- Support every concrete claim with a citation in the EXACT format [path:Lstart-Lend],
  copied from a context header. Do not invent paths or line numbers.
- Prefer citing the most specific snippet. Keep the answer concise and technical.
"""


def build_user_prompt(question: str, contexts: list[RetrievedContext]) -> str:
    if not contexts:
        return (
            f"QUESTION:\n{question}\n\n"
            "CONTEXT:\n(no relevant code was retrieved)\n\n"
            "If there is no context, say the repository does not appear to contain this."
        )
    blocks = []
    for ctx in contexts:
        sym = f" ({ctx.symbol})" if ctx.symbol else ""
        blocks.append(f"[{ctx.label}]{sym}\n{ctx.content}")
    joined = "\n\n---\n\n".join(blocks)
    return f"QUESTION:\n{question}\n\nCONTEXT:\n{joined}"
