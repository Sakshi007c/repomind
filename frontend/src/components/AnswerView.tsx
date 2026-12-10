import { Fragment, type ReactNode } from "react";
import { ShieldCheck, ShieldAlert, ShieldX, NotebookPen, Clock, Cpu } from "lucide-react";
import { Badge, cn } from "@/components/ui";
import { citationLabel } from "@/lib/format";
import type { Answer, Citation, CitationStatus } from "@/lib/types";

// Matches either a memory ref [memory:<uuid>] or a code citation [path:Lx-Ly].
const TOKEN_RE = /\[(?:memory:([0-9a-fA-F-]+)|([^\[\]\n]+?):L(\d+)-L(\d+))\]/g;

function overlaps(aS: number, aE: number, bS: number, bE: number) {
  return aS <= bE && bS <= aE;
}

function citationFor(citations: Citation[], path: string, s: number, e: number) {
  return citations.find((c) => c.path === path && overlaps(s, e, c.start_line, c.end_line));
}

const chipTone: Record<CitationStatus | "none", string> = {
  verified: "border-stamp/40 bg-stamp-tint text-stamp",
  unverified_source: "border-caution/40 bg-caution-tint text-caution",
  hallucinated: "border-margin/40 bg-margin-tint text-margin-ink line-through decoration-1",
  none: "border-line-strong bg-paper-sunk text-ink-soft",
};

function CitationChip({ c, label }: { c: Citation | undefined; label: string }) {
  return (
    <span
      title={c ? citationLabel[c.status] : "not matched to a checked citation"}
      className={cn(
        "mx-0.5 whitespace-nowrap rounded-sm border px-1 py-px font-mono text-[0.82em]",
        chipTone[c ? c.status : "none"],
      )}
    >
      {label}
    </span>
  );
}

/** Render prose, replacing inline [path:Lx-Ly] and [memory:id] tokens with chips. */
function renderProse(text: string, answer: Answer, keyBase: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let last = 0;
  let m: RegExpExecArray | null;
  TOKEN_RE.lastIndex = 0;
  let i = 0;
  while ((m = TOKEN_RE.exec(text)) !== null) {
    if (m.index > last) nodes.push(<Fragment key={`${keyBase}-t${i}`}>{text.slice(last, m.index)}</Fragment>);
    const [raw, memId, path, sStr, eStr] = m;
    if (memId) {
      const mem = answer.memories.find((x) => x.id === memId);
      nodes.push(
        <span
          key={`${keyBase}-m${i}`}
          className="mx-0.5 break-words rounded-sm border border-ink/25 bg-paper-raised px-1 py-px text-[0.85em] font-semibold text-ink [box-decoration-break:clone]"
        >
          <NotebookPen className="mr-1 inline h-3 w-3 align-[-1px]" aria-hidden />
          {mem ? mem.title : "memory"}
        </span>,
      );
    } else {
      const s = Number(sStr);
      const e = Number(eStr);
      const c = citationFor(answer.citations, path, s, e);
      nodes.push(<CitationChip key={`${keyBase}-c${i}`} c={c} label={raw.slice(1, -1)} />);
    }
    last = m.index + raw.length;
    i += 1;
  }
  if (last < text.length) nodes.push(<Fragment key={`${keyBase}-end`}>{text.slice(last)}</Fragment>);
  return nodes;
}

/** Drop blank lines at the edges of a prose segment (around code fences). */
function trimBlank(text: string) {
  return text.replace(/^\s*\n/, "").replace(/\n\s*$/, "");
}

/** Split the answer into prose + fenced code segments and render each. */
function AnswerBody({ answer }: { answer: Answer }) {
  const parts: ReactNode[] = [];
  const fence = /```[\w-]*\n?([\s\S]*?)```/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = fence.exec(answer.answer)) !== null) {
    const prose = trimBlank(answer.answer.slice(last, m.index));
    if (prose) {
      parts.push(
        <p key={`p${i}`} className="whitespace-pre-wrap">
          {renderProse(prose, answer, `p${i}`)}
        </p>,
      );
    }
    parts.push(
      <pre
        key={`code${i}`}
        className="overflow-x-auto rounded border border-line bg-paper-sunk p-3 font-mono text-[13px] leading-relaxed text-ink"
      >
        {m[1].replace(/\n$/, "")}
      </pre>,
    );
    last = m.index + m[0].length;
    i += 1;
  }
  const tail = trimBlank(answer.answer.slice(last));
  if (tail) {
    parts.push(
      <p key="pend" className="whitespace-pre-wrap">
        {renderProse(tail, answer, "pend")}
      </p>,
    );
  }
  return <div className="max-w-[72ch] space-y-3 text-[15px] leading-relaxed text-ink">{parts}</div>;
}

function VerifiedMeter({ ratio, count }: { ratio: number; count: number }) {
  const pct = Math.round(ratio * 100);
  const bar = ratio >= 0.999 ? "bg-stamp" : ratio > 0 ? "bg-caution" : "bg-margin";
  return (
    <div className="flex items-center gap-3">
      <div
        className="h-1.5 w-32 overflow-hidden rounded-full bg-paper-sunk"
        role="meter"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={pct}
        aria-label="Citations verified"
      >
        <div className={`h-full ${bar}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="nums text-sm text-ink-soft">
        {pct}% of {count} citation{count === 1 ? "" : "s"} verified against source
      </span>
    </div>
  );
}

const statusIcon = {
  verified: ShieldCheck,
  unverified_source: ShieldAlert,
  hallucinated: ShieldX,
} as const;

const witnessTone: Record<CitationStatus, string> = {
  verified: "border-stamp text-stamp",
  unverified_source: "border-caution text-caution",
  hallucinated: "border-margin text-margin-ink",
};

export default function AnswerView({ answer }: { answer: Answer }) {
  return (
    <div className="space-y-8">
      {/* The answer, set as a pad page: a ruled red margin, the entry to its right. */}
      <article className="overflow-hidden rounded border border-line bg-paper-raised">
        <div className="grid grid-cols-[2.75rem_1fr] sm:grid-cols-[4rem_1fr]">
          <div className="border-r border-margin/70 pt-4 text-center">
            <span className="condensed text-2xl font-extrabold text-pine" aria-hidden>
              A.
            </span>
          </div>
          <div className="min-w-0 px-4 py-4 sm:px-6 sm:py-5">
            <AnswerBody answer={answer} />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-line bg-paper px-4 py-3 sm:px-6">
          <VerifiedMeter ratio={answer.verified_ratio} count={answer.citations.length} />
          <span className="flex items-center gap-1.5 text-sm text-ink-muted">
            <Cpu className="h-3.5 w-3.5" aria-hidden /> {answer.llm_provider}
          </span>
          <span className="nums flex items-center gap-1.5 text-sm text-ink-muted">
            <Clock className="h-3.5 w-3.5" aria-hidden /> {answer.latency_ms} ms
          </span>
          {!answer.grounded && <Badge tone="amber">no grounded citations</Badge>}
        </div>
      </article>

      {answer.citations.length > 0 && (
        <div>
          <h2 className="semi-condensed mb-3 border-b border-line pb-2 text-base font-bold text-ink">
            Citations
          </h2>
          <ol className="space-y-2">
            {answer.citations.map((c, idx) => {
              const Icon = statusIcon[c.status];
              return (
                <li
                  key={`${c.path}-${c.start_line}-${idx}`}
                  className="grid gap-x-4 gap-y-2 sm:grid-cols-[8.5rem_1fr]"
                >
                  {/* Witness column: the check that was run on this citation. */}
                  <div className="flex sm:justify-end sm:border-r sm:border-margin/70 sm:pr-4 sm:pt-2.5">
                    <span
                      className={cn(
                        "inline-flex h-fit items-center gap-1 rounded-sm border-[1.5px] bg-paper-raised px-1.5 py-0.5 text-xs font-bold",
                        witnessTone[c.status],
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden />
                      {citationLabel[c.status]}
                    </span>
                  </div>
                  <div className="min-w-0 rounded border border-line bg-paper-raised px-3 py-2.5">
                    <p
                      className={cn(
                        "break-all font-mono text-[13px]",
                        c.status === "hallucinated" ? "text-margin-ink line-through decoration-1" : "text-ink",
                      )}
                    >
                      {c.path}:L{c.start_line}-L{c.end_line}
                    </p>
                    {c.symbol && <p className="mt-0.5 break-all font-mono text-xs text-ink-muted">{c.symbol}</p>}
                    {c.snippet && (
                      <pre className="mt-2 max-h-40 overflow-auto rounded border border-line bg-paper-sunk p-2 font-mono text-xs leading-relaxed text-ink-soft">
                        {c.snippet}
                      </pre>
                    )}
                    {c.status !== "verified" && (
                      <p className={cn("mt-1.5 text-xs", c.status === "hallucinated" ? "text-margin-ink" : "text-caution")}>
                        {c.status === "hallucinated"
                          ? "These lines do not match the indexed source. Treat this reference as wrong."
                          : "The file exists, but this range could not be checked against it."}
                      </p>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      )}

      {answer.memories.length > 0 && (
        <div>
          <h2 className="mb-3 flex flex-wrap items-baseline gap-x-2 border-b border-line pb-2 text-base">
            <span className="semi-condensed font-bold text-ink">Team memory used</span>
            <span className="text-sm text-ink-muted">(high-trust, not file citations)</span>
          </h2>
          <ul className="space-y-2">
            {answer.memories.map((mem) => (
              <li key={mem.id} className="flex items-start gap-2.5 rounded border border-line bg-paper-raised px-3 py-2.5">
                <NotebookPen className="mt-0.5 h-4 w-4 shrink-0 text-pine" aria-hidden />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-ink">{mem.title}</p>
                  {mem.anchor && (
                    <p className="mt-0.5 break-all font-mono text-xs text-ink-muted">anchored to {mem.anchor}</p>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
