import clsx from "clsx";
import { badgeTint } from "./nav";

/** Rounded square with the ticker, tinted per company (used instead of third-party logos). */
export function TickerBadge({ ticker, index, size = "md" }: { ticker: string; index: number; size?: "sm" | "md" }) {
  const label = ticker.replace(/\..*$/, "").slice(0, 4);
  return (
    <span
      className={clsx(
        "inline-flex shrink-0 items-center justify-center rounded-[var(--radius-sm)] font-display font-bold tracking-tight",
        size === "md" ? "h-9 w-9 text-[0.65rem]" : "h-7 w-7 text-[0.55rem]",
        badgeTint(index),
      )}
      aria-hidden
    >
      {label}
    </span>
  );
}
