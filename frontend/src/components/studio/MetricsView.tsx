"use client";

import clsx from "clsx";
import Link from "next/link";
import { motion } from "motion/react";
import { useState } from "react";
import { EASE_FELIX, GrowBar, Stagger, StaggerItem, SwapNumber } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import { dayMonth, fmt, num } from "@/lib/format";

export interface MetricsData {
  days: number;
  totals: {
    runs: number;
    out_of_scope: number;
    errors: number;
    retried: number;
    input_tokens: number;
    output_tokens: number;
    cost_usd: number;
    p50_ms: number | null;
    p95_ms: number | null;
    out_of_scope_rate: number | null;
    retry_rate: number | null;
    error_rate: number | null;
  };
  nodes: { node: "router" | "retrieve" | "summarize" | "verify_citations"; executions: number; p50_ms: number | null; p95_ms: number | null; errors: number }[];
  daily: { day: string; runs: number; input_tokens: number; output_tokens: number; cost_usd: number; p50_ms: number | null }[];
  versions: {
    prompt_version: string;
    params_version: string;
    runs: number;
    p50_ms: number | null;
    retry_rate: number | null;
    out_of_scope_rate: number | null;
    avg_citations: number | null;
    avg_tokens: number | null;
  }[];
}

const NODE_BAR: Record<string, string> = { router: "bg-blueberry", retrieve: "bg-brand", summarize: "bg-lime", verify_citations: "bg-cactus" };
type DailyMetric = "runs" | "tokens" | "cost";

export function MetricsView({ data }: { data: MetricsData }) {
  const { t, locale } = useI18n();
  const m = t.studio.met;
  const tt = data.totals;
  const pct = (v: number | null) => (v === null ? "—" : `${num(v * 100, locale, 0)}%`);
  const secs = (ms: number | null) => (ms === null ? "—" : `${num(ms / 1000, locale, 1)} s`);

  return (
    <Stagger className="space-y-4" step={0.05}>
      <StaggerItem className="flex items-center gap-2 text-sm">
        <span className="text-muted">{m.period}</span>
        {[1, 7, 30].map((d) => (
          <Link
            key={d}
            href={`/studio/metrics?days=${d}`}
            className={clsx("rounded-full border px-3 py-1 text-xs font-medium", data.days === d ? "border-slate bg-slate text-linen" : "border-line bg-white text-muted hover:text-slate")}
          >
            {fmt(m.days, { n: d })}
          </Link>
        ))}
      </StaggerItem>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi tint="bg-soft-lime/55 border-lime/60" label={m.runs} value={num(tt.runs, locale)} sub={`${num(tt.errors, locale)} ${m.errors}`} />
        <Kpi tint="bg-light-sky/70 border-sky/70" label={m.latency} value={`${secs(tt.p50_ms)} / ${secs(tt.p95_ms)}`} />
        <Kpi tint="bg-stone/80 border-concrete/60" label={m.outOfScope} value={pct(tt.out_of_scope_rate)} sub={`${m.retries}: ${pct(tt.retry_rate)}`} />
        <Kpi tint="bg-lychee/45 border-lychee/80" label={m.cost} value={`$${tt.cost_usd.toFixed(4)}`} sub={`${num(tt.input_tokens + tt.output_tokens, locale)} ${m.tokens.toLowerCase()}`} />
      </div>

      {tt.runs === 0 ? (
        <StaggerItem>
          <p className="rounded-[var(--radius-lg)] border border-line bg-white p-6 text-sm text-muted">{m.empty}</p>
        </StaggerItem>
      ) : (
        <>
          <div className="grid gap-3 lg:grid-cols-2">
            <StaggerItem>
              <Panel title={m.perNode} hint={m.perNodeHint}>
                <NodeLatency nodes={data.nodes} />
              </Panel>
            </StaggerItem>
            <StaggerItem>
              <Daily daily={data.daily} />
            </StaggerItem>
          </div>
          <StaggerItem>
            <Panel title={m.versions} hint={m.versionsHint}>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[40rem] text-sm">
                  <thead>
                    <tr className="border-b border-line text-left text-[0.65rem] uppercase tracking-wider text-slate-50">
                      <th className="py-2 font-semibold">{m.prompt}</th>
                      <th className="py-2 font-semibold">{m.params}</th>
                      <th className="py-2 text-right font-semibold">{m.runs}</th>
                      <th className="py-2 text-right font-semibold">p50</th>
                      <th className="py-2 text-right font-semibold">{m.retries}</th>
                      <th className="py-2 text-right font-semibold">{m.outOfScope}</th>
                      <th className="py-2 text-right font-semibold">{m.avgCitations}</th>
                      <th className="py-2 text-right font-semibold">{m.avgTokens}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.versions.map((v, i) => (
                      <motion.tr
                        key={`${v.prompt_version}-${v.params_version}`}
                        initial={{ opacity: 0, y: 6 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.2 + i * 0.05, duration: 0.4, ease: EASE_FELIX }}
                        className="border-b border-line last:border-0"
                      >
                        <td className="py-2.5 font-mono text-xs">{v.prompt_version}</td>
                        <td className="py-2.5 font-mono text-xs">{v.params_version}</td>
                        <td className="py-2.5 text-right tabular-nums">{num(v.runs, locale)}</td>
                        <td className="py-2.5 text-right tabular-nums">{secs(v.p50_ms)}</td>
                        <td className="py-2.5 text-right tabular-nums">{pct(v.retry_rate)}</td>
                        <td className="py-2.5 text-right tabular-nums">{pct(v.out_of_scope_rate)}</td>
                        <td className="py-2.5 text-right tabular-nums">{v.avg_citations === null ? "—" : num(v.avg_citations, locale, 1)}</td>
                        <td className="py-2.5 text-right tabular-nums">{v.avg_tokens === null ? "—" : num(v.avg_tokens, locale)}</td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </StaggerItem>
        </>
      )}
    </Stagger>
  );
}

function Kpi({ tint, label, value, sub }: { tint: string; label: string; value: string; sub?: string }) {
  return (
    <StaggerItem className={clsx("flex min-h-32 flex-col rounded-[var(--radius-lg)] border p-4 md:p-5", tint)}>
      <span className="text-xs font-medium text-slate-70">{label}</span>
      <span className="mt-2 font-display text-2xl font-bold tracking-tight md:text-3xl">
        <SwapNumber value={value} />
      </span>
      {sub && <span className="mt-auto pt-2 text-xs text-slate-70">{sub}</span>}
    </StaggerItem>
  );
}

function Panel({ title, hint, children, aside }: { title: string; hint?: string; children: React.ReactNode; aside?: React.ReactNode }) {
  return (
    <section className="h-full rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
      <header className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="font-display text-base font-bold">{title}</h2>
          {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
        </div>
        {aside}
      </header>
      {children}
    </section>
  );
}

function NodeLatency({ nodes }: { nodes: MetricsData["nodes"] }) {
  const { t, locale } = useI18n();
  const max = Math.max(1, ...nodes.map((n) => n.p95_ms ?? 0));
  return (
    <ul className="space-y-4">
      {nodes.map((n, i) => (
        <li key={n.node}>
          <div className="flex items-baseline justify-between text-sm">
            <span className="font-medium">{t.studio.detail.nodes[n.node]}</span>
            <span className="text-xs tabular-nums text-muted">
              {n.p50_ms === null ? "—" : `${num(n.p50_ms, locale)} / ${num(n.p95_ms ?? 0, locale)} ms`} · {num(n.executions, locale)} {t.studio.met.executions}
            </span>
          </div>
          <div className="relative mt-1.5 h-3 overflow-hidden rounded-full bg-stone/70">
            <GrowBar value={(n.p95_ms ?? 0) / max} direction="horizontal" className={clsx("rounded-full opacity-35", NODE_BAR[n.node])} delay={0.2 + i * 0.07} />
            <GrowBar value={(n.p50_ms ?? 0) / max} direction="horizontal" className={clsx("rounded-full", NODE_BAR[n.node])} delay={0.3 + i * 0.07} />
          </div>
        </li>
      ))}
    </ul>
  );
}

function Daily({ daily }: { daily: MetricsData["daily"] }) {
  const { t, locale } = useI18n();
  const m = t.studio.met;
  const [metric, setMetric] = useState<DailyMetric>("runs");
  const value = (d: MetricsData["daily"][number]) => (metric === "runs" ? d.runs : metric === "tokens" ? d.input_tokens + d.output_tokens : d.cost_usd);
  const label = (v: number) => (metric === "cost" ? `$${v.toFixed(4)}` : num(v, locale));
  const max = Math.max(1e-9, ...daily.map(value));
  const tabs: { key: DailyMetric; label: string }[] = [
    { key: "runs", label: m.runs },
    { key: "tokens", label: m.tokens },
    { key: "cost", label: m.cost },
  ];
  return (
    <Panel
      title={m.perDay}
      aside={
        <div className="flex gap-1 rounded-full bg-stone p-0.5 text-xs">
          {tabs.map((tab) => (
            <button key={tab.key} type="button" onClick={() => setMetric(tab.key)} className={clsx("relative isolate rounded-full px-2.5 py-1 font-medium", metric === tab.key ? "text-slate" : "text-muted")}>
              {metric === tab.key && <motion.span layoutId="daily-tab" className="absolute inset-0 -z-10 rounded-full bg-white shadow-[var(--shadow-card)]" />}
              {tab.label}
            </button>
          ))}
        </div>
      }
    >
      {daily.length < 2 ? (
        <p className="flex h-48 items-center justify-center rounded-[var(--radius-md)] bg-linen px-4 text-center text-sm text-muted">{m.perDayFew}</p>
      ) : (
        <div className="flex h-48 items-end justify-center gap-2">
        {daily.map((d, i) => (
          <div key={d.day} className="flex h-full max-w-16 flex-1 flex-col items-center gap-1.5">
            <span className="text-[0.65rem] tabular-nums text-muted">
              <SwapNumber value={label(value(d))} />
            </span>
            <div className="relative w-full flex-1 overflow-hidden rounded-[var(--radius-sm)] bg-stone/70">
              <GrowBar key={metric} value={value(d) / max} delay={0.05 + i * 0.04} className={clsx("rounded-[var(--radius-sm)]", i === daily.length - 1 ? "bg-lime" : "bg-evergreen/85")} />
            </div>
            <span className="text-[0.65rem] text-muted">{dayMonth(d.day, locale)}</span>
          </div>
        ))}
        </div>
      )}
    </Panel>
  );
}
