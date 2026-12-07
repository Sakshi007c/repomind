import { Fragment, type ReactNode } from "react";
import { ShieldCheck, ShieldAlert, ShieldX, NotebookPen, Clock, Cpu } from "lucide-react";
import { Badge, Card } from "@/components/ui";
import { citationLabel, citationTone } from "@/lib/format";
import type { Answer, Citation } from "@/lib/types";

// Matches either a memory ref [memory:<uuid>] or a code citation [path:Lx-Ly].
const TOKEN_RE = /\[(?:memory:([0-9a-fA-F-]+)|([^\[\]\n]+?):L(\d+)-L(\d+))\]/g;

function overlaps(aS: number, aE: number, bS: number, bE: number) {
  return aS <= bE && bS <= aE;
}

function citationFor(citations: Citation[], path: string, s: number, e: number) {
  return citations.find((c) => c.path === path && overlaps(s, e, c.start_line, c.end_line));
}

function CitationChip({ c, raw }: { c: Citation | undefined; raw: string }) {
  const tone = c ? citationTone(c.status) : "slate";
  return (
    <Badge tone={tone} className="mx-0.5 font-mono">
      {raw}
    </Badge>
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
        <Badge key={`${keyBase}-m${i}`} tone="accent" className="mx-0.5">
          <NotebookPen className="h-3 w-3" />
          {mem ? mem.title : "memory"}
        </Badge>,
      );
    } else {
      const s = Number(sStr);
      const e = Number(eStr);
      const c = citationFor(answer.citations, path, s, e);
      nodes.push(<CitationChip key={`${keyBase}-c${i}`} c={c} raw={raw} />);
    }
    last = m.index + raw.length;
    i += 1;
  }
  if (last < text.length) nodes.push(<Fragment key={`${keyBase}-end`}>{text.slice(last)}</Fragment>);
  return nodes;
}

/** Split the answer into prose + fenced code segments and render each. */
function AnswerBody({ answer }: { answer: Answer }) {
  const parts: ReactNode[] = [];
  const fence = /```[\w-]*\n?([\s\S]*?)```/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = fence.exec(answer.answer)) !== null) {
    if (m.index > last) {
      parts.push(
        <p key={`p${i}`} className="whitespace-pre-wrap leading-relaxed">
          {renderProse(answer.answer.slice(last, m.index), answer, `p${i}`)}
        </p>,
      );
    }
    parts.push(
      <pre
        key={`code${i}`}
        className="overflow-x-auto rounded-lg border border-ink-700 bg-ink-950 p-3 font-mono text-xs text-slate-200"
      >
        {m[1].replace(/\n$/, "")}
      </pre>,
    );
    last = m.index + m[0].length;
    i += 1;
  }
  if (last < answer.answer.length) {
    parts.push(
      <p key="pend" className="whitespace-pre-wrap leading-relaxed">
        {renderProse(answer.answer.slice(last), answer, "pend")}
      </p>,
    );
  }
  return <div className="space-y-3 text-sm text-slate-200">{parts}</div>;
}

function VerifiedMeter({ ratio, count }: { ratio: number; count: number }) {
  const pct = Math.round(ratio * 100);
  const tone = ratio >= 0.999 ? "green" : ratio > 0 ? "amber" : "red";
  const barColor =
    tone === "green" ? "bg-emerald-400" : tone === "amber" ? "bg-amber-400" : "bg-red-400";
  return (
    <div className="flex items-center gap-3">
      <div className="h-2 w-40 overflow-hidden rounded-full bg-ink-700">
        <div className={`h-full ${barColor}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-400">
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

export default function AnswerView({ answer }: { answer: Answer }) {
  return (
    <div className="space-y-5">
      <Card className="p-5">
        <AnswerBody answer={answer} />
        <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-ink-800 pt-4">
          <VerifiedMeter ratio={answer.verified_ratio} count={answer.citations.length} />
          <span className="flex items-center gap-1 text-xs text-slate-500">
            <Cpu className="h-3.5 w-3.5" /> {answer.llm_provider}
          </span>
          <span className="flex items-center gap-1 text-xs text-slate-500">
            <Clock className="h-3.5 w-3.5" /> {answer.latency_ms} ms
          </span>
          {!answer.grounded && (
            <Badge tone="amber">no grounded citations</Badge>
          )}
        </div>
      </Card>

      {answer.citations.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-300">Citations</h3>
          <div className="space-y-2">
            {answer.citations.map((c, idx) => {
              const Icon = statusIcon[c.status];
              return (
                <Card key={`${c.path}-${c.start_line}-${idx}`} className="p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-2 font-mono text-xs text-slate-300">
                      <Icon className="h-4 w-4" />
                      {c.path}:L{c.start_line}-L{c.end_line}
                    </span>
                    <Badge tone={citationTone(c.status)}>{citationLabel[c.status]}</Badge>
                  </div>
                  {c.symbol && <p className="mt-1 font-mono text-xs text-slate-500">{c.symbol}</p>}
                  {c.snippet && (
                    <pre className="mt-2 max-h-40 overflow-auto rounded border border-ink-700 bg-ink-950 p-2 font-mono text-xs text-slate-400">
                      {c.snippet}
                    </pre>
                  )}
                </Card>
              );
            })}
          </div>
        </div>
      )}

      {answer.memories.length > 0 && (
        <div>
          <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-300">
            <NotebookPen className="h-4 w-4 text-accent-400" />
            Team memory used
            <span className="font-normal text-slate-500">(high-trust, not file citations)</span>
          </h3>
          <div className="space-y-2">
            {answer.memories.map((mem) => (
              <Card key={mem.id} className="p-3">
                <p className="text-sm text-slate-200">{mem.title}</p>
                {mem.anchor && (
                  <p className="mt-1 font-mono text-xs text-slate-500">anchored to {mem.anchor}</p>
                )}
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
