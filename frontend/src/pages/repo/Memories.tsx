import { useState, type FormEvent } from "react";
import { NotebookPen, Search, Trash2, Bot, User, X } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useCreateMemory, useDeleteMemory, useMemories, useSearchMemories } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Badge, Button, EmptyState, Input, Label, Loading, Textarea } from "@/components/ui";
import { MonoTag } from "@/components/common";
import { relativeTime } from "@/lib/format";
import type { Memory, MemoryHit } from "@/lib/types";

/** One signed entry: who wrote it sits in the margin, the note to the right. */
function MemoryEntry({
  mem,
  onDelete,
  deleting,
}: {
  mem: Memory | MemoryHit;
  onDelete: () => void;
  deleting: boolean;
}) {
  const isAgent = mem.author_type === "agent";
  const Who = isAgent ? Bot : User;
  return (
    <li className="grid gap-x-5 gap-y-2 border-b border-line py-4 last:border-b-0 sm:grid-cols-[7.5rem_1fr]">
      <div className="flex items-center gap-2 text-xs text-ink-muted sm:flex-col sm:items-end sm:gap-1 sm:border-r sm:border-margin/70 sm:pr-5 sm:pt-0.5 sm:text-right">
        <span className="inline-flex items-center gap-1 font-semibold text-ink-soft">
          <Who className="h-3.5 w-3.5" aria-hidden />
          {isAgent ? "agent" : "person"}
        </span>
        <span>via {mem.source}</span>
        <span className="nums">{relativeTime(mem.created_at)}</span>
      </div>
      <div className="flex min-w-0 items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-semibold text-ink">{mem.title}</h3>
            {"score" in mem && (
              <Badge tone="slate" className="nums">
                {Math.round(mem.score * 100)}% match
              </Badge>
            )}
          </div>
          <p className="mt-1.5 max-w-[70ch] whitespace-pre-wrap text-sm leading-relaxed text-ink-soft">{mem.body}</p>
          {(mem.tags.length > 0 || mem.anchor_path) && (
            <div className="mt-2.5 flex flex-wrap items-center gap-2">
              {mem.tags.map((t) => (
                <MonoTag key={t}>#{t}</MonoTag>
              ))}
              {mem.anchor_path && (
                <span className="break-all font-mono text-xs text-ink-muted">anchored to {mem.anchor_path}</span>
              )}
            </div>
          )}
        </div>
        <Button
          variant="danger"
          size="sm"
          aria-label={`Delete memory "${mem.title}"`}
          title="Delete memory"
          loading={deleting}
          onClick={onDelete}
        >
          {!deleting && <Trash2 className="h-4 w-4" />}
        </Button>
      </div>
    </li>
  );
}

export default function Memories() {
  const { repo } = useRepoContext();
  const toast = useToast();
  const list = useMemories(repo.id);
  const create = useCreateMemory(repo.id);
  const del = useDeleteMemory(repo.id);
  const search = useSearchMemories(repo.id);

  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [tags, setTags] = useState("");
  const [anchor, setAnchor] = useState("");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<MemoryHit[] | null>(null);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      await create.mutateAsync({
        title: title.trim(),
        body: body.trim(),
        tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
        anchor_path: anchor.trim() || null,
      });
      toast.success("Memory saved");
      setTitle("");
      setBody("");
      setTags("");
      setAnchor("");
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not save memory"));
    }
  }

  async function onSearch(e: FormEvent) {
    e.preventDefault();
    if (!query.trim()) {
      setResults(null);
      return;
    }
    try {
      setResults(await search.mutateAsync(query.trim()));
    } catch (err) {
      toast.error(apiErrorMessage(err));
    }
  }

  const shown = results ?? list.data ?? [];

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="min-w-0 space-y-4">
        <form onSubmit={onSearch} className="flex flex-wrap gap-2" role="search">
          <div className="relative min-w-[12rem] flex-1">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-ink-muted" aria-hidden />
            <label htmlFor="mem-q" className="sr-only">
              Search memories
            </label>
            <Input
              id="mem-q"
              className="pl-9"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search memories by meaning"
            />
          </div>
          <Button type="submit" variant="secondary" loading={search.isPending}>
            Search
          </Button>
          {results && (
            <Button
              variant="ghost"
              onClick={() => {
                setResults(null);
                setQuery("");
              }}
            >
              <X className="h-4 w-4" />
              Clear
            </Button>
          )}
        </form>

        {results && (
          <p className="text-sm text-ink-muted">
            {results.length} result{results.length === 1 ? "" : "s"} for “{query}”, closest first
          </p>
        )}

        {list.isLoading && <Loading label="Loading memories…" />}
        {!list.isLoading && shown.length === 0 && (
          <EmptyState
            icon={NotebookPen}
            title={results ? "No memories match that search" : "No memories yet"}
            body="Memories are durable notes: decisions, gotchas, conventions. Add one here or let an agent save one over MCP. Answers recall them as a separate, high-trust layer."
          />
        )}

        <h2 className="sr-only">{results ? "Search results" : "Saved memories"}</h2>
        {shown.length > 0 && (
          <ul className="rounded border border-line bg-paper-raised px-4 sm:px-5">
            {shown.map((m) => (
              <MemoryEntry
                key={m.id}
                mem={m}
                deleting={del.isPending && del.variables === m.id}
                onDelete={async () => {
                  if (!confirm("Delete this memory?")) return;
                  try {
                    await del.mutateAsync(m.id);
                    setResults((r) => (r ? r.filter((x) => x.id !== m.id) : r));
                    toast.success("Memory deleted");
                  } catch (err) {
                    toast.error(apiErrorMessage(err));
                  }
                }}
              />
            ))}
          </ul>
        )}
      </div>

      <aside aria-labelledby="new-memory-title">
        <div className="rounded border border-line bg-paper-raised p-5 lg:sticky lg:top-6">
          <h2 id="new-memory-title" className="semi-condensed text-base font-bold text-ink">
            New memory
          </h2>
          <form onSubmit={onCreate} className="mt-4 space-y-3.5">
            <div>
              <Label htmlFor="m-title">Title</Label>
              <Input
                id="m-title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Why we use X over Y"
              />
            </div>
            <div>
              <Label htmlFor="m-body">Note</Label>
              <Textarea
                id="m-body"
                required
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="What should the next person, or agent, know?"
              />
            </div>
            <div>
              <Label htmlFor="m-tags">Tags, comma-separated</Label>
              <Input id="m-tags" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="design, gotcha" />
            </div>
            <div>
              <Label htmlFor="m-anchor">Anchor path (optional)</Label>
              <Input
                id="m-anchor"
                value={anchor}
                onChange={(e) => setAnchor(e.target.value)}
                placeholder="src/app/module.py"
                className="font-mono text-sm"
              />
            </div>
            <Button type="submit" className="w-full" loading={create.isPending}>
              Save memory
            </Button>
          </form>
        </div>
      </aside>
    </div>
  );
}
