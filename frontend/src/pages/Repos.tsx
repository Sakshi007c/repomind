import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { FolderGit2, Plus, RefreshCw, Trash2, FileCode2, Boxes, Layers } from "lucide-react";
import {
  useCreateRepo,
  useDeleteRepo,
  useReindexRepo,
  useRepos,
} from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Button, Card, EmptyState, Input, Label, Loading } from "@/components/ui";
import { RepoStatusBadge } from "@/components/common";
import { relativeTime } from "@/lib/format";
import type { Repo } from "@/lib/types";

function ConnectForm() {
  const toast = useToast();
  const createRepo = useCreateRepo();
  const [url, setUrl] = useState("");
  const [branch, setBranch] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    try {
      await createRepo.mutateAsync({ remote_url: url.trim(), branch: branch.trim() || null });
      toast.success("Repository queued for indexing");
      setUrl("");
      setBranch("");
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not connect repository"));
    }
  }

  return (
    <Card className="p-5">
      <form onSubmit={onSubmit} className="flex flex-col gap-4 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Label htmlFor="repo-url">Public Git repository URL</Label>
          <Input
            id="repo-url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://github.com/benjaminp/six"
          />
        </div>
        <div className="w-full sm:w-40">
          <Label htmlFor="repo-branch">Branch (optional)</Label>
          <Input
            id="repo-branch"
            value={branch}
            onChange={(e) => setBranch(e.target.value)}
            placeholder="default"
          />
        </div>
        <Button type="submit" loading={createRepo.isPending}>
          <Plus className="h-4 w-4" />
          Index repo
        </Button>
      </form>
      <p className="mt-3 text-xs text-slate-500">
        Public GitHub/GitLab/Bitbucket repos. Python & JS/TS/TSX are parsed. Code is read, never executed.
      </p>
    </Card>
  );
}

function RepoCard({ repo }: { repo: Repo }) {
  const toast = useToast();
  const reindex = useReindexRepo();
  const del = useDeleteRepo();

  return (
    <Card className="flex flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <Link to={`/app/repos/${repo.id}`} className="group min-w-0">
          <div className="flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 shrink-0 text-brand-400" />
            <span className="truncate font-semibold text-slate-100 group-hover:text-white">
              {repo.name}
            </span>
          </div>
          <p className="mt-1 truncate text-xs text-slate-500">{repo.remote_url}</p>
        </Link>
        <RepoStatusBadge repo={repo} />
      </div>

      {repo.status === "failed" && repo.error && (
        <p className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
          {repo.error}
        </p>
      )}

      <div className="flex flex-wrap gap-4 text-xs text-slate-400">
        <span className="flex items-center gap-1">
          <FileCode2 className="h-3.5 w-3.5" /> {repo.file_count} files
        </span>
        <span className="flex items-center gap-1">
          <Boxes className="h-3.5 w-3.5" /> {repo.symbol_count} symbols
        </span>
        <span className="flex items-center gap-1">
          <Layers className="h-3.5 w-3.5" /> {repo.chunk_count} chunks
        </span>
        <span className="ml-auto">updated {relativeTime(repo.updated_at)}</span>
      </div>

      <div className="flex items-center gap-2 border-t border-ink-800 pt-3">
        <Link to={`/app/repos/${repo.id}`}>
          <Button variant="secondary" size="sm">
            Open
          </Button>
        </Link>
        <Button
          variant="ghost"
          size="sm"
          loading={reindex.isPending}
          onClick={async () => {
            try {
              await reindex.mutateAsync(repo.id);
              toast.success("Re-index queued");
            } catch (err) {
              toast.error(apiErrorMessage(err));
            }
          }}
        >
          <RefreshCw className="h-4 w-4" />
          Re-index
        </Button>
        <Button
          variant="danger"
          size="sm"
          className="ml-auto"
          loading={del.isPending}
          onClick={async () => {
            if (!confirm(`Delete "${repo.name}" and all its data?`)) return;
            try {
              await del.mutateAsync(repo.id);
              toast.success("Repository deleted");
            } catch (err) {
              toast.error(apiErrorMessage(err));
            }
          }}
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      </div>
    </Card>
  );
}

export default function Repos() {
  const { data: repos, isLoading, isError } = useRepos();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Repositories</h1>
        <p className="mt-1 text-sm text-slate-400">
          Index a repo into a verified code graph, then ask grounded questions or connect an agent over MCP.
        </p>
      </div>

      <ConnectForm />

      {isLoading && <Loading label="Loading repositories…" />}
      {isError && (
        <p className="text-sm text-red-300">Failed to load repositories. Is the API running?</p>
      )}

      {repos && repos.length === 0 && (
        <EmptyState
          icon={FolderGit2}
          title="No repositories yet"
          body="Paste a public repo URL above to index your first codebase. It takes under a minute for a small repo."
        />
      )}

      {repos && repos.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {repos.map((r) => (
            <RepoCard key={r.id} repo={r} />
          ))}
        </div>
      )}
    </div>
  );
}
