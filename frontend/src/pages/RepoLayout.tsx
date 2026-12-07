import { NavLink, Outlet, useOutletContext, useParams, Link } from "react-router-dom";
import { ArrowLeft, MessagesSquare, Network, NotebookPen, Plug } from "lucide-react";
import { useRepo } from "@/lib/hooks";
import { Loading, cn } from "@/components/ui";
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

  if (isLoading) return <Loading label="Loading repository…" />;
  if (isError || !repo)
    return (
      <div className="space-y-4">
        <p className="text-sm text-red-300">Repository not found.</p>
        <Link to="/app" className="text-sm text-brand-400 hover:text-brand-300">
          ← Back to repositories
        </Link>
      </div>
    );

  const indexing = ["queued", "cloning", "parsing", "embedding"].includes(repo.status);

  return (
    <div className="space-y-6">
      <Link
        to="/app"
        className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-slate-200"
      >
        <ArrowLeft className="h-4 w-4" />
        Repositories
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-white">{repo.name}</h1>
            <RepoStatusBadge repo={repo} />
          </div>
          <p className="mt-1 text-sm text-slate-500">
            {repo.file_count} files · {repo.symbol_count} symbols · {repo.chunk_count} chunks
          </p>
        </div>
      </div>

      {indexing && (
        <div className="rounded-lg border border-brand-500/30 bg-brand-500/10 px-4 py-3 text-sm text-brand-200">
          Indexing in progress ({repo.status} {repo.progress}%). This page updates automatically.
        </div>
      )}
      {repo.status === "failed" && repo.error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
          Indexing failed: {repo.error}
        </div>
      )}

      <nav className="flex gap-1 border-b border-ink-800">
        {tabs.map((t) => (
          <NavLink
            key={t.to}
            to={t.to}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "border-brand-500 text-white"
                  : "border-transparent text-slate-400 hover:text-slate-200",
              )
            }
          >
            <t.icon className="h-4 w-4" />
            {t.label}
          </NavLink>
        ))}
      </nav>

      <Outlet context={{ repo } satisfies RepoCtx} />
    </div>
  );
}
