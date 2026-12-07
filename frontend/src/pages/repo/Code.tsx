import { useState } from "react";
import { ArrowRight, ArrowLeft, Search } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useRelated, useSymbol, useSymbols } from "@/lib/hooks";
import { Badge, Card, EmptyState, Input, Loading, Spinner, cn } from "@/components/ui";
import type { RelatedEdge, SymbolSummary } from "@/lib/types";

const KINDS = ["", "function", "method", "class", "interface", "variable", "module"];

function kindTone(kind: string) {
  if (kind === "class" || kind === "interface") return "brand" as const;
  if (kind === "function" || kind === "method") return "accent" as const;
  return "slate" as const;
}

function SymbolRow({
  sym,
  active,
  onClick,
}: {
  sym: SymbolSummary;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex w-full items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left",
        active ? "border-brand-500 bg-brand-500/10" : "border-ink-800 bg-ink-900 hover:border-ink-600",
      )}
    >
      <span className="min-w-0">
        <span className="block truncate text-sm text-slate-200">{sym.name}</span>
        <span className="block truncate font-mono text-[11px] text-slate-500">
          {sym.path}:L{sym.start_line}
        </span>
      </span>
      <Badge tone={kindTone(sym.kind)}>{sym.kind}</Badge>
    </button>
  );
}

function RelatedList({
  edges,
  onPick,
}: {
  edges: RelatedEdge[];
  onPick: (id: string) => void;
}) {
  if (edges.length === 0)
    return <p className="text-xs text-slate-500">No graph neighbours.</p>;
  return (
    <div className="space-y-1.5">
      {edges.map((e) => (
        <button
          key={`${e.direction}-${e.symbol.id}`}
          onClick={() => onPick(e.symbol.id)}
          className="flex w-full items-center gap-2 rounded-lg border border-ink-800 bg-ink-900 px-3 py-2 text-left hover:border-ink-600"
        >
          {e.direction === "outgoing" ? (
            <ArrowRight className="h-3.5 w-3.5 shrink-0 text-accent-400" />
          ) : (
            <ArrowLeft className="h-3.5 w-3.5 shrink-0 text-brand-400" />
          )}
          <span className="min-w-0 flex-1 truncate text-sm text-slate-300">{e.symbol.name}</span>
          <Badge tone="slate">{e.edge_type}</Badge>
        </button>
      ))}
    </div>
  );
}

export default function Code() {
  const { repo } = useRepoContext();
  const [q, setQ] = useState("");
  const [kind, setKind] = useState("");
  const [selectedId, setSelectedId] = useState<string>();
  const { data: symbols, isLoading } = useSymbols(repo.id, q, kind);

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-3">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <Input
              className="pl-9"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search symbols by name…"
            />
          </div>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="rounded-lg border border-ink-600 bg-ink-950 px-3 py-2 text-sm text-slate-200 focus:border-brand-500 focus:outline-none"
          >
            {KINDS.map((k) => (
              <option key={k} value={k}>
                {k || "all kinds"}
              </option>
            ))}
          </select>
        </div>

        {isLoading && <Spinner className="h-4 w-4" />}
        {symbols && symbols.length === 0 && (
          <p className="text-sm text-slate-500">No symbols match.</p>
        )}
        <div className="max-h-[70vh] space-y-1.5 overflow-auto pr-1">
          {symbols?.map((s) => (
            <SymbolRow
              key={s.id}
              sym={s}
              active={s.id === selectedId}
              onClick={() => setSelectedId(s.id)}
            />
          ))}
        </div>
      </div>

      <Card className="p-5">
        {selectedId ? (
          <SymbolDetailPanelControlled
            repoId={repo.id}
            symbolId={selectedId}
            onPick={setSelectedId}
          />
        ) : (
          <EmptyState
            title="Select a symbol"
            body="Search and pick a symbol to see its source and walk the code graph."
          />
        )}
      </Card>
    </div>
  );
}

// A controlled variant so clicking a neighbour updates the parent selection.
function SymbolDetailPanelControlled({
  repoId,
  symbolId,
  onPick,
}: {
  repoId: string;
  symbolId: string;
  onPick: (id: string) => void;
}) {
  const { data: sym, isLoading } = useSymbol(repoId, symbolId);
  const { data: related } = useRelated(repoId, symbolId);

  if (isLoading) return <Loading label="Loading symbol…" />;
  if (!sym) return <p className="text-sm text-red-300">Symbol not found.</p>;

  return (
    <div className="space-y-4">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-semibold text-white">{sym.name}</h3>
          <Badge tone={kindTone(sym.kind)}>{sym.kind}</Badge>
        </div>
        <p className="mt-1 font-mono text-xs text-slate-500">{sym.qualified_name}</p>
        <p className="mt-0.5 font-mono text-xs text-slate-500">
          {sym.path}:L{sym.start_line}-L{sym.end_line}
        </p>
      </div>
      {sym.signature && (
        <pre className="overflow-x-auto rounded-lg border border-ink-700 bg-ink-950 p-3 font-mono text-xs text-accent-300">
          {sym.signature}
        </pre>
      )}
      {sym.docstring && <p className="text-sm text-slate-400">{sym.docstring}</p>}
      {sym.source && (
        <pre className="max-h-96 overflow-auto rounded-lg border border-ink-700 bg-ink-950 p-3 font-mono text-xs text-slate-200">
          {sym.source}
        </pre>
      )}
      <div>
        <h4 className="mb-2 text-sm font-semibold text-slate-300">Graph neighbours</h4>
        <RelatedList edges={related ?? []} onPick={onPick} />
      </div>
    </div>
  );
}
