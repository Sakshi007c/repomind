"""Offline, deterministic answer synthesis.

No LLM call: it composes a grounded, extractive answer from the top retrieved
contexts and cites them in the canonical [path:Lx-Ly] format. This keeps the
whole product demoable and testable without an API key; set LLM_PROVIDER=anthropic
for natural-language synthesis.
"""

from __future__ import annotations

from app.services.llm.base import LLMResult, MemoryContext, RetrievedContext


class LocalLLM:
    name = "local"

    async def synthesize(
        self,
        question: str,
        contexts: list[RetrievedContext],
        memories: list[MemoryContext] | None = None,
    ) -> LLMResult:
        memories = memories or []
        if not contexts and not memories:
            return LLMResult(
                text=(
                    "The indexed code does not appear to contain anything relevant to "
                    f'"{question}". Try rephrasing, or re-index the repository.'
                ),
                token_usage=0,
            )

        lines: list[str] = []
        if memories:
            lines.append("Relevant team memory:")
            lines.append("")
            for m in memories:
                lines.append(f"- {m.title} — [memory:{m.id}]")
            lines.append("")

        if not contexts:
            lines.append(
                "_(Offline mode: no code snippet matched; answer draws on team memory only.)_"
            )
            return LLMResult(text="\n".join(lines), token_usage=0)

        top = contexts[: min(3, len(contexts))]
        lines += [
            "Based on the indexed repository, the most relevant code is:",
            "",
        ]
        for ctx in top:
            sym = ctx.symbol or "code"
            lines.append(f"- `{sym}` — see [{ctx.label}].")

        lead = top[0]
        snippet = lead.content.strip().splitlines()
        # Drop the injected '# file:' / '# symbol:' header lines for readability.
        body = [ln for ln in snippet if not ln.lstrip().startswith(("# file:", "# symbol:"))]
        preview = "\n".join(body[:6]).strip()
        if preview:
            lines += [
                "",
                f"The primary definition [{lead.label}] begins:",
                "",
                "```",
                preview,
                "```",
            ]
        lines += [
            "",
            "_(Offline mode: extractive answer. Set LLM_PROVIDER=anthropic or openai for natural-language synthesis.)_",
        ]
        return LLMResult(text="\n".join(lines), token_usage=0)
