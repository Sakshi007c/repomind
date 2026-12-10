import { useState, type FormEvent } from "react";
import { KeyRound, Trash2, TriangleAlert } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useCreateToken, useRevokeToken, useTokens } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Button, EmptyState, Input, Label, Loading } from "@/components/ui";
import { CopyButton, MonoTag } from "@/components/common";
import { relativeTime } from "@/lib/format";

const TOOLS = ["search_code", "explain_symbol", "related", "get_memory", "save_memory"];

export default function Mcp() {
  const { repo } = useRepoContext();
  const toast = useToast();
  const tokens = useTokens(repo.id);
  const create = useCreateToken(repo.id);
  const revoke = useRevokeToken(repo.id);

  const [name, setName] = useState("mcp");
  const [plaintext, setPlaintext] = useState<string | null>(null);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      const created = await create.mutateAsync(name.trim() || "mcp");
      setPlaintext(created.token);
      toast.success("Token created. Copy it now.");
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not create token"));
    }
  }

  const sampleToken = plaintext ?? "rmk_************************";
  const desktopConfig = `{
  "mcpServers": {
    "repomind-${repo.name.split("/").pop()}": {
      "command": "python",
      "args": ["-m", "app.mcp"],
      "cwd": "/path/to/repomind/backend",
      "env": { "REPOMIND_API_TOKEN": "${sampleToken}" }
    }
  }
}`;

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="min-w-0 space-y-8">
        <section aria-labelledby="mcp-intro">
          <h2 id="mcp-intro" className="semi-condensed text-base font-bold text-ink">
            Connect an agent over MCP
          </h2>
          <p className="mt-2 max-w-[68ch] text-sm leading-relaxed text-ink-soft">
            A token belongs to this repository, so agents never pass a repo id. Any MCP client that
            holds it can call these tools, and memories it saves show up here for the team.
          </p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {TOOLS.map((t) => (
              <MonoTag key={t}>{t}</MonoTag>
            ))}
          </div>
        </section>

        {plaintext && (
          <section
            role="status"
            className="rounded border-[1.5px] border-margin bg-paper-raised p-4"
          >
            <p className="flex items-center gap-2 text-sm font-semibold text-margin-ink">
              <TriangleAlert className="h-4 w-4" aria-hidden />
              Copy this token now. It is shown only once.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <code className="min-w-0 flex-1 overflow-x-auto rounded border border-line bg-paper-sunk px-3 py-2 font-mono text-[13px] text-ink">
                {plaintext}
              </code>
              <CopyButton value={plaintext} label="Copy token" />
            </div>
          </section>
        )}

        <section aria-labelledby="config-title">
          <div className="mb-2 flex items-center justify-between gap-3 border-b border-line pb-2">
            <h2 id="config-title" className="semi-condensed text-base font-bold text-ink">
              Claude Desktop config
            </h2>
            <CopyButton value={desktopConfig} label="Copy config" />
          </div>
          <pre className="overflow-x-auto rounded border border-line bg-paper-sunk p-3 font-mono text-[13px] leading-relaxed text-ink">
            {desktopConfig}
          </pre>
          <p className="mt-2 text-sm text-ink-muted">
            Remote agents use the streamable-HTTP endpoint{" "}
            <code className="font-mono text-[13px] text-ink">/mcp</code> with{" "}
            <code className="break-all font-mono text-[13px] text-ink">Authorization: Bearer {sampleToken}</code>.
          </p>
        </section>

        <section aria-labelledby="tokens-title">
          <h2 id="tokens-title" className="semi-condensed mb-3 border-b border-line pb-2 text-base font-bold text-ink">
            Active tokens
          </h2>
          {tokens.isLoading && <Loading label="Loading tokens…" rows={2} />}
          {tokens.data && tokens.data.length === 0 && (
            <EmptyState
              icon={KeyRound}
              title="No tokens yet"
              body="Create one with the form on this page, paste it into your agent's config, and revoke it here whenever you like."
            />
          )}
          {tokens.data && tokens.data.length > 0 && (
            <ul className="divide-y divide-line rounded border border-line bg-paper-raised">
              {tokens.data.map((t) => (
                <li key={t.id} className="flex items-center justify-between gap-3 px-4 py-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="truncate font-semibold text-ink">{t.name}</span>
                      <MonoTag>{t.token_prefix}…</MonoTag>
                    </div>
                    <p className="mt-0.5 text-sm text-ink-muted">
                      created {relativeTime(t.created_at)} ·{" "}
                      {t.last_used_at ? `last used ${relativeTime(t.last_used_at)}` : "never used"}
                    </p>
                  </div>
                  <Button
                    variant="danger"
                    size="sm"
                    loading={revoke.isPending && revoke.variables === t.id}
                    onClick={async () => {
                      if (!confirm(`Revoke token "${t.name}"? Agents using it lose access immediately.`)) return;
                      try {
                        await revoke.mutateAsync(t.id);
                        toast.success("Token revoked");
                      } catch (err) {
                        toast.error(apiErrorMessage(err));
                      }
                    }}
                  >
                    {!(revoke.isPending && revoke.variables === t.id) && <Trash2 className="h-4 w-4" />}
                    Revoke
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <aside aria-labelledby="new-token-title">
        <div className="rounded border border-line bg-paper-raised p-5 lg:sticky lg:top-6">
          <h2 id="new-token-title" className="semi-condensed text-base font-bold text-ink">
            New token
          </h2>
          <form onSubmit={onCreate} className="mt-4 space-y-3.5">
            <div>
              <Label htmlFor="t-name">Label</Label>
              <Input id="t-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="claude-desktop" />
            </div>
            <Button type="submit" className="w-full" loading={create.isPending}>
              Create token
            </Button>
          </form>
          <p className="mt-3 text-sm text-ink-muted">
            The full token is shown once, when it's created. Name it after the agent or machine that
            will use it.
          </p>
        </div>
      </aside>
    </div>
  );
}
