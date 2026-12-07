import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { Badge, Button, cn } from "@/components/ui";
import { repoStatusTone } from "@/lib/format";
import type { Repo } from "@/lib/types";

export function RepoStatusBadge({ repo }: { repo: Repo }) {
  const tone = repoStatusTone(repo.status);
  const label =
    repo.status === "ready"
      ? "ready"
      : repo.status === "failed"
        ? "failed"
        : `${repo.status}${repo.progress ? ` ${repo.progress}%` : ""}`;
  return <Badge tone={tone}>{label}</Badge>;
}

export function CopyButton({
  value,
  label = "Copy",
  className,
}: {
  value: string;
  label?: string;
  className?: string;
}) {
  const [copied, setCopied] = useState(false);
  return (
    <Button
      variant="secondary"
      size="sm"
      className={className}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
        } catch {
          // Clipboard API may be unavailable (non-HTTPS); fail silently.
        }
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
      }}
    >
      {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
      {copied ? "Copied" : label}
    </Button>
  );
}

export function MonoTag({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <code
      className={cn(
        "rounded bg-ink-800 px-1.5 py-0.5 font-mono text-xs text-accent-400",
        className,
      )}
    >
      {children}
    </code>
  );
}
