import { NavLink, Outlet, useOutletContext, useParams, Link } from "react-router-dom";
import { ChevronLeft, MessagesSquare, Network, NotebookPen, Plug } from "lucide-react";
import { useRepo } from "@/lib/hooks";
import { Loading, Notice, cn } from "@/components/ui";
import { RepoStatusBadge } from "@/components/common";
import type { Repo } from "@/lib/types";

interface RepoCtx {
  repo: Repo;
}

export function useRepoContext() {
  return useOutletContext<RepoCtx>();
}

const tabs = [
  { to: "ask", label: "Ask", icon: MessagesSquare },
  { to: "code", label: "Code graph", icon: Network },
  { to: "memories", label: "Memories", icon: NotebookPen },
  { to: "mcp", label: "MCP", icon: Plug },
];

export default function RepoLayout() {
  const { repoId } = useParams<{ repoId: string }>();
  const { data: repo, isLoading, isError } = useRepo(repoId);

  if (isLoading) return <Loading label="Loading repository…" rows={2} />;
  if (isError || !repo)
    return (
      <div className="space-y-4">
        <Notice tone="error">This repository was not found, or you no longer have access to it.</Notice>
        <Link to="/app" className="text-sm font-semibold text-pine underline">
          Back to repositories
        </Link>
      </div>
    );

  const indexing = ["queued", "cloning", "parsing", "embedding"].includes(repo.status);

  return (
    <div className="space-y-6">
      <Link
        to="/app"
        className="inline-flex items-center gap-1 text-sm font-medium text-ink-soft hover:text-ink"
      >
        <ChevronLeft className="h-4 w-4" aria-hidden />
        Repositories
      </Link>

      <div>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="condensed break-all text-4xl font-extrabold leading-none text-ink">
            {repo.name}
          </h1>
          <RepoStatusBadge repo={repo} />
        </div>
        <p className="nums mt-2 text-sm text-ink-muted">
          <span className="font-mono">{repo.default_branch}</span> ·{" "}
          {repo.file_count.toLocaleString()} files · {repo.symbol_count.toLocaleString()} symbols ·{" "}
          {repo.chunk_count.toLocaleString()} chunks
        </p>
      </div>

      {indexing && (
        <div role="status" className="rounded border border-pine/30 bg-pine-tint px-4 py-3 text-sm text-pine-deep">
          <div className="flex items-center justify-between gap-3">
            <span>
              Indexing: <strong className="font-semibold">{repo.status}</strong>. This page updates on
              its own.
            </span>
            <span className="nums font-semibold">{repo.progress}%</span>
          </div>
          <div className="mt-2 h-1 overflow-hidden rounded-full bg-paper-raised">
            <div
              className="h-full bg-pine transition-[width] duration-500 ease-out"
              style={{ width: `${Math.max(4, repo.progress)}%` }}
            />
          </div>
        </div>
      )}
      {repo.status === "failed" && repo.error && (
        <Notice tone="error">Indexing failed: {repo.error}</Notice>
      )}

      <nav aria-label="Repository sections" className="-mx-1 flex gap-1 overflow-x-auto border-b border-line-strong px-1">
        {tabs.map((t) => (
          <NavLink
            key={t.to}
            to={t.to}
            className={({ isActive }) =>
              cn(
                "-mb-px flex shrink-0 items-center gap-2 border-b-2 px-2.5 py-2.5 text-sm font-semibold transition-colors duration-150 sm:px-3.5",
                isActive
                  ? "border-pine text-ink"
                  : "border-transparent text-ink-muted hover:border-line-strong hover:text-ink",
              )
            }
          >
            <t.icon className="hidden h-4 w-4 sm:block" aria-hidden />
            {t.label}
          </NavLink>
        ))}
      </nav>

      <Outlet context={{ repo } satisfies RepoCtx} />
    </div>
  );
}
