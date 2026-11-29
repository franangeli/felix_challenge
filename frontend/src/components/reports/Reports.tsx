"use client";

import clsx from "clsx";
import { AnimatePresence, motion } from "motion/react";
import { Download } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { EASE_FELIX, GrowBar, Stagger, StaggerItem, SwapNumber } from "@/components/motion";
import { TickerBadge } from "@/components/shell/TickerBadge";
import { useI18n } from "@/i18n/client";
import { dayMonth, daysLabel, fmt, num, signed } from "@/lib/format";

const MIN_DAYS_FOR_CHART = 7;

type Metric = "articles" | "tone" | "credits";
type Group = "day" | "company" | "topic";

interface Row {
  key: string;
  label: string;
  value: number | null;
  n: number;
}

export interface ReportData {
  metric: Metric;
  group: Group;
  days: number;
  rows: Row[];
  total: number | null;
  highest: { key: string; label: string; value: number | null } | null;
}

const TICKER_BY_SLUG: Record<string, string> = {
  nvidia: "NVDA",
  amazon: "AMZN",
  walmart: "WMT",
  alphabet: "GOOGL",
  eli_lilly: "LLY",
  exxon: "XOM",
  berkshire: "BRK.B",
  ge_aerospace: "GE",
  nextera: "NEE",
  welltower: "WELL",
  linde: "LIN",
};

export function Reports({ initial }: { initial: ReportData }) {
  const { t, locale } = useI18n();
  const r = t.reports;
  const [data, setData] = useState(initial);
  const [sel, setSel] = useState<{ metric: Metric; group: Group }>({ metric: initial.metric, group: initial.group });
  const [loading, setLoading] = useState(false);
  const first = useRef(true);

  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const ctrl = new AbortController();
    const qs = new URLSearchParams({ metric: sel.metric, group: sel.group, days: "30" });
    window.history.replaceState(null, "", `/reports?metric=${sel.metric}&group=${sel.group}`);
    setLoading(true);
    fetch(`/api/reports?${qs}`, { signal: ctrl.signal })
      .then((res) => res.json())
      .then((d: ReportData) => setData(d))
      .catch(() => {})
      .finally(() => setLoading(false));
    return () => ctrl.abort();
  }, [sel]);

  const label = (row: Row) =>
    data.group === "day" ? dayMonth(row.key, locale) : data.group === "topic" ? (t.topics[row.key as keyof typeof t.topics] ?? row.label) : row.label;
  const fmtValue = (v: number | null) => (v === null ? "—" : data.metric === "tone" ? signed(v, locale) : num(v, locale));
  const isTone = data.metric === "tone";
  const max = Math.max(1e-9, ...data.rows.map((x) => Math.abs(x.value ?? 0)));
  const sum = data.rows.reduce((s, x) => s + (x.value ?? 0), 0);
  // A by-day chart with a handful of bars says less than the table: show the table and say why.
  const fewDays = data.group === "day" && data.rows.length > 0 && data.rows.length < MIN_DAYS_FOR_CHART;

  function exportCsv() {
    const head = ["key", "label", data.metric, "articles"].join(",");
    const lines = data.rows.map((x) => [x.key, `"${label(x).replace(/"/g, '""')}"`, x.value ?? "", x.n].join(","));
    const blob = new Blob([[head, ...lines].join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `news-${data.metric}-by-${data.group}-${data.days}d.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  return (
    <Stagger className="space-y-5" step={0.06}>
      <StaggerItem className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-bold md:text-4xl">{r.title}</h1>
          <p className="mt-1 text-sm text-muted">{r.subtitle}</p>
        </div>
        <button type="button" onClick={exportCsv} disabled={!data.rows.length} className="inline-flex items-center gap-2 rounded-full border border-line bg-white px-4 py-2 text-sm font-medium hover:bg-stone disabled:opacity-40">
          <Download size={15} /> {r.export}
        </button>
      </StaggerItem>

      <StaggerItem>
        <section className={clsx("rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)] transition-opacity", loading && "opacity-70")}>
          <div className="flex flex-wrap items-center gap-2">
            <Tabs
              value={sel.metric}
              options={(["articles", "tone", "credits"] as Metric[]).map((m) => ({ key: m, label: r.metrics[m] }))}
              onChange={(m) => setSel((s) => ({ metric: m, group: m === "credits" && s.group === "topic" ? "day" : s.group }))}
              id="metric"
            />
            <Tabs
              value={sel.group}
              options={(["day", "company", "topic"] as Group[]).map((g) => ({ key: g, label: r.groups[g], disabled: sel.metric === "credits" && g === "topic" }))}
              onChange={(g) => setSel((s) => ({ ...s, group: g }))}
              id="group"
            />
            <span className="ml-auto text-xs text-muted">{fmt(r.period, { n: data.days })}</span>
          </div>

          <div className="mt-5 flex flex-wrap gap-8">
            <div>
              <div className="text-xs text-muted">{isTone ? r.average : r.total}</div>
              <div className="font-display text-4xl font-bold tracking-tight">
                <SwapNumber value={fmtValue(data.total)} />
              </div>
            </div>
            {data.highest && (
              <div>
                <div className="text-xs text-muted">{r.highest}</div>
                <div className="font-display text-xl font-bold">
                  <SwapNumber value={data.group === "day" ? dayMonth(data.highest.key, locale) : label({ ...data.highest, n: 0 })} />
                </div>
                <div className="text-xs tabular-nums text-muted">{fmtValue(data.highest.value)}</div>
              </div>
            )}
          </div>

          {data.rows.length === 0 ? (
            <p className="mt-6 text-sm text-muted">{r.empty}</p>
          ) : fewDays ? (
            <p className="mt-6 rounded-[var(--radius-md)] bg-linen px-4 py-3 text-sm text-slate-70">{fmt(r.fewDays, { days: daysLabel(data.rows.length, locale) })}</p>
          ) : (
            <div className="mt-6 overflow-x-auto pb-1">
              <div className="flex h-56 min-w-full items-end gap-1.5" style={{ width: data.rows.length > 16 ? `${data.rows.length * 2.25}rem` : undefined }}>
                {data.rows.map((x, i) => {
                  const v = x.value ?? 0;
                  const top = data.highest?.key === x.key;
                  return (
                    <div key={`${data.metric}-${data.group}-${x.key}`} className="group flex h-full min-w-7 flex-1 flex-col items-center gap-1" title={`${label(x)} · ${fmtValue(x.value)}`}>
                      <span className="text-[0.6rem] tabular-nums text-muted opacity-0 transition-opacity group-hover:opacity-100">{fmtValue(x.value)}</span>
                      <div className="relative w-full flex-1 overflow-hidden rounded-[var(--radius-sm)] bg-stone/70">
                        <GrowBar
                          key={`${data.metric}-${data.group}`}
                          value={Math.abs(v) / max}
                          delay={i * 0.025}
                          className={clsx("rounded-[var(--radius-sm)]", top ? "bg-lime ring-1 ring-inset ring-slate/15" : isTone ? (v >= 0 ? "bg-cactus" : "bg-papaya") : "bg-evergreen/85")}
                        />
                      </div>
                      <span className="max-w-full truncate text-[0.6rem] text-muted">
                        {data.group === "company" && TICKER_BY_SLUG[x.key] ? TICKER_BY_SLUG[x.key] : data.group === "day" ? dayMonth(x.key, locale) : label(x).split(" ")[0]}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </section>
      </StaggerItem>

      {data.rows.length > 0 && (
        <StaggerItem>
          <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <h2 className="mb-3 font-display text-base font-bold">{r.numbers}</h2>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left text-[0.65rem] uppercase tracking-wider text-slate-50">
                  <th className="py-2 font-semibold">{r.groups[data.group]}</th>
                  <th className="py-2 text-right font-semibold">{r.metrics[data.metric]}</th>
                  {!isTone && <th className="hidden py-2 text-right font-semibold sm:table-cell">{r.share}</th>}
                  {isTone && <th className="py-2 text-right font-semibold">{r.articlesCol}</th>}
                </tr>
              </thead>
              <tbody>
                <AnimatePresence initial={false}>
                  {data.rows.map((x) => (
                    <motion.tr
                      key={`${data.metric}-${data.group}-${x.key}`}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      transition={{ duration: 0.3, ease: EASE_FELIX }}
                      className="border-b border-line last:border-0"
                    >
                      <td className="py-2">
                        <span className="flex items-center gap-2">
                          {data.group === "company" && TICKER_BY_SLUG[x.key] && <TickerBadge ticker={TICKER_BY_SLUG[x.key]} size="sm" />}
                          {label(x)}
                        </span>
                      </td>
                      <td className={clsx("py-2 text-right font-semibold tabular-nums", isTone && (x.value ?? 0) >= 0.05 && "text-pos", isTone && (x.value ?? 0) <= -0.05 && "text-neg")}>{fmtValue(x.value)}</td>
                      {!isTone && <td className="hidden py-2 text-right tabular-nums text-muted sm:table-cell">{sum ? `${num(((x.value ?? 0) / sum) * 100, locale, 1)}%` : "—"}</td>}
                      {isTone && <td className="py-2 text-right tabular-nums text-muted">{num(x.n, locale)}</td>}
                    </motion.tr>
                  ))}
                </AnimatePresence>
              </tbody>
            </table>
          </section>
        </StaggerItem>
      )}
    </Stagger>
  );
}

function Tabs<K extends string>({ value, options, onChange, id }: { value: K; options: { key: K; label: string; disabled?: boolean }[]; onChange: (k: K) => void; id: string }) {
  return (
    <div className="flex gap-1 overflow-x-auto rounded-full bg-stone p-1 text-sm">
      {options.map((o) => (
        <button
          key={o.key}
          type="button"
          disabled={o.disabled}
          onClick={() => onChange(o.key)}
          className={clsx("relative isolate whitespace-nowrap rounded-full px-3.5 py-1.5 font-medium disabled:opacity-35", value === o.key ? "text-slate" : "text-muted hover:text-slate")}
        >
          {value === o.key && <motion.span layoutId={`tab-${id}`} className="absolute inset-0 -z-10 rounded-full bg-white shadow-[var(--shadow-card)]" />}
          {o.label}
        </button>
      ))}
    </div>
  );
}
