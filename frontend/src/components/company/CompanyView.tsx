"use client";

import clsx from "clsx";
import { motion } from "motion/react";
import { ArrowUpRight } from "lucide-react";
import { AskPanel } from "@/components/AskPanel";
import { EASE_FELIX, GrowBar, Stagger, StaggerItem } from "@/components/motion";
import { TickerBadge } from "@/components/shell/TickerBadge";
import { Timeline } from "@/components/Timeline";
import { useI18n } from "@/i18n/client";
import type { ArticleRow, CompanyDetail, TimelinePoint, ToneLabel } from "@/lib/api";
import { fmt, num, relTime, signed } from "@/lib/format";

const TONE_PILL: Record<string, string> = { positive: "bg-pos-soft text-pos", negative: "bg-neg-soft text-neg", neutral: "bg-stone text-slate", mixed: "bg-lychee/60 text-slate" };

function toneOf(avg: number | null): ToneLabel {
  if (avg === null) return "neutral";
  return avg >= 0.05 ? "positive" : avg <= -0.05 ? "negative" : "neutral";
}

export function CompanyView({ ticker, company, timeline, articles }: { ticker: string; company: CompanyDetail; timeline: TimelinePoint[]; articles: ArticleRow[] }) {
  const { t, locale } = useI18n();
  const c = t.company;
  const total = company.positive + company.neutral + company.negative || 1;
  const maxTopic = Math.max(1, ...company.topics.map((x) => x.articles));
  const tone = toneOf(company.avg_tone);
  // The router understands the digest phrasing in both languages; the answer follows the UI (lang param).
  const question = fmt(c.question, { ticker });

  return (
    <Stagger className="space-y-5" step={0.06}>
      <StaggerItem className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <TickerBadge ticker={company.tickers[0]} />
          <div>
            <h1 className="font-display text-3xl font-bold md:text-4xl">{company.name}</h1>
            <p className="text-sm text-muted">
              {company.tickers.join(" · ")} · {company.sector}
            </p>
          </div>
        </div>
        <span className={clsx("rounded-full px-3 py-1 text-sm font-semibold", TONE_PILL[tone])}>
          {t.tone[tone]} {company.avg_tone !== null && signed(company.avg_tone, locale)}
        </span>
      </StaggerItem>

      <StaggerItem>
        <section>
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-lg font-bold">{c.digest}</h2>
            <span className="text-xs text-muted">{c.digestHint}</span>
          </div>
          <AskPanel initialQuestion={question} autoRun />
        </section>
      </StaggerItem>

      <div className="grid gap-3 lg:grid-cols-3">
        <StaggerItem className="lg:col-span-2">
          <section className="h-full rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <h2 className="font-display text-base font-bold">{c.last30}</h2>
            <p className="mb-3 text-xs text-muted">{c.last30Hint}</p>
            <Timeline data={timeline} />
          </section>
        </StaggerItem>
        <StaggerItem>
          <section className="h-full space-y-4 rounded-[var(--radius-lg)] border border-lime/60 bg-soft-lime/30 p-5">
            <div>
              <div className="text-xs font-medium text-slate-70">{c.articles30}</div>
              <div className="mt-1 font-display text-4xl font-bold">{num(company.articles, locale)}</div>
              <div className="text-xs text-slate-70">{fmt(c.latest, { when: relTime(company.last_article_at, locale) })}</div>
            </div>
            <div className="flex h-2.5 overflow-hidden rounded-full bg-white/70">
              {(["positive", "neutral", "negative"] as const).map((k, i) => (
                <motion.span
                  key={k}
                  className={k === "positive" ? "bg-cactus" : k === "neutral" ? "bg-concrete" : "bg-papaya"}
                  initial={{ width: 0 }}
                  animate={{ width: `${(company[k] / total) * 100}%` }}
                  transition={{ delay: 0.3 + i * 0.1, duration: 0.7, ease: EASE_FELIX }}
                />
              ))}
            </div>
            <div>
              <div className="mb-2 text-xs font-semibold text-slate-70">{c.topics}</div>
              <ul className="space-y-2">
                {company.topics.map((tp, i) => (
                  <li key={tp.topic} className="text-sm">
                    <div className="flex justify-between">
                      <span>{t.topics[tp.topic as keyof typeof t.topics] ?? tp.topic}</span>
                      <span className="tabular-nums text-slate-70">{tp.articles}</span>
                    </div>
                    <div className="relative mt-1 h-1.5 overflow-hidden rounded-full bg-white/70">
                      <GrowBar value={tp.articles / maxTopic} direction="horizontal" className="rounded-full bg-evergreen" delay={0.3 + i * 0.05} />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </section>
        </StaggerItem>
      </div>

      <StaggerItem>
        <section className="rounded-[var(--radius-lg)] border border-line bg-white shadow-[var(--shadow-card)]">
          <div className="flex items-baseline justify-between px-5 pt-5">
            <h2 className="font-display text-base font-bold">{c.articles}</h2>
            <span className="text-xs text-muted">{fmt(c.recent, { n: articles.length })}</span>
          </div>
          <ul className="mt-3 divide-y divide-line">
            {articles.map((a) => (
              <li key={a.article_id} className="group px-5 py-4 transition-colors hover:bg-linen">
                {a.link ? (
                  <a href={a.link} target="_blank" rel="noreferrer" className="inline-flex items-start gap-1 font-medium text-slate hover:underline">
                    {a.title}
                    <ArrowUpRight size={14} className="mt-1 shrink-0 opacity-0 transition-opacity group-hover:opacity-100" />
                  </a>
                ) : (
                  <span className="font-medium">{a.title}</span>
                )}
                {a.description && <p className="mt-1 line-clamp-2 text-sm text-muted">{a.description}</p>}
                <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-muted">
                  <span>{a.source_name}</span>
                  <span>· {relTime(a.pub_date, locale)}</span>
                  <span className={clsx("rounded-full px-1.5 py-0.5 font-medium", TONE_PILL[a.tone_label] ?? TONE_PILL.neutral)}>
                    {t.tone[a.tone_label as ToneLabel] ?? a.tone_label} {signed(a.tone_score, locale)}
                  </span>
                  {a.topics.map((tp) => (
                    <span key={tp} className="rounded-full bg-stone px-1.5 py-0.5">
                      {t.topics[tp as keyof typeof t.topics] ?? tp}
                    </span>
                  ))}
                </div>
              </li>
            ))}
            {!articles.length && <li className="px-5 py-6 text-sm text-muted">{c.none}</li>}
          </ul>
        </section>
      </StaggerItem>
    </Stagger>
  );
}
