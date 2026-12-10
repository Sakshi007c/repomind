import { useState } from "react";
import { ArrowDownLeft, ArrowUpRight, Network, Search } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useRelated, useSymbol, useSymbols } from "@/lib/hooks";
import { Badge, EmptyState, Input, Loading, Select, cn } from "@/components/ui";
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
    <li>
      <button
        type="button"
        onClick={onClick}
        aria-current={active || undefined}
        className={cn(
          "flex w-full items-center justify-between gap-3 border-l-0 px-3 py-2 text-left transition-colors duration-150",
          active ? "bg-pine-tint" : "hover:bg-paper-sunk",
        )}
      >
        <span className="min-w-0">
          <span className={cn("block truncate font-mono text-sm", active ? "font-semibold text-ink" : "text-ink")}>
            {sym.name}
          </span>
          <span className="block truncate font-mono text-xs text-ink-muted">
            {sym.path}:L{sym.start_line}
          </span>
        </span>
        <Badge tone={kindTone(sym.kind)}>{sym.kind}</Badge>
      </button>
    </li>
  );
}

function RelatedList({ edges, onPick }: { edges: RelatedEdge[]; onPick: (id: string) => void }) {
  if (edges.length === 0)
    return <p className="text-sm text-ink-muted">No imports or references recorded for this symbol.</p>;
  return (
    <ul className="divide-y divide-line border-y border-line">
      {edges.map((e) => (
        <li key={`${e.direction}-${e.symbol.id}`}>
          <button
            type="button"
            onClick={() => onPick(e.symbol.id)}
            className="flex w-full items-center gap-2.5 px-3 py-2 text-left hover:bg-paper-sunk"
          >
            {e.direction === "outgoing" ? (
              <ArrowUpRight className="h-4 w-4 shrink-0 text-pine" aria-label="uses" />
            ) : (
              <ArrowDownLeft className="h-4 w-4 shrink-0 text-ink-muted" aria-label="used by" />
            )}
            <span className="min-w-0 flex-1 truncate font-mono text-sm text-ink">{e.symbol.name}</span>
            <Badge tone="slate">{e.edge_type}</Badge>
          </button>
        </li>
      ))}
    </ul>
  );
}

export default function Code() {
  const { repo } = useRepoContext();
  const [q, setQ] = useState("");
  const [kind, setKind] = useState("");
  const [selectedId, setSelectedId] = useState<string>();
  const { data: symbols, isLoading } = useSymbols(repo.id, q, kind);

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]">
      <div className="space-y-3">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-ink-muted" aria-hidden />
            <label htmlFor="sym-q" className="sr-only">
              Search symbols
            </label>
            <Input
              id="sym-q"
              className="pl-9"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search symbols by name"
            />
          </div>
          <label htmlFor="sym-kind" className="sr-only">
            Symbol kind
          </label>
          <Select id="sym-kind" value={kind} onChange={(e) => setKind(e.target.value)}>
            {KINDS.map((k) => (
              <option key={k} value={k}>
                {k || "All kinds"}
              </option>
            ))}
          </Select>
        </div>

        {isLoading && <Loading label="Loading symbols…" rows={5} />}
        {symbols && symbols.length === 0 && (
          <p className="text-sm text-ink-muted">No symbols match. Try part of the name, or clear the kind filter.</p>
        )}
        {symbols && symbols.length > 0 && (
          <ul className="max-h-[70vh] divide-y divide-line overflow-auto rounded border border-line bg-paper-raised">
            {symbols.map((s) => (
              <SymbolRow key={s.id} sym={s} active={s.id === selectedId} onClick={() => setSelectedId(s.id)} />
            ))}
          </ul>
        )}
      </div>

      <div className="min-w-0">
        {selectedId ? (
          <div className="rounded border border-line bg-paper-raised p-5">
            <SymbolDetailPanelControlled repoId={repo.id} symbolId={selectedId} onPick={setSelectedId} />
          </div>
        ) : (
          <EmptyState
            icon={Network}
            title="Pick a symbol to walk the graph"
            body="You'll see its signature, docstring and source, plus what it uses and what uses it. Click a neighbour to move along the graph."
          />
        )}
      </div>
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

  if (isLoading) return <Loading label="Loading symbol…" rows={3} />;
  if (!sym) return <p className="text-sm text-margin-ink">This symbol is no longer in the index.</p>;

  return (
    <div className="space-y-5">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="break-all font-mono text-lg font-semibold text-ink">{sym.name}</h2>
          <Badge tone={kindTone(sym.kind)}>{sym.kind}</Badge>
        </div>
        <p className="mt-1 break-all font-mono text-xs text-ink-muted">{sym.qualified_name}</p>
        <p className="mt-0.5 break-all font-mono text-xs text-ink-muted">
          {sym.path}:L{sym.start_line}-L{sym.end_line}
        </p>
      </div>
      {sym.signature && (
        <pre className="overflow-x-auto rounded border border-line bg-paper-sunk p-3 font-mono text-[13px] text-pine-deep">
          {sym.signature}
        </pre>
      )}
      {sym.docstring && <p className="max-w-[70ch] text-sm leading-relaxed text-ink-soft">{sym.docstring}</p>}
      {sym.source && (
        <pre className="max-h-96 overflow-auto rounded border border-line bg-paper-sunk p-3 font-mono text-xs leading-relaxed text-ink">
          {sym.source}
        </pre>
      )}
      <div>
        <h3 className="semi-condensed mb-2 text-base font-bold text-ink">Graph neighbours</h3>
        <RelatedList edges={related ?? []} onPick={onPick} />
      </div>
    </div>
  );
}
