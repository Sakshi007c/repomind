import { useState, type FormEvent } from "react";
import { NotebookPen, Plus, Search, Trash2, Bot, User, X } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import {
  useCreateMemory,
  useDeleteMemory,
  useMemories,
  useSearchMemories,
} from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Badge, Button, Card, EmptyState, Input, Label, Loading, Textarea } from "@/components/ui";
import { MonoTag } from "@/components/common";
import { relativeTime } from "@/lib/format";
import type { Memory, MemoryHit } from "@/lib/types";

function MemoryCard({
  mem,
  onDelete,
  deleting,
}: {
  mem: Memory | MemoryHit;
  onDelete: () => void;
  deleting: boolean;
}) {
  const isAgent = mem.author_type === "agent";
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-semibold text-slate-100">{mem.title}</h3>
            <Badge tone={isAgent ? "accent" : "brand"}>
              {isAgent ? <Bot className="h-3 w-3" /> : <User className="h-3 w-3" />}
              {mem.author_type} · {mem.source}
            </Badge>
            {"score" in mem && <Badge tone="slate">{Math.round(mem.score * 100)}% match</Badge>}
          </div>
          <p className="mt-2 whitespace-pre-wrap text-sm text-slate-400">{mem.body}</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            {mem.tags.map((t) => (
              <MonoTag key={t}>#{t}</MonoTag>
            ))}
            {mem.anchor_path && (
              <span className="text-xs text-slate-500">anchored to {mem.anchor_path}</span>
            )}
            <span className="ml-auto text-xs text-slate-500">{relativeTime(mem.created_at)}</span>
          </div>
        </div>
        <Button variant="danger" size="sm" loading={deleting} onClick={onDelete}>
          <Trash2 className="h-4 w-4" />
        </Button>
      </div>
    </Card>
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
    <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
      <div className="space-y-4">
        <form onSubmit={onSearch} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <Input
              className="pl-9"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Semantic search of memories…"
            />
          </div>
          <Button type="submit" variant="secondary" loading={search.isPending}>
            Search
          </Button>
          {results && (
            <Button
              type="button"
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
          <p className="text-xs text-slate-500">
            {results.length} result{results.length === 1 ? "" : "s"} for “{query}”, ranked by similarity
          </p>
        )}

        {list.isLoading && <Loading label="Loading memories…" />}
        {!list.isLoading && shown.length === 0 && (
          <EmptyState
            icon={NotebookPen}
            title={results ? "No matching memories" : "No memories yet"}
            body="Memories are durable notes — decisions, gotchas, conventions. Agents write them over MCP; you add them here. They're recalled into grounded answers as a separate high-trust layer."
          />
        )}

        <div className="space-y-3">
          {shown.map((m) => (
            <MemoryCard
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
        </div>
      </div>

      <aside>
        <Card className="p-4">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Plus className="h-4 w-4" /> New memory
          </h3>
          <form onSubmit={onCreate} className="space-y-3">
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
              <Label htmlFor="m-body">Body</Label>
              <Textarea
                id="m-body"
                required
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="The durable note…"
              />
            </div>
            <div>
              <Label htmlFor="m-tags">Tags (comma-separated)</Label>
              <Input
                id="m-tags"
                value={tags}
                onChange={(e) => setTags(e.target.value)}
                placeholder="design, gotcha"
              />
            </div>
            <div>
              <Label htmlFor="m-anchor">Anchor path (optional)</Label>
              <Input
                id="m-anchor"
                value={anchor}
                onChange={(e) => setAnchor(e.target.value)}
                placeholder="src/app/module.py"
              />
            </div>
            <Button type="submit" className="w-full" loading={create.isPending}>
              Save memory
            </Button>
          </form>
        </Card>
      </aside>
    </div>
  );
}
