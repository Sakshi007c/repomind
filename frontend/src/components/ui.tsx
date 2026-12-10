import clsx from "clsx";
import { Loader2 } from "lucide-react";
import type {
  ButtonHTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from "react";

export const cn = clsx;

// --- Button ---

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

const buttonVariants: Record<ButtonVariant, string> = {
  primary:
    "bg-pine text-paper-raised hover:bg-pine-deep active:bg-pine-deep disabled:bg-pine/45 disabled:text-paper-raised/90",
  secondary:
    "border border-line-strong bg-paper-raised text-ink hover:border-ink-muted hover:bg-paper-field disabled:opacity-55",
  ghost: "text-ink-soft hover:bg-paper-sunk hover:text-ink disabled:opacity-55",
  danger:
    "border border-line-strong bg-paper-raised text-margin-ink hover:border-margin hover:bg-margin-tint disabled:opacity-55",
};

const buttonSizes: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-sm",
  md: "h-10 px-4 text-[15px]",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

export function Button({
  variant = "primary",
  size = "md",
  loading,
  className,
  children,
  disabled,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex shrink-0 items-center justify-center gap-2 rounded font-semibold transition-colors duration-150 disabled:cursor-not-allowed",
        buttonVariants[variant],
        buttonSizes[size],
        className,
      )}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

// --- Panel (a single entry on the pad; never nest one inside another) ---

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("rounded border border-line bg-paper-raised", className)}>{children}</div>;
}

// --- Inputs ---

const fieldBase =
  "rounded border border-line-strong bg-paper-field px-3 text-[15px] text-ink placeholder:text-ink-muted transition-colors duration-150 hover:border-ink-muted focus:border-pine focus:outline-none focus:ring-2 focus:ring-pine/25 disabled:cursor-not-allowed disabled:bg-paper-sunk disabled:text-ink-muted";

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(fieldBase, "h-10 w-full", className)} {...rest} />;
}

export function Textarea({ className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn(fieldBase, "w-full py-2 leading-relaxed", className)} {...rest} />;
}

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={cn(fieldBase, "h-10 shrink-0 pr-8", className)} {...rest}>
      {children}
    </select>
  );
}

export function Label({ children, htmlFor }: { children: ReactNode; htmlFor?: string }) {
  return (
    <label htmlFor={htmlFor} className="mb-1.5 block text-sm font-medium text-ink-soft">
      {children}
    </label>
  );
}

// --- Section heading used inside app screens ---

export function SectionTitle({ children, aside }: { children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3 border-b border-line pb-2">
      <h2 className="semi-condensed text-base font-bold text-ink">{children}</h2>
      {aside}
    </div>
  );
}

// --- Spinner / loading ---

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("h-5 w-5 animate-spin text-ink-muted", className)} aria-hidden />;
}

/** Skeleton rows: loading reads as the shape of what is coming. */
export function Loading({ label = "Loading…", rows = 3 }: { label?: string; rows?: number }) {
  return (
    <div role="status" aria-live="polite" className="space-y-2 py-2">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-12 animate-pulse rounded border border-line bg-paper-sunk/70"
          style={{ animationDelay: `${i * 120}ms` }}
        />
      ))}
    </div>
  );
}

// --- Badge / tag ---
// Tone keys are semantic: green = verified (stamp blue, verified only), amber = caution,
// red = failed/hallucinated (margin red), brand = in progress (pine),
// accent = agent-authored, slate = neutral, solid = a ready repo (filled pine).

type BadgeTone = "slate" | "green" | "amber" | "red" | "brand" | "accent" | "solid";

const badgeTones: Record<BadgeTone, string> = {
  slate: "border-line-strong bg-paper-sunk text-ink-soft",
  green: "border-stamp/40 bg-stamp-tint text-stamp",
  amber: "border-caution/35 bg-caution-tint text-caution",
  red: "border-margin/40 bg-margin-tint text-margin-ink",
  brand: "border-pine/35 bg-pine-tint text-pine-deep",
  accent: "border-ink/25 bg-paper-raised text-ink",
  solid: "border-pine bg-pine text-paper-raised", // a finished state, filled like the header's primary cell
};

export function Badge({
  tone = "slate",
  className,
  children,
}: {
  tone?: BadgeTone;
  className?: string;
  children: ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 whitespace-nowrap rounded-sm border px-1.5 py-px text-xs font-semibold leading-5",
        badgeTones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

// --- Empty state: teaches the next step, left-aligned like a pad note ---

export function EmptyState({
  icon: Icon,
  title,
  body,
  action,
  className,
}: {
  icon?: React.ComponentType<{ className?: string }>;
  title: string;
  body?: string;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex gap-4 rounded border border-dashed border-line-strong bg-paper-raised/60 px-5 py-6",
        className,
      )}
    >
      {Icon && <Icon className="mt-0.5 h-5 w-5 shrink-0 text-pine" />}
      <div>
        <h3 className="font-semibold text-ink">{title}</h3>
        {body && <p className="mt-1 max-w-prose text-sm text-ink-soft">{body}</p>}
        {action && <div className="mt-4">{action}</div>}
      </div>
    </div>
  );
}

// --- Inline alert ---

export function Notice({
  tone,
  children,
}: {
  tone: "info" | "error";
  children: ReactNode;
}) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn(
        "rounded border px-4 py-3 text-sm",
        tone === "error"
          ? "border-margin/40 bg-margin-tint text-margin-ink"
          : "border-pine/30 bg-pine-tint text-pine-deep",
      )}
    >
      {children}
    </div>
  );
}
