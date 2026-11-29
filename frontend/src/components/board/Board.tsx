"use client";

import clsx from "clsx";
import { AnimatePresence, LayoutGroup, motion } from "motion/react";
import { ExternalLink, EyeOff } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { EASE_FELIX } from "@/components/motion";
import { TickerBadge } from "@/components/shell/TickerBadge";
import { useI18n } from "@/i18n/client";
import type { ToneLabel } from "@/lib/api";
import { fmt, relTime } from "@/lib/format";

interface BoardArticle {
  article_id: string;
  company_slug: string;
  ticker: string | null;
  title: string | null;
  link: string | null;
  source_name: string | null;
  pub_date: string | null;
  tone_label: ToneLabel | null;
  topics: string[];
}

export interface BoardData {
  group: "tone" | "topic";
  days: number;
  company: string | null;
  filings: boolean;
  filings_hidden: number;
  per_column: number;
  articles: number;
  total: number;
  columns: { key: string; count: number; articles: BoardArticle[] }[];
}

const TONE_HEAD: Record<string, string> = { positive: "bg-cactus", neutral: "bg-concrete", negative: "bg-papaya" };
const TOPIC_HEAD = ["bg-blueberry", "bg-brand", "bg-lime", "bg-mango", "bg-papaya", "bg-cactus", "bg-sky", "bg-lychee", "bg-concrete"];

export function Board({ initial, tickers }: { initial: BoardData; tickers: string[] }) {
  const { t, locale } = useI18n();
  const b = t.board;
  const [data, setData] = useState(initial);
  const [filters, setFilters] = useState({ company: initial.company ?? "", days: initial.days, group: initial.group, filings: initial.filings, perColumn: initial.per_column });
  const [loading, setLoading] = useState(false);
  const first = useRef(true);

  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    const ctrl = new AbortController();
    const qs = new URLSearchParams({ days: String(filters.days), group: filters.group, filings: String(filters.filings), ...(filters.company ? { company: filters.company } : {}) });
    window.history.replaceState(null, "", `/board?${qs}`);
    qs.set("per_column", String(filters.perColumn));
    setLoading(true);
    fetch(`/api/articles?${qs}`, { signal: ctrl.signal })
      .then((r) => r.json())
      .then((d: BoardData) => setData(d))
      .catch(() => {})
      .finally(() => setLoading(false));
    return () => ctrl.abort();
  }, [filters]);

  const label = (key: string) => (data.group === "tone" ? t.tone[key as ToneLabel] : (t.topics[key as keyof typeof t.topics] ?? key));
  const head = (key: string, i: number) => (data.group === "tone" ? TONE_HEAD[key] : TOPIC_HEAD[i % TOPIC_HEAD.length]);

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-bold md:text-4xl">{b.title}</h1>
          <p className="mt-1 text-sm text-muted">
            {b.subtitle} · {fmt(b.total, { n: data.total, articles: data.articles })}
          </p>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
            {data.filings ? (
              <button type="button" onClick={() => setFilters((f) => ({ ...f, filings: false }))} className="inline-flex items-center gap-1 font-medium text-evergreen hover:underline">
                <EyeOff size={12} /> {b.hideFilings}
              </button>
            ) : data.filings_hidden > 0 ? (
              <>
                <span>{fmt(b.filingsHidden, { n: data.filings_hidden })}</span>
                <button type="button" onClick={() => setFilters((f) => ({ ...f, filings: true }))} className="font-medium text-evergreen hover:underline">
                  {b.showFilings}
                </button>
              </>
            ) : null}
          </p>
        </div>
        <div className="flex gap-1 rounded-full bg-stone p-1 text-sm">
          {(["tone", "topic"] as const).map((g) => (
            <button key={g} type="button" onClick={() => setFilters((f) => ({ ...f, group: g, perColumn: 30 }))} className={clsx("relative isolate rounded-full px-4 py-1.5 font-medium", filters.group === g ? "text-slate" : "text-muted")}>
              {filters.group === g && <motion.span layoutId="board-group" className="absolute inset-0 -z-10 rounded-full bg-white shadow-[var(--shadow-card)]" />}
              {g === "tone" ? b.byTone : b.byTopic}
            </button>
          ))}
        </div>
      </header>

      <div className="-mx-4 flex items-center gap-2 overflow-x-auto px-4 pb-1 md:mx-0 md:flex-wrap md:px-0">
        {(["1", "7", "30"] as const).map((d) => (
          <Pill key={d} active={filters.days === Number(d)} onClick={() => setFilters((f) => ({ ...f, days: Number(d), perColumn: 30 }))}>
            {b.period[d]}
          </Pill>
        ))}
        <span className="mx-1 h-5 w-px shrink-0 bg-line" />
        <Pill active={!filters.company} onClick={() => setFilters((f) => ({ ...f, company: "", perColumn: 30 }))}>
          {b.all}
        </Pill>
        {tickers.map((tk) => (
          <Pill key={tk} active={filters.company === tk} onClick={() => setFilters((f) => ({ ...f, company: tk, perColumn: 30 }))}>
            {tk}
          </Pill>
        ))}
      </div>

      <LayoutGroup>
        <div className={clsx("-mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto px-4 pb-4 transition-opacity md:mx-0 md:px-0", loading && "opacity-60")}>
          {data.columns.map((col, ci) => (
            <motion.section
              key={`${data.group}-${col.key}`}
              layout
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: EASE_FELIX, delay: ci * 0.06 }}
              className={clsx("flex max-h-[70dvh] w-[85vw] shrink-0 snap-start flex-col rounded-[var(--radius-lg)] border border-line bg-stone/50 sm:w-80", data.group === "tone" && "md:w-auto md:flex-1")}
            >
              <header className="flex items-center justify-between px-4 pb-2 pt-4">
                <span className="flex items-center gap-2 text-sm font-semibold">
                  <span className={clsx("h-2.5 w-2.5 rounded-full", head(col.key, ci))} />
                  {label(col.key)}
                </span>
                <motion.span key={col.count} initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="rounded-full bg-white px-2 py-0.5 text-xs font-semibold tabular-nums">
                  {col.count}
                </motion.span>
              </header>
              <div className="flex-1 space-y-2 overflow-y-auto px-3 pb-3">
                <AnimatePresence mode="popLayout" initial={false}>
                  {col.articles.map((a, i) => (
                    <motion.article
                      key={`${col.key}-${a.article_id}-${a.company_slug}`}
                      layout
                      initial={{ opacity: 0, y: 10, scale: 0.98 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.96 }}
                      transition={{ duration: 0.35, ease: EASE_FELIX, delay: Math.min(i, 10) * 0.03 }}
                      className="group rounded-[var(--radius-md)] border border-line bg-white p-3 shadow-[var(--shadow-card)] transition-shadow hover:shadow-[var(--shadow-soft)]"
                    >
                      <div className="flex items-start gap-2.5">
                        {a.ticker && <TickerBadge ticker={a.ticker} size="sm" />}
                        <a href={a.link ?? "#"} target="_blank" rel="noreferrer" className="line-clamp-3 flex-1 text-sm font-medium leading-snug text-slate hover:underline">
                          {a.title}
                        </a>
                        <ExternalLink size={13} className="mt-0.5 shrink-0 text-muted opacity-0 transition-opacity group-hover:opacity-100" aria-label={b.open} />
                      </div>
                      <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[0.65rem] text-muted">
                        <span className="truncate">{a.source_name}</span>
                        <span>·</span>
                        <span>{relTime(a.pub_date, locale)}</span>
                        {data.group === "topic" ? (
                          <span className={clsx("ml-auto h-2 w-2 rounded-full", TONE_HEAD[a.tone_label ?? "neutral"])} title={t.tone[(a.tone_label ?? "neutral") as ToneLabel]} />
                        ) : (
                          a.topics.slice(0, 2).map((tp) => (
                            <span key={tp} className="rounded-full bg-stone px-1.5 py-0.5 text-slate-70">
                              {t.topics[tp as keyof typeof t.topics] ?? tp}
                            </span>
                          ))
                        )}
                      </div>
                    </motion.article>
                  ))}
                </AnimatePresence>
                {col.articles.length === 0 && <p className="px-1 py-6 text-center text-xs text-muted">{b.empty}</p>}
                {col.count > col.articles.length && (
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => setFilters((f) => ({ ...f, perColumn: Math.min(200, f.perColumn + 30) }))}
                    className="w-full rounded-[var(--radius-md)] border border-dashed border-concrete bg-white/60 py-2 text-xs font-medium text-slate hover:bg-white disabled:opacity-50"
                  >
                    {b.more} · {col.articles.length}/{col.count}
                  </button>
                )}
              </div>
            </motion.section>
          ))}
        </div>
      </LayoutGroup>
    </div>
  );
}

function Pill({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={clsx("shrink-0 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors", active ? "border-slate bg-slate text-linen" : "border-line bg-white text-muted hover:text-slate")}
    >
      {children}
    </button>
  );
}
