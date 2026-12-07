import type { CitationStatus, RepoStatus } from "@/lib/types";

export function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  const diff = Date.now() - then;
  const s = Math.round(diff / 1000);
  if (s < 60) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.round(h / 24);
  if (d < 30) return `${d}d ago`;
  return new Date(iso).toLocaleDateString();
}

type Tone = "slate" | "green" | "amber" | "red" | "brand" | "accent";

export function repoStatusTone(status: RepoStatus): Tone {
  switch (status) {
    case "ready":
      return "green";
    case "failed":
      return "red";
    case "queued":
      return "slate";
    default:
      return "brand"; // cloning / parsing / embedding
  }
}

export function citationTone(status: CitationStatus): Tone {
  switch (status) {
    case "verified":
      return "green";
    case "unverified_source":
      return "amber";
    case "hallucinated":
      return "red";
  }
}

export const citationLabel: Record<CitationStatus, string> = {
  verified: "verified",
  unverified_source: "unverified",
  hallucinated: "hallucinated",
};
