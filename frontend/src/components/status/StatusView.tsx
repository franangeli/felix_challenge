"use client";

import clsx from "clsx";
import { GrowBar, Stagger, StaggerItem, SwapNumber } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import type { Status } from "@/lib/api";
import { fmt, num, relTime } from "@/lib/format";

const RUN_STATUS: Record<string, string> = {
  success: "bg-pos-soft text-pos",
  partial: "bg-lychee/60 text-slate",
  failed: "bg-neg-soft text-neg",
  skipped: "bg-stone text-muted",
  running: "bg-light-sky text-evergreen",
};

export function StatusView({ s }: { s: Status }) {
  const { t, locale } = useI18n();
  const p = t.statusPage;
  const used = s.credits.credits_today;
  const budget = s.credits.daily_budget;
  const layerNames = p.layerNames as Record<string, string>;

  return (
    <Stagger className="space-y-5" step={0.06}>
      <StaggerItem>
        <h1 className="font-display text-3xl font-bold md:text-4xl">{p.title}</h1>
      </StaggerItem>

      <StaggerItem>
        <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-base font-bold">{p.credits}</h2>
            <span className="text-xs text-muted">{p.creditsHint}</span>
          </div>
          <div className="relative mt-4 h-3 overflow-hidden rounded-full bg-stone">
            <GrowBar value={used / Math.max(1, budget)} direction="horizontal" className={clsx("rounded-full", used / budget > 0.85 ? "bg-papaya" : "bg-evergreen")} delay={0.2} />
          </div>
          <div className="mt-5 grid grid-cols-2 gap-4 md:grid-cols-4">
            <Stat label={p.used} value={`${num(used, locale)} / ${num(budget, locale)}`} />
            <Stat label={p.requests15} value={`${s.credits.requests_15m} / ${s.credits.max_requests_15m}`} />
            <Stat label={p.errors24} value={num(s.credits.errors_24h, locale)} hint={p.errorsHint} />
            <Stat label={p.schedule} value={`${s.schedule.poll_interval_minutes} min`} hint={fmt(p.pollsDay, { n: s.schedule.polls_per_day })} />
          </div>
          {!s.newsdata_key_configured && <p className="mt-4 rounded-[var(--radius-md)] bg-lychee/40 px-3 py-2 text-sm">{p.noKey}</p>}
        </section>
      </StaggerItem>

      <StaggerItem>
        <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-base font-bold">{p.layers}</h2>
            <span className="text-xs text-muted">{p.layersHint}</span>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
            {Object.entries(s.layers).map(([k, v]) => (
              <div key={k} className={clsx("rounded-[var(--radius-md)] p-3", k === "gold" ? "bg-soft-lime/50" : k.startsWith("pending") && v > 0 ? "bg-lychee/40" : "bg-linen")}>
                <div className="text-[0.65rem] font-medium uppercase tracking-wide text-slate-70">{layerNames[k] ?? k}</div>
                <div className="mt-1 font-display text-2xl font-bold">
                  <SwapNumber value={num(v as number, locale)} />
                </div>
              </div>
            ))}
          </div>
        </section>
      </StaggerItem>

      <div className="grid gap-3 lg:grid-cols-2">
        <StaggerItem>
          <section className="h-full rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex items-baseline justify-between">
              <h2 className="font-display text-base font-bold">{p.runs}</h2>
              <span className="text-xs text-muted">{p.runsHint}</span>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[0.65rem] uppercase tracking-wider text-slate-50">
                  <th className="py-1.5 font-semibold">{p.cols.started}</th>
                  <th className="font-semibold">{p.cols.status}</th>
                  <th className="text-right font-semibold">{p.cols.req}</th>
                  <th className="text-right font-semibold">{p.cols.credits}</th>
                  <th className="text-right font-semibold">{p.cols.new}</th>
                </tr>
              </thead>
              <tbody>
                {s.runs.map((r) => (
                  <tr key={r.run_id} className="border-t border-line" title={r.message ?? ""}>
                    <td className="py-2 text-muted">{relTime(r.started_at, locale)}</td>
                    <td>
                      <span className={clsx("rounded-full px-2 py-0.5 text-xs font-semibold", RUN_STATUS[r.status] ?? RUN_STATUS.skipped)}>{r.status}</span>
                    </td>
                    <td className="text-right tabular-nums">{r.requests}</td>
                    <td className="text-right tabular-nums">{r.credits}</td>
                    <td className="text-right tabular-nums">{r.new_articles}</td>
                  </tr>
                ))}
                {!s.runs.length && (
                  <tr>
                    <td colSpan={5} className="py-2 text-muted">
                      {p.noRuns}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>
        </StaggerItem>
        <StaggerItem>
          <section className="h-full rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex items-baseline justify-between">
              <h2 className="font-display text-base font-bold">{p.groups}</h2>
              <span className="text-xs text-muted">{p.groupsHint}</span>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[0.65rem] uppercase tracking-wider text-slate-50">
                  <th className="py-1.5 font-semibold">{p.cols.group}</th>
                  <th className="font-semibold">{p.cols.lastPolled}</th>
                  <th className="text-right font-semibold">{p.cols.yield}</th>
                  <th className="text-right font-semibold">{p.cols.polls}</th>
                </tr>
              </thead>
              <tbody>
                {s.query_groups.map((g) => (
                  <tr key={g.query_group} className="border-t border-line">
                    <td className="py-2 font-medium">{g.query_group}</td>
                    <td className="text-muted">{relTime(g.last_polled_at, locale)}</td>
                    <td className="text-right tabular-nums">{g.yield_ewma}</td>
                    <td className="text-right tabular-nums">{g.polls}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </StaggerItem>
      </div>
      <p className="text-xs text-muted">{fmt(p.footer, { provider: s.llm.provider, model: s.llm.model, when: relTime(s.generated_at, locale) })}</p>
    </Stagger>
  );
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div>
      <div className="text-[0.65rem] font-medium uppercase tracking-wide text-slate-70">{label}</div>
      <div className="mt-1 font-display text-2xl font-bold">
        <SwapNumber value={value} />
      </div>
      {hint && <div className="text-xs text-muted">{hint}</div>}
    </div>
  );
}
