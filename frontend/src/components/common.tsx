import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { Badge, Button, cn } from "@/components/ui";
import { repoStatusTone } from "@/lib/format";
import type { Repo } from "@/lib/types";

export function RepoStatusBadge({ repo }: { repo: Repo }) {
  // Stamp blue is reserved for verified citations: a ready repo is a filled pine
  // tag, work in progress an outlined pine one.
  const mapped = repoStatusTone(repo.status);
  const tone = mapped === "green" ? "solid" : mapped;
  const label =
    repo.status === "ready"
      ? "ready"
      : repo.status === "failed"
        ? "failed"
        : `${repo.status}${repo.progress ? ` ${repo.progress}%` : ""}`;
  return (
    <Badge tone={tone} className="nums">
      {label}
    </Badge>
  );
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
      <span aria-live="polite">{copied ? "Copied" : label}</span>
    </Button>
  );
}

export function MonoTag({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <code
      className={cn(
        "rounded-sm border border-line bg-paper-sunk px-1.5 py-px font-mono text-xs text-ink-soft",
        className,
      )}
    >
      {children}
    </code>
  );
}

/** The wordmark: set like the printed header of a computation pad. */
export function Wordmark({ className, inverse }: { className?: string; inverse?: boolean }) {
  return (
    <span
      className={cn(
        "condensed inline-flex items-baseline gap-1.5 text-[22px] font-extrabold leading-none",
        inverse ? "text-paper-raised" : "text-ink",
        className,
      )}
    >
      RepoMind
    </span>
  );
}
