import clsx from "clsx";
import { TOPIC_NAMES, type ToneLabel } from "@/lib/api";

export function Card({ className, children }: { className?: string; children: React.ReactNode }) {
  return <div className={clsx("rounded-[var(--radius-lg)] border border-line bg-surface p-5 shadow-[var(--shadow-card)]", className)}>{children}</div>;
}

export function SectionTitle({ children, hint }: { children: React.ReactNode; hint?: string }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-4">
      <h2 className="font-display text-base font-bold text-slate">{children}</h2>
      {hint && <span className="text-xs text-muted">{hint}</span>}
    </div>
  );
}

const TONE_STYLE: Record<string, string> = {
  positive: "bg-pos-soft text-pos",
  negative: "bg-neg-soft text-neg",
  neutral: "bg-neu-soft text-neu",
  mixed: "bg-accent-soft text-accent",
};

export function ToneBadge({ label, score }: { label: ToneLabel | string; score?: number | null }) {
  return (
    <span className={clsx("inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold", TONE_STYLE[label] ?? TONE_STYLE.neutral)}>
      {label}
      {typeof score === "number" && <span className="font-normal opacity-80">{score > 0 ? "+" : ""}{score.toFixed(2)}</span>}
    </span>
  );
}

export function TopicChip({ topic }: { topic: string }) {
  return <span className="rounded-md bg-canvas px-2 py-0.5 text-xs text-muted">{TOPIC_NAMES[topic] ?? topic}</span>;
}

export function ToneBar({ positive, neutral, negative }: { positive: number; neutral: number; negative: number }) {
  const total = positive + neutral + negative;
  if (!total) return <div className="h-2 rounded-full bg-line" />;
  const pct = (n: number) => `${(n / total) * 100}%`;
  return (
    <div className="flex h-2 overflow-hidden rounded-full bg-line" title={`${positive} positive · ${neutral} neutral · ${negative} negative`}>
      <div className="bg-pos" style={{ width: pct(positive) }} />
      <div className="bg-neu/50" style={{ width: pct(neutral) }} />
      <div className="bg-neg" style={{ width: pct(negative) }} />
    </div>
  );
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div>
      <div className="text-xs uppercase tracking-wide text-muted">{label}</div>
      <div className="mt-1 font-display text-2xl font-bold">{value}</div>
      {hint && <div className="text-xs text-muted">{hint}</div>}
    </div>
  );
}

export function toneLabel(avg: number | null): ToneLabel {
  if (avg === null) return "neutral";
  if (avg >= 0.05) return "positive";
  if (avg <= -0.05) return "negative";
  return "neutral";
}
