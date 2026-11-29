"use client";

import clsx from "clsx";
import Link from "next/link";
import { AnimatePresence, motion } from "motion/react";
import { ArrowLeft, Check, Copy, RotateCcw } from "lucide-react";
import { useMemo, useState } from "react";
import { EASE_FELIX, Stagger, StaggerItem } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import { fmt, num, relTime } from "@/lib/format";
import { ROUTE_STYLE, STATUS_DOT, type RunRow } from "./RunsTable";

const NODES = ["router", "retrieve", "summarize", "verify_citations"] as const;
type NodeName = (typeof NODES)[number];

export interface Span {
  seq: number;
  node: NodeName;
  attempt: number;
  started_at: string;
  offset_ms: number;
  duration_ms: number;
  status: "ok" | "error";
  input: Record<string, unknown>;
  output: Record<string, unknown>;
  prompt: string | null;
  raw_response: string | null;
  input_tokens: number | null;
  output_tokens: number | null;
  model: string | null;
  error: string | null;
}

export interface RunDetailData extends RunRow {
  answer: { answer?: string; bullets?: { text: string; citations: number[] }[] } | null;
  error: string | null;
  spans: Span[];
}

const NODE_COLOR: Record<NodeName, string> = {
  router: "bg-blueberry",
  retrieve: "bg-brand",
  summarize: "bg-lime",
  verify_citations: "bg-cactus",
};

export function RunDetail({ run }: { run: RunDetailData }) {
  const { t, locale } = useI18n();
  const d = t.studio.detail;
  // Open on the node that explains the run: the failing one, the gate for out-of-scope, else the LLM call.
  const [selected, setSelected] = useState<number>(() => {
    const focus = run.spans.find((s) => s.status === "error") ?? run.spans.find((s) => s.node === (run.route === "out_of_scope" ? "retrieve" : "summarize"));
    return focus?.seq ?? run.spans[0]?.seq ?? 0;
  });
  const span = run.spans.find((s) => s.seq === selected) ?? null;
  const byNode = useMemo(() => {
    const m = new Map<NodeName, Span[]>();
    for (const s of run.spans) m.set(s.node, [...(m.get(s.node) ?? []), s]);
    return m;
  }, [run.spans]);
  const retries = (byNode.get("summarize")?.length ?? 1) - 1;
  const f = t.studio.filters;
  const routeLabel = run.route === "company_digest" ? f.digest : run.route === "free_question" ? f.free : run.route === "out_of_scope" ? f.outOfScope : f.errors;

  return (
    <Stagger className="space-y-5" step={0.06}>
      <StaggerItem>
        <Link href="/studio" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-slate">
          <ArrowLeft size={14} /> {d.back}
        </Link>
        <h1 className="mt-3 font-display text-2xl font-bold md:text-3xl">{run.question}</h1>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted">
          <span className={clsx("h-2 w-2 rounded-full", STATUS_DOT[run.status])} />
          <span className={clsx("rounded-full px-2 py-0.5 font-semibold", ROUTE_STYLE[run.route ?? "out_of_scope"])}>{routeLabel}</span>
          <Chip>{num(run.total_ms / 1000, locale, 2)} s</Chip>
          {run.input_tokens !== null && <Chip>{num((run.input_tokens ?? 0) + (run.output_tokens ?? 0), locale)} tokens</Chip>}
          {run.cost_usd !== null && <Chip>${Number(run.cost_usd).toFixed(4)}</Chip>}
          {run.model && <Chip>{run.model}</Chip>}
          {run.prompt_version && <Chip>{run.prompt_version}</Chip>}
          {run.params_version && <Chip>{run.params_version}</Chip>}
          <Chip>
            {run.citations} {d.citations}
          </Chip>
          <span>{relTime(run.created_at, locale)}</span>
        </div>
        {run.error && <p className="mt-3 rounded-[var(--radius-md)] bg-neg-soft px-3 py-2 font-mono text-xs text-neg">{run.error}</p>}
      </StaggerItem>

      <StaggerItem>
        <Panel title={d.graph}>
          <NodeGraph byNode={byNode} retries={retries} selected={span?.node ?? null} onSelect={(n) => setSelected(byNode.get(n)?.at(-1)?.seq ?? selected)} />
        </Panel>
      </StaggerItem>

      <div className="grid gap-3 lg:grid-cols-5">
        <StaggerItem className="lg:col-span-2">
          <Panel title={d.waterfall}>
            <Waterfall spans={run.spans} total={run.total_ms} selected={selected} onSelect={setSelected} />
          </Panel>
        </StaggerItem>
        <StaggerItem className="min-w-0 lg:col-span-3">
          <Panel title={span ? `${d.inspector} · ${d.nodes[span.node]}${span.attempt > 1 ? ` · ${fmt(d.attempt, { n: span.attempt })}` : ""}` : d.inspector}>
            <AnimatePresence mode="wait">
              {span && (
                <motion.div key={span.seq} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.25, ease: EASE_FELIX }}>
                  <Inspector span={span} />
                </motion.div>
              )}
            </AnimatePresence>
          </Panel>
        </StaggerItem>
      </div>

      {run.answer?.answer && (
        <StaggerItem>
          <Panel title={d.answer}>
            <p className="text-sm text-slate">{run.answer.answer}</p>
            {!!run.answer.bullets?.length && (
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-70">
                {run.answer.bullets.map((b, i) => (
                  <li key={i}>
                    {b.text} <span className="text-xs text-muted">[{b.citations.join(", ")}]</span>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </StaggerItem>
      )}
    </Stagger>
  );
}

function Chip({ children }: { children: React.ReactNode }) {
  return <span className="rounded-full bg-stone px-2 py-0.5 font-medium tabular-nums text-slate">{children}</span>;
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="h-full rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
      <h2 className="mb-4 font-display text-base font-bold">{title}</h2>
      {children}
    </section>
  );
}

function NodeGraph({
  byNode,
  retries,
  selected,
  onSelect,
}: {
  byNode: Map<NodeName, Span[]>;
  retries: number;
  selected: NodeName | null;
  onSelect: (n: NodeName) => void;
}) {
  const { t, locale } = useI18n();
  const d = t.studio.detail;
  return (
    <div className="relative">
      <div className="grid grid-cols-1 gap-3 md:grid-cols-4 md:gap-6">
        {NODES.map((n, i) => {
          const spans = byNode.get(n) ?? [];
          const ran = spans.length > 0;
          const failed = spans.some((s) => s.status === "error");
          const ms = spans.reduce((a, s) => a + s.duration_ms, 0);
          return (
            <div key={n} className="relative">
              {i > 0 && (
                <motion.span
                  aria-hidden
                  className="absolute -left-6 top-1/2 hidden h-0.5 w-6 origin-left bg-slate/25 md:block"
                  initial={{ scaleX: 0 }}
                  animate={{ scaleX: 1 }}
                  transition={{ delay: 0.15 + i * 0.12, duration: 0.4, ease: EASE_FELIX }}
                />
              )}
              <motion.button
                type="button"
                disabled={!ran}
                onClick={() => onSelect(n)}
                initial={{ opacity: 0, scale: 0.94 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.1 + i * 0.12, duration: 0.45, ease: EASE_FELIX }}
                className={clsx(
                  "relative w-full rounded-[var(--radius-md)] border-2 p-4 text-left transition-colors",
                  !ran && "border-dashed border-line bg-linen opacity-60",
                  ran && !failed && (selected === n ? "border-slate bg-white shadow-[var(--shadow-soft)]" : "border-line bg-white hover:border-slate/40"),
                  failed && "border-papaya bg-neg-soft",
                )}
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-2">
                    <span className={clsx("h-2.5 w-2.5 rounded-full", ran ? (failed ? "bg-papaya" : NODE_COLOR[n]) : "bg-concrete")} />
                    <span className="font-display text-sm font-bold">{d.nodes[n]}</span>
                  </span>
                  <span className="text-xs tabular-nums text-muted">{ran ? `${num(ms, locale)} ms` : d.notRun}</span>
                </span>
                <span className="mt-1.5 block text-xs text-muted">{d.nodeHint[n]}</span>
                {spans.length > 1 && (
                  <span className="absolute -top-2.5 right-3 rounded-full bg-lychee px-2 py-0.5 text-[0.6rem] font-semibold text-slate">×{spans.length}</span>
                )}
              </motion.button>
            </div>
          );
        })}
      </div>
      {retries > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.8 }}
          className="mt-3 flex items-center justify-end gap-1.5 text-xs font-medium text-mango md:mr-[12.5%]"
        >
          <RotateCcw size={13} /> {d.nodes.verify_citations} → {d.nodes.summarize}: {retries} {d.retry}
        </motion.div>
      )}
    </div>
  );
}

function Waterfall({ spans, total, selected, onSelect }: { spans: Span[]; total: number; selected: number; onSelect: (seq: number) => void }) {
  const { t, locale } = useI18n();
  const scale = Math.max(1, total, ...spans.map((s) => s.offset_ms + s.duration_ms));
  return (
    <ul className="space-y-1.5">
      {spans.map((s, i) => (
        <li key={s.seq}>
          <button
            type="button"
            onClick={() => onSelect(s.seq)}
            className={clsx("grid w-full grid-cols-[7.5rem_1fr_4rem] items-center gap-2 rounded-[var(--radius-sm)] px-2 py-1.5 text-left text-xs", selected === s.seq ? "bg-stone" : "hover:bg-linen")}
          >
            <span className="truncate font-medium text-slate">
              {t.studio.detail.nodes[s.node]}
              {s.attempt > 1 && <span className="text-muted"> #{s.attempt}</span>}
            </span>
            <span className="relative h-3 rounded-full bg-stone/60">
              <motion.span
                className={clsx("absolute inset-y-0 rounded-full", s.status === "error" ? "bg-papaya" : NODE_COLOR[s.node])}
                style={{ left: `${(s.offset_ms / scale) * 100}%` }}
                initial={{ width: 0 }}
                animate={{ width: `max(4px, ${(s.duration_ms / scale) * 100}%)` }}
                transition={{ delay: 0.2 + i * 0.06, duration: 0.6, ease: EASE_FELIX }}
              />
            </span>
            <span className="text-right tabular-nums text-muted">{num(s.duration_ms, locale)} ms</span>
          </button>
        </li>
      ))}
    </ul>
  );
}

function Inspector({ span }: { span: Span }) {
  const { t, locale } = useI18n();
  const d = t.studio.detail;
  const out = span.output as Record<string, unknown>;
  return (
    <div className="space-y-4 text-sm">
      {span.error && <Block title={d.error} tone="error">{span.error}</Block>}

      {span.node === "retrieve" && <RetrieveView out={out} />}

      {span.node === "summarize" && (
        <>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Metric label={d.model} value={span.model ?? "—"} />
            <Metric label={d.tokensIn} value={span.input_tokens !== null ? num(span.input_tokens, locale) : "—"} />
            <Metric label={d.tokensOut} value={span.output_tokens !== null ? num(span.output_tokens, locale) : "—"} />
            <Metric label={d.latency} value={`${num(span.duration_ms, locale)} ms`} />
          </div>
          {span.prompt ? <CodeBlock title={d.prompt} text={span.prompt} /> : <p className="text-xs text-muted">{d.noPrompt}</p>}
          {span.raw_response && <CodeBlock title={d.response} text={span.raw_response} />}
        </>
      )}

      {span.node !== "retrieve" && (
        <div className="grid gap-3 md:grid-cols-2">
          <CodeBlock title={d.input} text={JSON.stringify(span.input, null, 2)} compact />
          <CodeBlock title={d.output} text={JSON.stringify(span.output, null, 2)} compact />
        </div>
      )}
    </div>
  );
}

interface ArticleView {
  ref: number;
  company: string;
  title: string | null;
  source: string | null;
  similarity: number | null;
  tone: string;
}

function RetrieveView({ out }: { out: Record<string, unknown> }) {
  const { t, locale } = useI18n();
  const d = t.studio.detail;
  const articles = (out.articles as ArticleView[] | undefined) ?? [];
  const best = out.best_similarity as number | null;
  const min = out.relevance_min as number;
  const gate = out.gate as string;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2 text-xs">
        <Chip>{String(out.mode)}</Chip>
        <Chip>{String(out.articles_found)} articles</Chip>
        {out.days !== undefined && out.days !== null && <Chip>{String(out.days)} d</Chip>}
      </div>
      {gate !== "n/a" && best !== null && (
        <div className={clsx("rounded-[var(--radius-md)] p-3", gate === "blocked" ? "bg-neg-soft" : "bg-pos-soft")}>
          <div className="text-xs font-semibold text-slate">{d.gate}</div>
          <div className="relative mt-2 h-2 rounded-full bg-white/80">
            <span className={clsx("absolute inset-y-0 left-0 rounded-full", gate === "blocked" ? "bg-papaya" : "bg-cactus")} style={{ width: `${best * 100}%` }} />
            <span className="absolute -top-1 h-4 w-0.5 bg-slate" style={{ left: `${min * 100}%` }} title={`threshold ${min}`} />
          </div>
          <p className="mt-2 text-xs text-slate-70">{fmt(gate === "blocked" ? d.gateBlocked : d.gatePassed, { best: num(best, locale, 3), min: num(min, locale, 2) })}</p>
        </div>
      )}
      <ul className="max-h-80 divide-y divide-line overflow-y-auto rounded-[var(--radius-md)] border border-line">
        {articles.map((a) => (
          <li key={`${a.ref}-${a.title}`} className="grid grid-cols-[2rem_1fr_5rem] items-center gap-2 px-3 py-2 text-xs">
            <span className="font-semibold text-muted">[{a.ref}]</span>
            <span className="min-w-0">
              <span className="block truncate text-slate">{a.title}</span>
              <span className="text-muted">
                {a.company} · {a.source}
              </span>
            </span>
            {a.similarity !== null ? (
              <span className="flex items-center gap-1.5">
                <span className="relative h-1.5 flex-1 rounded-full bg-stone">
                  <span className="absolute inset-y-0 left-0 rounded-full bg-evergreen" style={{ width: `${a.similarity * 100}%` }} />
                </span>
                <span className="tabular-nums text-muted">{num(a.similarity, locale, 2)}</span>
              </span>
            ) : (
              <span className="text-right text-muted">{a.tone}</span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-[var(--radius-md)] bg-linen px-3 py-2">
      <div className="text-[0.65rem] uppercase tracking-wide text-muted">{label}</div>
      <div className="truncate font-semibold tabular-nums text-slate">{value}</div>
    </div>
  );
}

function Block({ title, children, tone }: { title: string; children: React.ReactNode; tone?: "error" }) {
  return (
    <div className={clsx("rounded-[var(--radius-md)] p-3 font-mono text-xs", tone === "error" ? "bg-neg-soft text-neg" : "bg-linen")}>
      <div className="mb-1 font-sans font-semibold">{title}</div>
      {children}
    </div>
  );
}

/** JSON re-indented with integral numbers as integers (Gemini returns citations as 4.0); other text as-is. */
function readable(text: string): string {
  const trimmed = text.trim();
  if (!trimmed.startsWith("{") && !trimmed.startsWith("[")) return text;
  try {
    return JSON.stringify(JSON.parse(trimmed), null, 2);
  } catch {
    return text;
  }
}

function CodeBlock({ title, text: raw, compact }: { title: string; text: string; compact?: boolean }) {
  const { t } = useI18n();
  const [copied, setCopied] = useState(false);
  const text = readable(raw);
  return (
    <div className="min-w-0">
      <div className="mb-1.5 flex items-center justify-between">
        <span className="text-xs font-semibold text-slate-70">{title}</span>
        <button
          type="button"
          onClick={() => {
            navigator.clipboard?.writeText(text).then(() => {
              setCopied(true);
              setTimeout(() => setCopied(false), 1200);
            });
          }}
          className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs text-muted hover:bg-stone hover:text-slate"
        >
          {copied ? <Check size={12} /> : <Copy size={12} />} {copied ? t.studio.detail.copied : t.studio.detail.copy}
        </button>
      </div>
      <pre className={clsx("overflow-auto whitespace-pre-wrap break-words rounded-[var(--radius-md)] bg-slate p-3 font-mono text-[0.7rem] leading-relaxed text-linen/90", compact ? "max-h-56" : "max-h-96")}>
        {text}
      </pre>
    </div>
  );
}
