"""Shared prompt construction for grounded synthesis."""

from __future__ import annotations

from app.services.llm.base import MemoryContext, RetrievedContext

SYSTEM_PROMPT = """You are RepoMind, a precise assistant that explains a codebase.

Rules:
- Answer using the provided CODE CONTEXT snippets and, when relevant, the TEAM MEMORY notes.
  Do not use outside knowledge about this repository.
- If the context is insufficient to answer, say so plainly. Never guess.
- Support every concrete claim about the code with a citation in the EXACT format
  [path:Lstart-Lend], copied from a code-context header. Do not invent paths or line numbers.
- TEAM MEMORY notes are trusted human/agent knowledge. You may rely on them, but they are
  NOT source citations: cite a memory only as [memory:<id>], never as a file range, and
  prefer a code citation whenever the claim is about the code itself.
- Prefer citing the most specific snippet. Keep the answer concise and technical.
"""


def _memory_block(memories: list[MemoryContext]) -> str:
    blocks = []
    for m in memories:
        anchor = f" (anchor: {m.anchor})" if m.anchor else ""
        blocks.append(f"[memory:{m.id}] {m.title}{anchor}\n{m.body}")
    return "\n\n".join(blocks)


def build_user_prompt(
    question: str,
    contexts: list[RetrievedContext],
    memories: list[MemoryContext] | None = None,
) -> str:
    memories = memories or []
    sections: list[str] = [f"QUESTION:\n{question}"]

    if memories:
        sections.append(
            "TEAM MEMORY (trusted notes — cite as [memory:<id>], not as file ranges):\n"
            + _memory_block(memories)
        )

    if contexts:
        blocks = []
        for ctx in contexts:
            sym = f" ({ctx.symbol})" if ctx.symbol else ""
            blocks.append(f"[{ctx.label}]{sym}\n{ctx.content}")
        sections.append("CODE CONTEXT:\n" + "\n\n---\n\n".join(blocks))
    else:
        sections.append("CODE CONTEXT:\n(no relevant code was retrieved)")
        if not memories:
            sections.append(
                "If there is no context, say the repository does not appear to contain this."
            )

    return "\n\n".join(sections)
