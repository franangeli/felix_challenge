"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import clsx from "clsx";
import { Check, Loader2, Send } from "lucide-react";
import { askStream, timeAgo, TOPIC_NAMES, type AskResponse } from "@/lib/api";
import { Card, ToneBadge, TopicChip } from "@/components/ui";

const STEPS = [
  { node: "router", label: "Understanding the question" },
  { node: "retrieve", label: "Retrieving stored articles" },
  { node: "summarize", label: "Summarizing" },
  { node: "verify_citations", label: "Checking citations" },
];

export function AskPanel({ initialQuestion = "", autoRun = false, examples = [] }: { initialQuestion?: string; autoRun?: boolean; examples?: string[] }) {
  const [question, setQuestion] = useState(initialQuestion);
  const [done, setDone] = useState<string[]>([]);
  const [result, setResult] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const run = useCallback(async (q: string) => {
    if (!q.trim()) return;
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setRunning(true);
    setDone([]);
    setResult(null);
    setError(null);
    try {
      for await (const ev of askStream(q, ctrl.signal)) {
        if (ev.event === "node") setDone((d) => [...d, ev.node]);
        else if (ev.event === "result") setResult(ev.data);
        else setError(`The agent failed (${ev.message}). Check the LLM settings with \`make doctor\`.`);
      }
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
    } finally {
      setRunning(false);
    }
  }, []);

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
          placeholder="What has the news said about AMZN?"
          className="flex-1 rounded-lg border border-line bg-surface px-4 py-2.5 outline-none focus:border-accent"
        />
        <button disabled={running} className="inline-flex items-center gap-2 rounded-lg bg-accent px-4 py-2.5 font-semibold text-white disabled:opacity-60">
          {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          Ask
        </button>
      </form>

      {examples.length > 0 && !result && !running && (
        <div className="flex flex-wrap gap-2">
          {examples.map((ex) => (
            <button key={ex} onClick={() => { setQuestion(ex); run(ex); }} className="rounded-full border border-line bg-surface px-3 py-1 text-xs text-muted hover:border-accent hover:text-accent">
              {ex}
            </button>
          ))}
        </div>
      )}

      {(running || done.length > 0) && !result && (
        <Card className="space-y-2">
          {STEPS.map((s) => {
            const ok = done.includes(s.node);
            const active = running && !ok && STEPS.find((x) => !done.includes(x.node))?.node === s.node;
            return (
              <div key={s.node} className={clsx("flex items-center gap-2 text-sm", ok ? "text-ink" : "text-muted")}>
                {ok ? <Check className="h-4 w-4 text-pos" /> : active ? <Loader2 className="h-4 w-4 animate-spin text-accent" /> : <span className="h-4 w-4" />}
                {s.label}
              </div>
            );
          })}
        </Card>
      )}

      {error && <Card className="border-neg text-neg">{error}</Card>}
      {result && <Answer r={result} />}
    </div>
  );
}

function Answer({ r }: { r: AskResponse }) {
  const byTopic = r.bullets.reduce<Record<string, AskResponse["bullets"]>>((acc, b) => {
    (acc[b.topic] ??= []).push(b);
    return acc;
  }, {});
  return (
    <div className="space-y-4">
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          {r.tone && <ToneBadge label={r.tone.label} score={r.tone.score} />}
          <span>{r.route === "company_digest" ? "Company digest" : r.route === "out_of_scope" ? "Out of scope" : "Free question"}</span>
          <span>· last {r.period_days} day(s)</span>
          <span>· {r.provider === "none" ? "extractive summary (no LLM key)" : `${r.provider} / ${r.model}`}</span>
        </div>
        <p className="text-lg leading-relaxed">{r.answer}</p>
        {Object.entries(byTopic).map(([topic, items]) => (
          <div key={topic}>
            <div className="mb-1 text-xs font-bold uppercase tracking-wider text-accent">{TOPIC_NAMES[topic] ?? topic}</div>
            <ul className="space-y-1.5">
              {items.map((b, i) => (
                <li key={i} className="leading-relaxed">
                  {b.text}{" "}
                  {b.citations.map((c) => (
                    <a key={c} href={`#ref-${c}`} className="ml-0.5 rounded bg-accent-soft px-1 text-xs font-semibold text-accent">{c}</a>
                  ))}
                </li>
              ))}
            </ul>
          </div>
        ))}
        {r.tone_rationale && <p className="text-sm text-muted">{r.tone_rationale}</p>}
        {r.warnings.map((w) => (
          <p key={w} className="rounded-md bg-accent-soft px-3 py-2 text-sm text-accent">{w}</p>
        ))}
      </Card>

      {r.citations.length > 0 && (
        <Card>
          <div className="mb-3 text-xs font-bold uppercase tracking-wider text-accent">Sources</div>
          <ol className="space-y-3">
            {r.citations.map((c) => (
              <li key={c.ref} id={`ref-${c.ref}`} className="flex gap-3">
                <span className="mt-0.5 h-6 min-w-6 rounded bg-accent-soft text-center text-xs font-semibold leading-6 text-accent">{c.ref}</span>
                <div className="space-y-1">
                  {c.link ? (
                    <a href={c.link} target="_blank" rel="noreferrer" className="font-semibold hover:text-accent">{c.title}</a>
                  ) : (
                    <span className="font-semibold">{c.title}</span>
                  )}
                  <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                    <span>{c.source_name ?? "unknown source"}</span>
                    <span>· {timeAgo(c.pub_date)}</span>
                    <span>· {c.company}</span>
                    <ToneBadge label={c.tone_label} />
                    {c.topics.map((t) => <TopicChip key={t} topic={t} />)}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
