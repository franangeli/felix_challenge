"use client";

import clsx from "clsx";
import Link from "next/link";
import { motion } from "motion/react";
import { ArrowDownRight, ArrowRight, ArrowUpRight, Sparkles } from "lucide-react";
import { EASE_FELIX, GrowBar, Stagger, StaggerItem, SwapNumber } from "@/components/motion";
import { TickerBadge } from "@/components/shell/TickerBadge";
import { en } from "@/i18n/en";
import { useI18n } from "@/i18n/client";
import type { Delta, Overview as OverviewData, ToneLabel } from "@/lib/api";
import { dayMonth, daysLabel, fmt, num, relTime, signed, weekday } from "@/lib/format";

type Tint = "lime" | "sky" | "stone" | "lychee";
const TINT: Record<Tint, string> = {
  lime: "bg-soft-lime/55 border-lime/60",
  sky: "bg-light-sky/70 border-sky/70",
  stone: "bg-stone/80 border-concrete/60",
  lychee: "bg-lychee/45 border-lychee/80",
};

const TONE_DOT: Record<string, string> = {
  positive: "bg-cactus",
  neutral: "bg-concrete",
  negative: "bg-papaya",
  mixed: "bg-mango",
};

export function Overview({ data, lastRunAt }: { data: OverviewData; lastRunAt: string | null }) {
  const { t, locale } = useI18n();
  const o = t.overview;
  const k = data.kpis;
  const firstDay = data.volume.days.find((d) => d.articles > 0)?.day;

  return (
    <Stagger className="space-y-5" step={0.06}>
      <StaggerItem className="flex flex-wrap items-end justify-between gap-4 pb-1">
        <div>
          <h1 className="relative inline-block font-display text-3xl font-bold text-slate md:text-4xl">
            {o.title}
            <motion.span
              className="absolute -bottom-1 left-0 h-1.5 rounded-full bg-lime"
              initial={{ width: 0 }}
              animate={{ width: "100%" }}
              transition={{ duration: 0.8, ease: EASE_FELIX, delay: 0.2 }}
            />
          </h1>
          <p className="mt-3 text-sm text-muted">
            {fmt(o.context, { articles: k.new_articles_24h.value ?? 0, companies: k.companies_7d.value ?? 0 })}
            {lastRunAt && <> · {fmt(o.lastRun, { when: relTime(lastRunAt, locale) })}</>}
          </p>
        </div>
      </StaggerItem>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi tint="lime" label={o.newArticles} hint={o.newArticlesHint} value={num(k.new_articles_24h.value ?? 0, locale)} delta={k.new_articles_24h} />
        <Kpi
          tint="sky"
          label={o.creditsLeft}
          hint={fmt(o.creditsHint, { used: k.credits_left.used, budget: k.credits_left.budget, reserve: k.credits_left.reserve, plan: k.credits_left.plan })}
          value={`${num(k.credits_left.value, locale)}`}
          progress={k.credits_left.value / Math.max(1, k.credits_left.budget)}
        />
        <Kpi
          tint="stone"
          label={o.avgTone}
          hint={o.avgToneHint}
          value={k.avg_tone_7d.value === null ? "—" : signed(k.avg_tone_7d.value, locale)}
          delta={k.avg_tone_7d}
          deltaDigits={2}
        />
        <Kpi tint="lychee" label={o.companies} hint={o.companiesHint} value={`${k.companies_7d.value ?? 0}/11`} delta={k.companies_7d} />
      </div>

      <div className="grid gap-3 lg:grid-cols-3">
        <StaggerItem className="lg:col-span-2">
          <Panel title={o.volume} hint={fmt(o.volumeHint, { n: data.volume.days.length })} aside={fmt(o.average, { n: num(data.volume.average, locale, 1) })}>
            <VolumeChart
              days={data.volume.days}
              average={data.volume.average}
              note={firstDay ? fmt(o.volumeSince, { days: daysLabel(data.volume.data_days, locale), date: dayMonth(firstDay, locale) }) : null}
            />
          </Panel>
        </StaggerItem>
        <StaggerItem>
          <Highlight data={data} />
        </StaggerItem>
      </div>

      <div className="grid gap-3 lg:grid-cols-3">
        <StaggerItem className="lg:col-span-2">
          <Panel title={o.toneByCompany} hint={o.toneByCompanyHint}>
            <ToneByCompany rows={data.tone_by_company} />
          </Panel>
        </StaggerItem>
        <StaggerItem>
          <Panel title={o.topics} hint={o.topicsHint}>
            <TopicMix topics={data.topics} />
            {data.filings_7d > 0 && <p className="mt-4 text-xs text-muted">{fmt(o.filingsNote, { n: num(data.filings_7d, locale) })}</p>}
          </Panel>
        </StaggerItem>
      </div>

      <StaggerItem>
        <Panel title={o.feed} hint={o.feedHint}>
          <ul className="divide-y divide-line">
            {data.today.map((a) => (
              <li key={`${a.article_id}-${a.company_slug}`} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                {a.ticker && <TickerBadge ticker={a.ticker} size="sm" />}
                <div className="min-w-0 flex-1">
                  <a href={a.link ?? "#"} target="_blank" rel="noreferrer" className="line-clamp-2 text-sm font-medium text-slate hover:underline">
                    {a.title}
                  </a>
                  <div className="mt-1 flex items-center gap-2 text-xs text-muted">
                    <span className={clsx("h-2 w-2 rounded-full", TONE_DOT[a.tone_label ?? "neutral"])} aria-hidden />
                    <span>{t.tone[(a.tone_label ?? "neutral") as ToneLabel]}</span>
                    <span>·</span>
                    <span className="truncate">{a.source_name}</span>
                    <span>·</span>
                    <span className="shrink-0">{relTime(a.pub_date, locale)}</span>
                  </div>
                </div>
              </li>
            ))}
            {!data.today.length && <p className="text-sm text-muted">{t.common.noData}</p>}
          </ul>
        </Panel>
      </StaggerItem>
    </Stagger>
  );
}

function Panel({ title, hint, aside, children }: { title: string; hint?: string; aside?: React.ReactNode; children: React.ReactNode }) {
  return (
    <section className="flex h-full flex-col rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
      <header className="mb-4 flex items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-base font-bold text-slate">{title}</h2>
          {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
        </div>
        {aside && <span className="shrink-0 rounded-full bg-stone px-2.5 py-1 text-xs font-medium text-slate">{aside}</span>}
      </header>
      <div className="flex-1">{children}</div>
    </section>
  );
}

function Kpi({
  tint,
  label,
  hint,
  value,
  delta,
  deltaDigits = 0,
  progress,
}: {
  tint: Tint;
  label: string;
  hint: string;
  value: string;
  delta?: Delta;
  deltaDigits?: number;
  progress?: number;
}) {
  const { locale, t } = useI18n();
  const change = delta?.change ?? null;
  const up = change !== null && change > 0;
  const down = change !== null && change < 0;
  return (
    <StaggerItem className={clsx("flex min-h-36 flex-col rounded-[var(--radius-lg)] border p-4 md:p-5", TINT[tint])}>
      <span className="text-xs font-medium text-slate-70">{label}</span>
      <span className="mt-2 font-display text-3xl font-bold tracking-tight text-slate md:text-4xl">
        <SwapNumber value={value} />
      </span>
      {progress !== undefined && (
        <span className="relative mt-3 block h-1.5 overflow-hidden rounded-full bg-white/70">
          <GrowBar value={progress} direction="horizontal" className="rounded-full bg-slate" delay={0.25} />
        </span>
      )}
      <span className="mt-auto flex flex-wrap items-center gap-x-2 gap-y-1 pt-3 text-xs text-slate-70">
        {delta && change === null && delta.previous === null && delta.value !== null && <span className="italic">{t.overview.noPrev}</span>}
        {change !== null && (
          <span
            title={t.overview.vsPrev}
            className={clsx(
              "inline-flex items-center gap-0.5 rounded-full px-1.5 py-0.5 font-semibold",
              up && "bg-white/80 text-pos",
              down && "bg-white/80 text-neg",
              !up && !down && "bg-white/60 text-slate-70",
            )}
          >
            {up ? <ArrowUpRight size={12} /> : down ? <ArrowDownRight size={12} /> : null}
            {delta?.pct !== null && delta?.pct !== undefined ? `${signed(delta.pct, locale, 0)}%` : signed(change, locale, deltaDigits)}
          </span>
        )}
        <span>{hint}</span>
      </span>
    </StaggerItem>
  );
}

function VolumeChart({ days, average, note }: { days: { day: string; articles: number }[]; average: number; note: string | null }) {
  const { locale, t } = useI18n();
  const max = Math.max(1, ...days.map((d) => d.articles), average);
  const last = days.length - 1;
  return (
    <div className="flex h-full flex-col">
      <div className="relative flex min-h-48 flex-1 items-end gap-1.5 md:min-h-56 md:gap-2">
        <motion.div
          className="pointer-events-none absolute inset-x-0 z-10 border-t-2 border-dashed border-slate/35"
          style={{ bottom: `${(average / max) * 100}%` }}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.9, duration: 0.4 }}
        />
        {days.map((d, i) => (
          <div key={d.day} className="group relative h-full flex-1 overflow-hidden rounded-[var(--radius-sm)] bg-stone/70" title={`${dayMonth(d.day, locale)} · ${d.articles}`}>
            <GrowBar
              value={d.articles / max}
              delay={0.15 + i * 0.035}
              className={clsx("rounded-[var(--radius-sm)]", i === last ? "bg-lime ring-1 ring-inset ring-slate/15" : "bg-evergreen/85 group-hover:bg-evergreen")}
            />
          </div>
        ))}
      </div>
      <div className="mt-2 flex gap-1.5 md:gap-2">
        {days.map((d, i) => (
          <span key={d.day} className={clsx("flex-1 truncate text-center text-[0.65rem] uppercase", i === last ? "font-semibold text-slate" : "text-muted")}>
            {i === last ? t.overview.today : weekday(d.day, locale)}
          </span>
        ))}
      </div>
      {note && <p className="mt-3 text-xs text-muted">{note}</p>}
    </div>
  );
}

function toneBar(avg: number | null): string {
  if (avg === null) return "bg-concrete";
  return avg >= 0.05 ? "bg-cactus" : avg <= -0.05 ? "bg-papaya" : "bg-concrete";
}

function TopicMix({ topics }: { topics: OverviewData["topics"] }) {
  const { t, locale } = useI18n();
  const max = Math.max(1, ...topics.map((x) => x.articles));
  if (!topics.length) return <p className="text-sm text-muted">{t.common.noData}</p>;
  return (
    <ul className="space-y-3">
      {topics.map((tp, i) => (
        <li key={tp.topic}>
          <Link href={`/board?group=topic&days=7`} className="group block">
            <span className="flex items-baseline justify-between gap-2 text-sm">
              <span className="truncate font-medium group-hover:underline">{t.topics[tp.topic as keyof typeof t.topics] ?? tp.topic}</span>
              <span className="shrink-0 text-xs tabular-nums text-muted">
                {num(tp.articles, locale)} · {tp.avg_tone === null ? "—" : signed(tp.avg_tone, locale)}
              </span>
            </span>
            <span className="relative mt-1.5 block h-2 overflow-hidden rounded-full bg-stone">
              <GrowBar value={tp.articles / max} direction="horizontal" className={clsx("rounded-full", toneBar(tp.avg_tone))} delay={0.3 + i * 0.05} />
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

function ToneByCompany({ rows }: { rows: OverviewData["tone_by_company"] }) {
  const { locale } = useI18n();
  const max = Math.max(1, ...rows.map((r) => r.articles));
  return (
    <ul className="space-y-3">
      {rows.map((r, i) => {
        const total = r.positive + r.neutral + r.negative || 1;
        return (
          <li key={r.slug}>
            <Link href={`/company/${encodeURIComponent(r.ticker)}`} className="group grid grid-cols-[auto_1fr_auto] items-center gap-3">
              <TickerBadge ticker={r.ticker} size="sm" />
              <span className="min-w-0">
                <span className="flex items-baseline justify-between gap-2 text-sm">
                  <span className="truncate font-medium group-hover:underline">{r.name}</span>
                  <span className="shrink-0 text-xs tabular-nums text-muted">{r.articles}</span>
                </span>
                <span className="relative mt-1.5 block h-2 overflow-hidden rounded-full bg-stone" style={{ width: `${Math.max(8, (r.articles / max) * 100)}%` }}>
                  <motion.span
                    className="absolute inset-0 flex"
                    initial={{ clipPath: "inset(0 100% 0 0)" }}
                    animate={{ clipPath: "inset(0 0% 0 0)" }}
                    transition={{ duration: 0.8, ease: EASE_FELIX, delay: 0.2 + i * 0.04 }}
                  >
                    <span className="bg-cactus" style={{ width: `${(r.positive / total) * 100}%` }} />
                    <span className="bg-concrete" style={{ width: `${(r.neutral / total) * 100}%` }} />
                    <span className="bg-papaya" style={{ width: `${(r.negative / total) * 100}%` }} />
                  </motion.span>
                </span>
              </span>
              <span
                className={clsx(
                  "w-14 rounded-full px-2 py-0.5 text-center text-xs font-semibold tabular-nums",
                  r.avg_tone === null ? "bg-stone text-muted" : r.avg_tone >= 0.05 ? "bg-pos-soft text-pos" : r.avg_tone <= -0.05 ? "bg-neg-soft text-neg" : "bg-stone text-slate",
                )}
              >
                {r.avg_tone === null ? "—" : signed(r.avg_tone, locale)}
              </span>
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

function Highlight({ data }: { data: OverviewData }) {
  const { t, locale } = useI18n();
  const h = data.highlight;
  if (!h) {
    return (
      <section className="flex h-full items-center rounded-[var(--radius-lg)] bg-slate p-6 text-sm text-linen/80">{t.overview.noHighlight}</section>
    );
  }
  const topic = t.topics[h.topic as keyof typeof t.topics] ?? h.topic;
  // The agent's router reads English questions; the answer language follows the UI locale (ticket 20).
  const question = fmt(en.overview.askQuestion, { ticker: h.ticker ?? h.company_name });
  return (
    <section className="relative flex h-full flex-col overflow-hidden rounded-[var(--radius-lg)] bg-slate p-6 text-linen shadow-[var(--shadow-soft)]">
      <motion.div
        aria-hidden
        className="pointer-events-none absolute -right-16 -top-16 h-48 w-48 rounded-full bg-brand/25 blur-3xl"
        animate={{ scale: [1, 1.15, 1], opacity: [0.6, 0.9, 0.6] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      />
      <span className="inline-flex items-center gap-1.5 text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-brand">
        <Sparkles size={12} /> {t.overview.highlight}
      </span>
      <div className="mt-4 flex items-center gap-3">
        {h.ticker && <TickerBadge ticker={h.ticker} />}
        <div>
          <div className="font-display text-xl font-bold leading-tight">{h.company_name}</div>
          <div className="text-xs text-linen/70">{topic}</div>
        </div>
      </div>
      <div className="mt-4 font-display text-5xl font-bold tracking-tight">{num(h.articles, locale)}</div>
      <p className="text-sm text-linen/75">{fmt(t.overview.highlightBody, { n: h.articles, topic: topic.toLowerCase(), hours: h.hours })}</p>
      <ul className="mt-4 space-y-2">
        {h.latest.map((a, i) => (
          <li key={i} className="line-clamp-2 border-l-2 border-brand/60 pl-3 text-xs text-linen/85">
            {a.title}
          </li>
        ))}
      </ul>
      <Link
        href={`/ask?q=${encodeURIComponent(question)}`}
        className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-full bg-lime px-4 py-3 text-sm font-semibold text-slate transition-transform duration-200 ease-[var(--ease-felix)] hover:-translate-y-0.5"
      >
        {t.overview.askAboutIt} <ArrowRight size={16} />
      </Link>
    </section>
  );
}
