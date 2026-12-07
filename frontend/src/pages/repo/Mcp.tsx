import { useState, type FormEvent } from "react";
import { KeyRound, Plug, Trash2, TriangleAlert } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useCreateToken, useRevokeToken, useTokens } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Badge, Button, Card, EmptyState, Input, Label, Loading } from "@/components/ui";
import { CopyButton } from "@/components/common";
import { relativeTime } from "@/lib/format";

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
      toast.success("Token created — copy it now");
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
    <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
      <div className="space-y-5">
        <Card className="p-5">
          <h3 className="flex items-center gap-2 font-semibold text-white">
            <Plug className="h-4 w-4 text-brand-400" /> Connect an agent over MCP
          </h3>
          <p className="mt-2 text-sm text-slate-400">
            A per-repo token authenticates any MCP client <em>and names this repository</em>, so
            tools need no repo id. Agents get <code className="text-accent-400">search_code</code>,{" "}
            <code className="text-accent-400">explain_symbol</code>,{" "}
            <code className="text-accent-400">related</code>,{" "}
            <code className="text-accent-400">get_memory</code> and{" "}
            <code className="text-accent-400">save_memory</code> — so knowledge survives tool and
            session switches.
          </p>
        </Card>

        {plaintext && (
          <Card className="border-accent-500/40 bg-accent-500/5 p-5">
            <div className="flex items-center gap-2 text-sm font-medium text-accent-300">
              <TriangleAlert className="h-4 w-4" />
              Copy this token now — it is shown only once.
            </div>
            <div className="mt-3 flex items-center gap-2">
              <code className="flex-1 overflow-x-auto rounded-lg border border-ink-700 bg-ink-950 px-3 py-2 font-mono text-xs text-accent-300">
                {plaintext}
              </code>
              <CopyButton value={plaintext} label="Copy" />
            </div>
          </Card>
        )}

        <div>
          <h3 className="mb-2 flex items-center justify-between text-sm font-semibold text-slate-300">
            <span>Claude Desktop config</span>
            <CopyButton value={desktopConfig} label="Copy config" />
          </h3>
          <pre className="overflow-x-auto rounded-lg border border-ink-700 bg-ink-950 p-3 font-mono text-xs text-slate-300">
            {desktopConfig}
          </pre>
          <p className="mt-2 text-xs text-slate-500">
            Remote agents instead point at the streamable-HTTP endpoint{" "}
            <code className="text-accent-400">/mcp</code> with{" "}
            <code className="text-accent-400">Authorization: Bearer {sampleToken}</code>.
          </p>
        </div>

        <div>
          <h3 className="mb-2 text-sm font-semibold text-slate-300">Active tokens</h3>
          {tokens.isLoading && <Loading label="Loading tokens…" />}
          {tokens.data && tokens.data.length === 0 && (
            <EmptyState
              icon={KeyRound}
              title="No tokens yet"
              body="Create one to connect an agent."
            />
          )}
          <div className="space-y-2">
            {tokens.data?.map((t) => (
              <Card key={t.id} className="flex items-center justify-between gap-3 p-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="truncate text-sm text-slate-200">{t.name}</span>
                    <Badge tone="slate" className="font-mono">
                      {t.token_prefix}…
                    </Badge>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    created {relativeTime(t.created_at)} ·{" "}
                    {t.last_used_at ? `last used ${relativeTime(t.last_used_at)}` : "never used"}
                  </p>
                </div>
                <Button
                  variant="danger"
                  size="sm"
                  loading={revoke.isPending && revoke.variables === t.id}
                  onClick={async () => {
                    if (!confirm(`Revoke token "${t.name}"?`)) return;
                    try {
                      await revoke.mutateAsync(t.id);
                      toast.success("Token revoked");
                    } catch (err) {
                      toast.error(apiErrorMessage(err));
                    }
                  }}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </Card>
            ))}
          </div>
        </div>
      </div>

      <aside>
        <Card className="p-4">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-200">
            <KeyRound className="h-4 w-4" /> New token
          </h3>
          <form onSubmit={onCreate} className="space-y-3">
            <div>
              <Label htmlFor="t-name">Label</Label>
              <Input
                id="t-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="claude-desktop"
              />
            </div>
            <Button type="submit" className="w-full" loading={create.isPending}>
              Create token
            </Button>
          </form>
          <p className="mt-3 text-xs text-slate-500">
            The plaintext is shown once at creation. Store it in your agent's config; revoke any time.
          </p>
        </Card>
      </aside>
    </div>
  );
}
