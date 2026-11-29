"use client";

import clsx from "clsx";
import { GrowBar } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import type { TimelinePoint } from "@/lib/api";
import { dayMonth, daysLabel, fmt, num, signed } from "@/lib/format";

const FULL_HISTORY_DAYS = 7;

/** Articles per day stacked by tone. One axis only: tone shows as color, its average in the tooltip.
 *  With less than a week of history the bars stay narrow and a note says collection is recent. */
export function Timeline({ data }: { data: TimelinePoint[] }) {
  const { t, locale } = useI18n();
  const c = t.company;
  if (!data.length) return <p className="text-sm text-muted">{c.noTimeline}</p>;
  const days = data.map((d) => ({ ...d, day: d.day.slice(0, 10) }));
  const max = Math.max(1, ...days.map((d) => d.articles));
  const young = days.length < FULL_HISTORY_DAYS;
  return (
    <div>
      <div className={clsx("flex h-44 items-end gap-1.5", young && "justify-start")}>
        {days.map((d, i) => {
          const news = d.positive + d.neutral + d.negative;
          const tip = [
            `${dayMonth(d.day, locale)} · ${num(d.articles, locale)} ${t.common.articles}`,
            `${t.tone.positive} ${d.positive} · ${t.tone.neutral} ${d.neutral} · ${t.tone.negative} ${d.negative}`,
            d.avg_tone !== null ? `${t.overview.avgTone} ${signed(d.avg_tone, locale)}` : "",
            d.filings ? fmt(c.filingsDay, { n: d.filings }) : "",
          ]
            .filter(Boolean)
            .join("\n");
          return (
            <div key={d.day} title={tip} className={clsx("flex h-full flex-col items-center gap-1", young ? "w-12" : "min-w-2 flex-1")}>
              <span className="text-[0.6rem] tabular-nums text-muted">{num(d.articles, locale)}</span>
              <div className="relative w-full flex-1 overflow-hidden rounded-[var(--radius-sm)] bg-stone/60">
                <GrowBar value={d.articles / max} delay={0.1 + i * 0.03} className="flex flex-col-reverse overflow-hidden rounded-[var(--radius-sm)]">
                  <span className="bg-cactus" style={{ height: `${(d.positive / Math.max(1, d.articles)) * 100}%` }} />
                  <span className="bg-concrete" style={{ height: `${(d.neutral / Math.max(1, d.articles)) * 100}%` }} />
                  <span className="bg-papaya" style={{ height: `${(d.negative / Math.max(1, d.articles)) * 100}%` }} />
                  <span className="bg-white/70" style={{ height: `${((d.articles - news) / Math.max(1, d.articles)) * 100}%` }} />
                </GrowBar>
              </div>
              <span className="text-[0.6rem] text-muted">{dayMonth(d.day, locale)}</span>
            </div>
          );
        })}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
        {(["positive", "neutral", "negative"] as const).map((k) => (
          <span key={k} className="inline-flex items-center gap-1.5">
            <span className={clsx("h-2 w-2 rounded-full", k === "positive" ? "bg-cactus" : k === "neutral" ? "bg-concrete" : "bg-papaya")} />
            {t.tone[k]}
          </span>
        ))}
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full border border-concrete bg-white" />
          {t.topics.holdings}
        </span>
      </div>
      {young && <p className="mt-3 text-xs text-muted">{fmt(c.collecting, { date: dayMonth(days[0].day, locale), days: daysLabel(days.length, locale) })}</p>}
    </div>
  );
}
