import { describe, it, expect, vi, afterEach } from "vitest";
import { citationLabel, citationTone, relativeTime, repoStatusTone } from "@/lib/format";

describe("relativeTime", () => {
  afterEach(() => vi.useRealTimers());

  function at(secondsAgo: number): string {
    return new Date(Date.now() - secondsAgo * 1000).toISOString();
  }

  it("reports sub-minute as 'just now'", () => {
    expect(relativeTime(at(10))).toBe("just now");
  });

  it("rounds to minutes then hours then days", () => {
    expect(relativeTime(at(5 * 60))).toBe("5m ago");
    expect(relativeTime(at(3 * 3600))).toBe("3h ago");
    expect(relativeTime(at(2 * 86400))).toBe("2d ago");
  });

  it("falls back to a locale date beyond 30 days", () => {
    const out = relativeTime(at(40 * 86400));
    expect(out).not.toMatch(/ago|just now/);
  });
});

describe("tone mappings", () => {
  it("maps repo status to a tone", () => {
    expect(repoStatusTone("ready")).toBe("green");
    expect(repoStatusTone("failed")).toBe("red");
    expect(repoStatusTone("queued")).toBe("slate");
    expect(repoStatusTone("embedding")).toBe("brand");
  });

  it("maps citation status to tone + label", () => {
    expect(citationTone("verified")).toBe("green");
    expect(citationTone("unverified_source")).toBe("amber");
    expect(citationTone("hallucinated")).toBe("red");
    expect(citationLabel.unverified_source).toBe("unverified");
  });
});
