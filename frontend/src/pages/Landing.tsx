import { Link } from "react-router-dom";
import { GitBranch, ShieldCheck, Boxes, Plug } from "lucide-react";

const apiDocsUrl = `${import.meta.env.VITE_API_URL ?? ""}/docs`;

const features = [
  {
    icon: ShieldCheck,
    title: "Citations it verifies",
    body: "Every answer cites file:line — and RepoMind checks each citation against the source before showing it. No plausible-but-fake references.",
  },
  {
    icon: Boxes,
    title: "Code graph, not just chunks",
    body: "Tree-sitter builds a symbol graph (imports, references). Retrieval expands to dependencies, so answers understand multi-file behavior.",
  },
  {
    icon: Plug,
    title: "Tool-agnostic via MCP",
    body: "Cursor, Claude Code and Copilot read and write the same grounded memory over MCP. Context survives tool and session switches.",
  },
];

export default function Landing() {
  return (
    <div className="min-h-full">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2 font-semibold tracking-tight">
          <GitBranch className="h-5 w-5 text-brand-400" />
          <span>RepoMind</span>
        </div>
        <nav className="flex items-center gap-6 text-sm text-slate-400">
          <a href={apiDocsUrl} target="_blank" rel="noreferrer" className="hover:text-slate-200">
            API
          </a>
          <Link
            to="/app"
            className="rounded-lg bg-brand-500 px-4 py-2 font-medium text-white hover:bg-brand-600"
          >
            Open app
          </Link>
        </nav>
      </header>

      <main className="mx-auto max-w-6xl px-6">
        <section className="py-20 text-center">
          <p className="mb-4 inline-block rounded-full border border-ink-600 bg-ink-800 px-3 py-1 text-xs text-accent-400">
            grounded code knowledge · durable agent memory
          </p>
          <h1 className="mx-auto max-w-3xl text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl">
            Your codebase, understood — with citations it actually checks.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-400">
            RepoMind turns a repository into a verified code graph plus a memory
            layer any AI agent can query over MCP. Stop re-explaining your
            codebase every time you switch tools.
          </p>
          <div className="mt-8 flex justify-center gap-3">
            <Link
              to="/app"
              className="rounded-lg bg-brand-500 px-5 py-3 font-medium text-white hover:bg-brand-600"
            >
              Index a repo
            </Link>
            <a
              href={apiDocsUrl}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg border border-ink-600 px-5 py-3 font-medium text-slate-200 hover:bg-ink-800"
            >
              View API
            </a>
          </div>
        </section>

        <section className="grid gap-5 pb-24 md:grid-cols-3">
          {features.map((f) => (
            <div
              key={f.title}
              className="rounded-2xl border border-ink-700 bg-ink-900 p-6"
            >
              <f.icon className="h-6 w-6 text-brand-400" />
              <h3 className="mt-4 font-semibold text-white">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-400">
                {f.body}
              </p>
            </div>
          ))}
        </section>
      </main>

      <footer className="border-t border-ink-800 py-8 text-center text-sm text-slate-500">
        RepoMind · built with FastAPI · Postgres + pgvector · React
      </footer>
    </div>
  );
}
