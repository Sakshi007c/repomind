import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Bot, ShieldCheck, ShieldX, User } from "lucide-react";
import { PadHeader, headerItem } from "@/components/PadHeader";
import IndexRepoForm from "@/components/IndexRepoForm";
import { cn } from "@/components/ui";

const apiDocsUrl = `${import.meta.env.VITE_API_URL ?? ""}/docs`;

/**
 * A row on the pad: a margin cell (left of the red rule) and a body cell.
 * On small screens the margin collapses and its content sits above the body.
 */
function PadRow({
  margin,
  children,
  className,
}: {
  margin?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("grid grid-cols-1 gap-x-8 lg:grid-cols-[8.5rem_1fr]", className)}>
      <div className="mb-2 flex lg:mb-0 lg:justify-end lg:pt-1">{margin}</div>
      <div className="min-w-0">{children}</div>
    </div>
  );
}

function Stamp({ ok, children, delay }: { ok: boolean; children: ReactNode; delay: number }) {
  const Icon = ok ? ShieldCheck : ShieldX;
  return (
    <span
      style={{ animationDelay: `${delay}ms` }}
      className={cn(
        "motion-safe:animate-[stamp_420ms_cubic-bezier(0.16,1,0.3,1)_both] inline-flex items-center gap-1 rounded-sm border-[1.5px] px-1.5 py-0.5 text-xs font-bold",
        ok ? "border-stamp text-stamp" : "border-margin text-margin-ink",
      )}
    >
      <Icon className="h-3.5 w-3.5" aria-hidden />
      {children}
    </span>
  );
}

function Cite({ ok, children }: { ok: boolean; children: ReactNode }) {
  return (
    <span
      className={cn(
        "mx-0.5 whitespace-nowrap rounded-sm border px-1 font-mono text-[0.8em]",
        ok ? "border-stamp/40 bg-stamp-tint text-stamp" : "border-margin/40 bg-margin-tint text-margin-ink",
      )}
    >
      {children}
    </span>
  );
}

const steps = [
  {
    term: "Index",
    body: "Clones a public repository, parses Python and JS/TS with tree-sitter, and stores symbols, imports and references as a graph next to the embeddings. Code is read, never executed.",
    artifact: "queued → cloning → parsing → embedding → ready",
  },
  {
    term: "Ask",
    body: "Retrieval starts from the closest chunks, then follows imports and references so behaviour spread across files is in context. Each file:line in the answer is checked against the indexed source before you see it.",
    artifact: "[six.py:L856-L866]  verified",
  },
  {
    term: "Remember",
    body: "Decisions, gotchas and conventions are saved as memories. Answers recall them as a separate layer, never mixed in with file citations.",
    artifact: "memory · person · dashboard",
  },
  {
    term: "Connect",
    body: "A per-repo token lets any MCP client (Cursor, Claude Code, Claude Desktop) search the code and read or write the same memory.",
    artifact: "Authorization: Bearer rmk_…",
  },
];

const tools = [
  ["search_code", "Ranked snippets, each with a [path:Lx-Ly] citation"],
  ["explain_symbol", "Signature, docstring and source for one symbol"],
  ["related", "Neighbours in the code graph: what it imports and what uses it"],
  ["get_memory", "Semantic recall over the team's memories"],
  ["save_memory", "Persist a durable note, recorded as written by an agent"],
];

export default function Landing() {
  return (
    <div className="pad-grid min-h-full">
      <PadHeader home="/">
        <a href="#how" className={headerItem({ hideOnMobile: true })}>
          How it works
        </a>
        <a href="#agents" className={headerItem({ hideOnMobile: true })}>
          Agents
        </a>
        <a href={apiDocsUrl} target="_blank" rel="noreferrer" className={cn(headerItem(), "hidden md:flex")}>
          API docs
        </a>
        <Link to="/app" className={headerItem({ primary: true })}>
          Sign in
        </Link>
      </PadHeader>

      <main className="relative mx-auto max-w-6xl pl-9 pr-5 sm:px-8 sm:pl-14 lg:pl-8">
        {/* The pad's red margin rule. */}
        <div
          aria-hidden
          className="pointer-events-none absolute bottom-0 top-0 left-5 w-px bg-margin/70 sm:left-8 lg:left-[calc(2rem+8.5rem+1rem)]"
        />

        <section className="pb-9 pt-8 sm:pt-10">
          <PadRow>
            <h1 className="condensed max-w-[19ch] text-[2.75rem] font-extrabold leading-[0.95] tracking-[-0.01em] text-ink sm:text-6xl lg:text-[4.25rem]">
              Answers about your codebase, with every reference checked.
            </h1>
            <p className="mt-5 max-w-[60ch] text-lg leading-relaxed text-ink-soft">
              RepoMind indexes a repository into a code graph, answers questions with file:line
              citations it verifies against the source, and keeps one memory that your team and
              its AI agents both read and write.
            </p>
            <IndexRepoForm id="hero-repo" className="mt-6" />
            <p className="mt-2 text-sm text-ink-muted">
              Public GitHub, GitLab and Bitbucket repos. Python and JS/TS are parsed.
            </p>
          </PadRow>
        </section>

        <section aria-labelledby="example-title" className="pb-20">
          <PadRow
            margin={
              <span className="condensed text-2xl font-extrabold text-pine" aria-hidden>
                Q.
              </span>
            }
          >
            <h2 id="example-title" className="sr-only">
              Example answer
            </h2>
            <p className="text-xl font-semibold text-ink">
              How does <code className="font-mono text-[0.9em]">with_metaclass</code> create the
              class?{" "}
              <span className="text-sm font-medium text-ink-muted">Example on benjaminp/six, abridged</span>
            </p>
          </PadRow>

          <PadRow
            className="mt-3"
            margin={
              <span className="condensed text-2xl font-extrabold text-pine" aria-hidden>
                A.
              </span>
            }
          >
            <div className="max-w-[74ch] rounded border border-line bg-paper-raised px-5 py-3.5 leading-relaxed text-ink">
              It returns a throwaway base class whose own metaclass intercepts the first subclass
              definition <Cite ok>six.py:L856-L866</Cite>. When your class is created, that
              temporary metaclass calls the real one with your bases, so the placeholder never
              appears in the final MRO <Cite ok>six.py:L862-L864</Cite>. On Python 2 the same
              helper is used by <code className="font-mono text-[0.9em]">add_metaclass</code>{" "}
              <Cite ok={false}>six.py:L1204-L1210</Cite>.
            </div>
          </PadRow>

          <div className="mt-3 space-y-2">
            {[
              { ok: true, ref: "six.py:L856-L866", line: "def with_metaclass(meta, *bases):", d: 150 },
              { ok: true, ref: "six.py:L862-L864", line: "return meta(name, bases, d)", d: 330 },
              { ok: false, ref: "six.py:L1204-L1210", line: "lines not found in the indexed file", d: 510 },
            ].map((c) => (
              <PadRow
                key={c.ref}
                margin={
                  <Stamp ok={c.ok} delay={c.d}>
                    {c.ok ? "verified" : "hallucinated"}
                  </Stamp>
                }
              >
                <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 border-b border-line pb-2 font-mono text-sm">
                  <span className={c.ok ? "text-ink" : "text-margin-ink line-through decoration-1"}>
                    {c.ref}
                  </span>
                  <span className={c.ok ? "text-ink-muted" : "font-sans text-margin-ink"}>
                    {c.line}
                  </span>
                </div>
              </PadRow>
            ))}
          </div>

          <PadRow className="mt-4">
            <p className="max-w-[65ch] text-sm text-ink-soft">
              Two of three citations verified against source. The third pointed past the end of the
              file, so it is flagged instead of being shown as fact.
            </p>
          </PadRow>
        </section>

        <section id="how" aria-labelledby="how-title" className="scroll-mt-6 border-t border-line pb-20 pt-14">
          <PadRow>
            <h2 id="how-title" className="condensed text-4xl font-extrabold leading-none text-ink sm:text-5xl">
              From repository to grounded answer
            </h2>
          </PadRow>
          <dl className="mt-10">
            {steps.map((s) => (
              <PadRow
                key={s.term}
                className="border-t border-line py-6 last:border-b"
                margin={
                  <dt className="semi-condensed text-xl font-extrabold text-pine">{s.term}</dt>
                }
              >
                <dd className="grid gap-3 md:grid-cols-[minmax(0,1fr)_17rem] md:gap-10">
                  <p className="max-w-[62ch] leading-relaxed text-ink-soft">{s.body}</p>
                  <code className="self-start font-mono text-xs leading-relaxed text-ink-muted">
                    {s.artifact}
                  </code>
                </dd>
              </PadRow>
            ))}
          </dl>
        </section>

        <section id="agents" aria-labelledby="agents-title" className="scroll-mt-6 pb-20">
          <PadRow>
            <h2
              id="agents-title"
              className="condensed text-4xl font-extrabold leading-none text-ink sm:text-5xl"
            >
              One memory for the team and its agents
            </h2>
            <p className="mt-4 max-w-[62ch] leading-relaxed text-ink-soft">
              The MCP server calls the same services as the dashboard, so what an agent saves shows
              up for the team, and what the team writes reaches every agent.
            </p>

            <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
              <table className="w-full border-collapse text-left text-sm">
                <caption className="mb-2 text-left text-sm font-semibold text-ink">
                  Tools exposed over MCP
                </caption>
                <tbody>
                  {tools.map(([name, what]) => (
                    <tr key={name} className="border-t border-line last:border-b">
                      <th scope="row" className="w-40 py-2.5 pr-4 align-top font-mono text-[13px] font-medium text-pine-deep">
                        {name}
                      </th>
                      <td className="py-2.5 text-ink-soft">{what}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div>
                <p className="mb-2 text-sm font-semibold text-ink">Memories, signed by who wrote them</p>
                <ol className="space-y-3">
                  <li className="rounded border border-line bg-paper-raised px-4 py-3">
                    <p className="font-semibold text-ink">Payments retries are capped at three</p>
                    <p className="mt-1 text-sm text-ink-soft">
                      Higher counts tripped the provider's rate limit in staging. Change both the
                      client and the worker together.
                    </p>
                    <p className="mt-2 flex items-center gap-1.5 text-xs text-ink-muted">
                      <User className="h-3.5 w-3.5" aria-hidden /> person · dashboard
                    </p>
                  </li>
                  <li className="rounded border border-line bg-paper-raised px-4 py-3">
                    <p className="font-semibold text-ink">Feature flags are read once at boot</p>
                    <p className="mt-1 text-sm text-ink-soft">
                      Toggling a flag needs a worker restart; there is no live reload.
                    </p>
                    <p className="mt-2 flex items-center gap-1.5 text-xs text-ink-muted">
                      <Bot className="h-3.5 w-3.5" aria-hidden /> agent · mcp
                    </p>
                  </li>
                </ol>
                <p className="mt-2 text-xs text-ink-muted">Example memories.</p>
              </div>
            </div>
          </PadRow>
        </section>

        <section aria-labelledby="start-title" className="border-t border-line pb-24 pt-14">
          <PadRow>
            <h2 id="start-title" className="condensed text-4xl font-extrabold leading-none text-ink sm:text-5xl">
              Index your first repository
            </h2>
            <IndexRepoForm id="footer-repo" className="mt-8" />
            <p className="mt-8 text-sm text-ink-soft">Or run the whole stack locally, with no API keys:</p>
            <pre className="mt-2 max-w-2xl overflow-x-auto rounded border border-line bg-paper-sunk px-4 py-3 font-mono text-[13px] text-ink">
              cp .env.example .env{"\n"}docker compose up -d --build
            </pre>
          </PadRow>
        </section>
      </main>

      <footer className="border-t border-pine/40 bg-paper">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-6 text-sm text-ink-muted sm:px-8">
          <span>RepoMind · MIT licensed · FastAPI, Postgres + pgvector, React</span>
          <a href={apiDocsUrl} target="_blank" rel="noreferrer" className="underline hover:text-ink">
            API reference
          </a>
        </div>
      </footer>
    </div>
  );
}
