import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AlertCircle, FolderGit2, Plus, RefreshCw, Trash2 } from "lucide-react";
import { useCreateRepo, useDeleteRepo, useReindexRepo, useRepos } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Button, EmptyState, Input, Label, Loading, Notice } from "@/components/ui";
import { RepoStatusBadge } from "@/components/common";
import { relativeTime } from "@/lib/format";
import type { Repo } from "@/lib/types";

function ConnectForm() {
  const toast = useToast();
  const createRepo = useCreateRepo();
  const [params, setParams] = useSearchParams();
  // Prefilled when the visitor pasted a URL on the landing page.
  const [url, setUrl] = useState(() => params.get("repo") ?? "");
  const [branch, setBranch] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    try {
      await createRepo.mutateAsync({ remote_url: url.trim(), branch: branch.trim() || null });
      toast.success("Repository queued for indexing");
      setUrl("");
      setBranch("");
      if (params.has("repo")) setParams({}, { replace: true });
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not connect repository"));
    }
  }

  return (
    <section aria-labelledby="connect-title" className="rounded border border-line bg-paper-raised p-5">
      <h2 id="connect-title" className="semi-condensed text-base font-bold text-ink">
        Index a repository
      </h2>
      <form onSubmit={onSubmit} className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-end">
        <div className="flex-1">
          <Label htmlFor="repo-url">Public Git repository URL</Label>
          <Input
            id="repo-url"
            type="url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://github.com/benjaminp/six"
            className="font-mono text-sm"
          />
        </div>
        <div className="w-full sm:w-44">
          <Label htmlFor="repo-branch">Branch (optional)</Label>
          <Input
            id="repo-branch"
            value={branch}
            onChange={(e) => setBranch(e.target.value)}
            placeholder="default branch"
            className="font-mono text-sm"
          />
        </div>
        <Button type="submit" loading={createRepo.isPending}>
          <Plus className="h-4 w-4" />
          Index repo
        </Button>
      </form>
      <p className="mt-3 text-sm text-ink-muted">
        GitHub, GitLab and Bitbucket. Python and JS/TS/TSX are parsed; code is read, never executed.
      </p>
    </section>
  );
}

function RepoRow({ repo }: { repo: Repo }) {
  const toast = useToast();
  const reindex = useReindexRepo();
  const del = useDeleteRepo();

  return (
    <li className="border-b border-line px-4 py-4 last:border-b-0 sm:px-5">
      <div className="grid items-center gap-x-6 gap-y-3 md:grid-cols-[minmax(0,1fr)_auto_auto]">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to={`/app/repos/${repo.id}`}
              className="truncate font-semibold text-ink underline decoration-transparent hover:decoration-ink"
            >
              {repo.name}
            </Link>
            <RepoStatusBadge repo={repo} />
          </div>
          <p className="mt-0.5 truncate font-mono text-xs text-ink-muted">{repo.remote_url}</p>
        </div>

        <dl className="nums flex gap-5 text-sm">
          {[
            ["files", repo.file_count],
            ["symbols", repo.symbol_count],
            ["chunks", repo.chunk_count],
          ].map(([label, n]) => (
            <div key={label} className="min-w-[3.5rem]">
              <dt className="text-xs text-ink-muted">{label}</dt>
              <dd className="font-semibold text-ink">{Number(n).toLocaleString()}</dd>
            </div>
          ))}
          <div className="hidden min-w-[5rem] lg:block">
            <dt className="text-xs text-ink-muted">updated</dt>
            <dd className="text-ink-soft">{relativeTime(repo.updated_at)}</dd>
          </div>
        </dl>

        <div className="flex items-center gap-2">
          <Link
            to={`/app/repos/${repo.id}`}
            className="inline-flex h-8 items-center rounded border border-line-strong bg-paper-raised px-3 text-sm font-semibold text-ink hover:border-ink-muted hover:bg-paper-field"
          >
            Open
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
            {!reindex.isPending && <RefreshCw className="h-4 w-4" />}
            Re-index
          </Button>
          <Button
            variant="danger"
            size="sm"
            aria-label={`Delete ${repo.name}`}
            title="Delete repository"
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
            {!del.isPending && <Trash2 className="h-4 w-4" />}
          </Button>
        </div>
      </div>

      {repo.status === "failed" && repo.error && (
        <p className="mt-2 flex items-start gap-1.5 text-sm text-margin-ink">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          {repo.error}
        </p>
      )}
    </li>
  );
}

export default function Repos() {
  const { data: repos, isLoading, isError } = useRepos();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="condensed text-4xl font-extrabold leading-none text-ink">Repositories</h1>
        <p className="mt-3 max-w-[65ch] text-ink-soft">
          Index a repository, then ask questions with checked citations or connect an agent over MCP.
        </p>
      </div>

      <ConnectForm />

      <section aria-labelledby="repos-title">
        <h2 id="repos-title" className="sr-only">
          Indexed repositories
        </h2>
        {isLoading && <Loading label="Loading repositories…" />}
        {isError && <Notice tone="error">Could not load repositories. Check that the API is running.</Notice>}

        {repos && repos.length === 0 && (
          <EmptyState
            icon={FolderGit2}
            title="No repositories yet"
            body="Paste a public repository URL above. This list updates on its own while indexing runs."
          />
        )}

        {repos && repos.length > 0 && (
          <ul className="rounded border border-line bg-paper-raised">
            {repos.map((r) => (
              <RepoRow key={r.id} repo={r} />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
