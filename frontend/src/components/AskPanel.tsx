"use client";

import clsx from "clsx";
import Link from "next/link";
import { AnimatePresence, motion } from "motion/react";
import { ArrowUpRight, Check, Loader2, Send, Workflow } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { EASE_FELIX, Skeleton } from "@/components/motion";
import { TickerBadge } from "@/components/shell/TickerBadge";
import { useI18n } from "@/i18n/client";
import { askStream, type AskResponse, type ToneLabel } from "@/lib/api";
import { fmt, num, relTime, signed } from "@/lib/format";

const STEPS = ["router", "retrieve", "summarize", "verify_citations"] as const;
const TONE_PILL: Record<string, string> = {
  positive: "bg-pos-soft text-pos",
  negative: "bg-neg-soft text-neg",
  neutral: "bg-stone text-slate",
  mixed: "bg-lychee/60 text-slate",
};
const COMPANY_TICKER: Record<string, string> = {
  Nvidia: "NVDA",
  Amazon: "AMZN",
  Walmart: "WMT",
  Alphabet: "GOOGL",
  "Eli Lilly": "LLY",
  ExxonMobil: "XOM",
  "Berkshire Hathaway": "BRK.B",
  "GE Aerospace": "GE",
  "NextEra Energy": "NEE",
  Welltower: "WELL",
  Linde: "LIN",
};

export function AskPanel({ initialQuestion = "", autoRun = false, showExamples = false }: { initialQuestion?: string; autoRun?: boolean; showExamples?: boolean }) {
  const { t, locale } = useI18n();
  const a = t.ask;
  const [question, setQuestion] = useState(initialQuestion);
  const [done, setDone] = useState<string[]>([]);
  const [result, setResult] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const run = useCallback(
    async (q: string) => {
      if (!q.trim()) return;
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setRunning(true);
      setDone([]);
      setResult(null);
      setError(null);
      try {
        for await (const ev of askStream(q, ctrl.signal, locale)) {
          if (ev.event === "node") setDone((d) => [...d, ev.node]);
          else if (ev.event === "result") setResult(ev.data);
          else setError(fmt(a.failed, { message: ev.message }));
        }
      } catch (e) {
        if ((e as Error).name !== "AbortError") setError((e as Error).message);
      } finally {
        if (abortRef.current === ctrl) setRunning(false);
      }
    },
    [locale, a.failed],
  );

  // Auto-run (company digest) and re-run when the language changes, so the digest follows the UI locale.
  useEffect(() => {
    if (autoRun && initialQuestion) run(initialQuestion);
    return () => abortRef.current?.abort();
  }, [autoRun, initialQuestion, run]);

  return (
    <div className="space-y-4">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(question);
        }}
        className="flex gap-2"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={a.placeholder}
          className="h-12 min-w-0 flex-1 rounded-full border border-line bg-white px-5 text-sm shadow-[var(--shadow-card)] outline-none transition-colors focus:border-evergreen"
        />
        <button
          disabled={running}
          className="inline-flex h-12 items-center gap-2 rounded-full bg-lime px-5 text-sm font-semibold text-slate shadow-[var(--shadow-card)] transition-transform duration-200 ease-[var(--ease-felix)] enabled:hover:-translate-y-0.5 disabled:opacity-60"
        >
          {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          <span className="hidden sm:inline">{a.button}</span>
        </button>
      </form>

      {showExamples && !result && !running && (
        <div className="flex flex-wrap gap-2">
          {a.examples.map((ex, i) => (
            <motion.button
              key={ex}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.05 * i, duration: 0.4, ease: EASE_FELIX }}
              onClick={() => {
                setQuestion(ex);
                run(ex);
              }}
              className="rounded-full border border-line bg-white px-3 py-1.5 text-xs text-muted transition-colors hover:border-evergreen hover:text-slate"
            >
              {ex}
            </motion.button>
          ))}
        </div>
      )}

      <AnimatePresence mode="wait">
        {(running || done.length > 0) && !result && !error && (
          <motion.div
            key="steps"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.35, ease: EASE_FELIX }}
            className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]"
          >
            <ol className="space-y-2.5">
              {STEPS.map((s) => {
                const ok = done.includes(s);
                const active = running && !ok && STEPS.find((x) => !done.includes(x)) === s;
                return (
                  <li key={s} className={clsx("flex items-center gap-2.5 text-sm transition-colors", ok ? "text-slate" : active ? "text-slate" : "text-slate-50")}>
                    <span className={clsx("flex h-5 w-5 items-center justify-center rounded-full", ok ? "bg-cactus text-white" : active ? "bg-lime" : "bg-stone")}>
                      {ok ? <Check className="h-3 w-3" /> : active ? <Loader2 className="h-3 w-3 animate-spin" /> : null}
                    </span>
                    {a.steps[s]}
                  </li>
                );
              })}
            </ol>
            <div className="mt-4 space-y-2">
              <Skeleton className="h-4 w-11/12" />
              <Skeleton className="h-4 w-4/5" />
              <Skeleton className="h-4 w-2/3" />
            </div>
          </motion.div>
        )}
        {error && (
          <motion.p key="error" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="rounded-[var(--radius-md)] bg-neg-soft px-4 py-3 text-sm text-neg">
            {error}
          </motion.p>
        )}
        {result && (
          <motion.div key={`answer-${result.run_id ?? result.question}`} initial={{ opacity: 0, y: 10, filter: "blur(6px)" }} animate={{ opacity: 1, y: 0, filter: "blur(0px)" }} transition={{ duration: 0.5, ease: EASE_FELIX }}>
            <Answer r={result} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** Citation numbers as the reader sees them: 1..n in order of first appearance (the agent's own
 *  numbers follow the retrieval order and skip, e.g. 1, 2, 12, 30; the trace keeps those). */
function renumber(r: AskResponse): AskResponse {
  const map = new Map<number, number>();
  for (const b of r.bullets) for (const c of b.citations) if (!map.has(c)) map.set(c, map.size + 1);
  for (const c of r.citations) if (!map.has(c.ref)) map.set(c.ref, map.size + 1);
  return {
    ...r,
    bullets: r.bullets.map((b) => ({ ...b, citations: b.citations.map((c) => map.get(c) ?? c) })),
    citations: r.citations.map((c) => ({ ...c, ref: map.get(c.ref) ?? c.ref })).sort((x, y) => x.ref - y.ref),
  };
}

function Confidence({ r }: { r: AskResponse }) {
  const { t, locale } = useI18n();
  const a = t.ask;
  const news = r.citations.filter((c) => !c.topics.includes("holdings"));
  const filingsCount = r.filings ?? 0;
  if (!news.length && !filingsCount) return null;
  const outlets = new Set(news.map((c) => c.source_name ?? "?")).size;
  const major = news.filter((c) => c.source_tier === "major").length;
  return (
    <p className="mt-4 flex flex-wrap gap-x-2 text-xs text-muted">
      {news.length > 0 && <span>{fmt(a.confidence, { sources: num(news.length, locale), outlets: num(outlets, locale), major: num(major, locale) })}</span>}
      {filingsCount > 0 && <span>· {fmt(a.filingsGrouped, { n: num(filingsCount, locale) })}</span>}
    </p>
  );
}

function Answer({ r: raw }: { r: AskResponse }) {
  const { t, locale } = useI18n();
  const a = t.ask;
  const r = renumber(raw);
  const byTopic = r.bullets.reduce<Record<string, AskResponse["bullets"]>>((acc, b) => {
    (acc[b.topic] ??= []).push(b);
    return acc;
  }, {});
  return (
    <div className="space-y-3">
      <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)] md:p-6">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          {r.tone && (
            <span className={clsx("rounded-full px-2 py-0.5 font-semibold", TONE_PILL[r.tone.label])}>
              {t.tone[r.tone.label as ToneLabel]} {signed(r.tone.score, locale)}
            </span>
          )}
          <span className="rounded-full bg-stone px-2 py-0.5 font-medium text-slate">{a.routes[r.route]}</span>
          {r.route !== "out_of_scope" && <span>{r.period_days === 1 ? a.lastDay : fmt(a.lastDays, { n: r.period_days })}</span>}
          <span>· {r.provider === "none" ? a.extractive : `${r.provider} / ${r.model}`}</span>
          {r.run_id && (
            <Link href={`/studio/runs/${r.run_id}`} className="ml-auto inline-flex items-center gap-1 font-medium text-evergreen hover:underline">
              <Workflow size={12} /> {a.trace}
            </Link>
          )}
        </div>
        <p className="mt-4 text-lg leading-relaxed text-slate">{r.answer}</p>
        <div className="mt-4 space-y-4">
          {Object.entries(byTopic).map(([topic, items], ti) => (
            <motion.div key={topic} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 + ti * 0.08, duration: 0.4, ease: EASE_FELIX }}>
              <div className="mb-1.5 text-[0.7rem] font-semibold uppercase tracking-[0.12em] text-evergreen">{t.topics[topic as keyof typeof t.topics] ?? topic}</div>
              <ul className="space-y-1.5">
                {items.map((b, i) => (
                  <li key={i} className="leading-relaxed text-slate">
                    {b.text}{" "}
                    {b.citations.map((c) => (
                      <a key={c} href={`#ref-${c}`} className="ml-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-light-sky px-1 text-[0.65rem] font-semibold text-evergreen hover:bg-sky">
                        {c}
                      </a>
                    ))}
                  </li>
                ))}
              </ul>
            </motion.div>
          ))}
        </div>
        {r.tone_rationale && <p className="mt-4 text-sm text-muted">{r.tone_rationale}</p>}
        <Confidence r={r} />
        {r.warnings.map((w) => (
          <p key={w} className="mt-3 rounded-[var(--radius-md)] bg-lychee/40 px-3 py-2 text-sm text-slate">
            {w}
          </p>
        ))}
      </section>

      {r.citations.length > 0 && (
        <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
          <h3 className="mb-3 font-display text-base font-bold">{a.sources}</h3>
          <ol className="space-y-3">
            {r.citations.map((c, i) => (
              <motion.li key={c.ref} id={`ref-${c.ref}`} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.2 + Math.min(i, 12) * 0.03, duration: 0.35, ease: EASE_FELIX }} className="flex gap-3">
                <span className="mt-0.5 flex h-6 min-w-6 items-center justify-center rounded-full bg-light-sky text-xs font-semibold text-evergreen">{c.ref}</span>
                {COMPANY_TICKER[c.company] && <TickerBadge ticker={COMPANY_TICKER[c.company]} size="sm" />}
                <div className="min-w-0 space-y-1">
                  {c.link ? (
                    <a href={c.link} target="_blank" rel="noreferrer" className="group inline-flex items-start gap-1 text-sm font-medium text-slate hover:underline">
                      {c.title}
                      <ArrowUpRight size={13} className="mt-0.5 shrink-0 opacity-0 transition-opacity group-hover:opacity-100" />
                    </a>
                  ) : (
                    <span className="text-sm font-medium">{c.title}</span>
                  )}
                  <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted">
                    <span>{c.source_name ?? a.unknownSource}</span>
                    {c.source_tier && a.tiers[c.source_tier] && (
                      <span className={clsx("rounded-full px-1.5 py-0.5 font-medium", c.source_tier === "major" ? "bg-light-sky text-evergreen" : c.source_tier === "own" ? "bg-stone text-slate" : "bg-lychee/50 text-slate")}>
                        {a.tiers[c.source_tier]}
                      </span>
                    )}
                    <span>· {relTime(c.pub_date, locale)}</span>
                    <span className={clsx("rounded-full px-1.5 py-0.5 font-medium", TONE_PILL[c.tone_label] ?? TONE_PILL.neutral)}>{t.tone[c.tone_label as ToneLabel] ?? c.tone_label}</span>
                    {c.topics.slice(0, 2).map((tp) => (
                      <span key={tp} className="rounded-full bg-stone px-1.5 py-0.5">
                        {t.topics[tp as keyof typeof t.topics] ?? tp}
                      </span>
                    ))}
                  </div>
                </div>
              </motion.li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}
