import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { Wordmark } from "@/components/common";
import { cn } from "@/components/ui";

/**
 * The pad's printed header: one ruled strip split into field cells.
 * Every cell is a plain link or control; no captions above them.
 */
export function PadHeader({ home, children }: { home: string; children?: ReactNode }) {
  return (
    <header className="mx-auto w-full max-w-6xl px-5 pt-4 sm:px-8">
      <div className="flex h-12 items-stretch rounded-sm border border-ink/60 bg-paper-raised">
        <Link
          to={home}
          aria-label="RepoMind home"
          className="flex items-center border-r border-ink/60 px-4 text-pine hover:bg-paper-sunk"
        >
          <Wordmark className="text-pine" />
        </Link>
        <div className="flex-1" />
        {children}
      </div>
      <div className="mt-[3px] h-px bg-ink/30" aria-hidden />
    </header>
  );
}

const cellBase =
  "flex items-center gap-1.5 border-l border-ink/60 px-3 text-sm font-semibold transition-colors duration-150 sm:px-4";

export function HeaderCell({
  children,
  className,
  primary,
  hideOnMobile,
}: {
  children: ReactNode;
  className?: string;
  primary?: boolean;
  hideOnMobile?: boolean;
}) {
  return (
    <div
      className={cn(
        cellBase,
        primary ? "bg-pine text-paper-raised" : "text-ink",
        hideOnMobile && "hidden sm:flex",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** Classes for a link or button that fills a header cell. */
export function headerItem(opts: { primary?: boolean; hideOnMobile?: boolean; active?: boolean } = {}) {
  return cn(
    cellBase,
    opts.primary ? "bg-pine text-paper-raised hover:bg-pine-deep" : "text-ink hover:bg-paper-sunk",
    opts.active && "bg-pine-tint",
    opts.hideOnMobile && "hidden sm:flex",
  );
}
