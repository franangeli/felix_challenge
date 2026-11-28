"use client";

import clsx from "clsx";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "motion/react";
import { FlaskConical, History, Rocket, RotateCcw } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { EASE_FELIX, Skeleton, Stagger, StaggerItem } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import { lineDiff } from "@/lib/diff";
import { fmt, num, relTime } from "@/lib/format";

type Name = "summarize" | "agent";

interface Params {
  model: string | null;
  temperature: number;
  relevance_min: number;
  semantic_limit: number;
  digest_limit: number;
}

interface Version {
  name: Name;
  kind: "prompt" | "params";
  version: number;
  body: string | null;
  params: Params | null;
  note: string | null;
  author: string;
  created_at: string;
  active: boolean;
}

interface AuditEvent {
  at: string;
  name: Name;
  action: "seed" | "publish" | "rollback";
  from_version: number | null;
  to_version: number;
  note: string | null;
}

export interface ConfigData {
  versions: Version[];
  events: AuditEvent[];
  provider: string;
  default_model: string;
  models: string[];
  placeholders: string[];
}

interface TryAnswer {
  run_id: string;
  answer: string;
  bullets: unknown[];
  citations: unknown[];
  route: string;
  usage: { latency_ms: number; input_tokens: number | null; output_tokens: number | null }[];
}

interface TryResult {
  draft_hash: string;
  draft: TryAnswer;
  active: TryAnswer;
  forDraft: string;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`/api/studio${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `HTTP ${res.status}`);
  return data as T;
}

export function ConfigEditor({ data }: { data: ConfigData }) {
  const { t } = useI18n();
  const c = t.studio.cfg;
  const [name, setName] = useState<Name>("summarize");
  const versions = data.versions.filter((v) => v.name === name);
  const active = versions.find((v) => v.active)!;

  return (
    <div className="space-y-4">
      <div className="flex w-fit gap-1 rounded-full border border-line bg-white p-1 text-sm">
        {(["summarize", "agent"] as Name[]).map((n) => (
          <button
            key={n}
            type="button"
            onClick={() => setName(n)}
            className={clsx("relative isolate rounded-full px-4 py-1.5 font-medium", name === n ? "text-slate" : "text-muted hover:text-slate")}
          >
            {name === n && <motion.span layoutId="cfg-tab" className="absolute inset-0 -z-10 rounded-full bg-lime" />}
            {n === "summarize" ? c.prompt : c.params}
          </button>
        ))}
      </div>
      {/* Remount per config and per active version so the draft starts from what is live. */}
      <Workspace key={`${name}-${active.version}`} name={name} active={active} versions={versions} data={data} />
    </div>
  );
}

function Workspace({ name, active, versions, data }: { name: Name; active: Version; versions: Version[]; data: ConfigData }) {
  const { t, locale } = useI18n();
  const c = t.studio.cfg;
  const router = useRouter();
  const [body, setBody] = useState(active.body ?? "");
  const [params, setParams] = useState<Params>(active.params ?? { model: null, temperature: 0, relevance_min: 0.65, semantic_limit: 20, digest_limit: 40 });
  const [view, setView] = useState<"edit" | "diff">("edit");
  const [question, setQuestion] = useState("What has the news said about NVDA?");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState<"try" | "publish" | "rollback" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [trial, setTrial] = useState<TryResult | null>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);

  const draftKey = name === "summarize" ? body : JSON.stringify(params);
  const activeKey = name === "summarize" ? active.body ?? "" : JSON.stringify(active.params);
  const changed = draftKey !== activeKey;
  const canPublish = changed && trial?.forDraft === draftKey && trial.draft.route !== undefined && busy === null;
  const payload = name === "summarize" ? { body } : { params };

  async function runTry() {
    setBusy("try");
    setError(null);
    setNotice(null);
    try {
      const res = await post<Omit<TryResult, "forDraft">>(`/config/${name}/try`, { ...payload, question });
      setTrial({ ...res, forDraft: draftKey });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  async function runPublish() {
    if (!trial) return;
    setBusy("publish");
    setError(null);
    try {
      const res = await post<{ version: number }>(`/config/${name}/publish`, { ...payload, note: note || null, trial_run_id: trial.draft.run_id });
      setNotice(fmt(c.published, { v: res.version }));
      router.refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  async function runRollback(version: number) {
    setBusy("rollback");
    setError(null);
    try {
      await post(`/config/${name}/rollback`, { version, note: `rollback from v${active.version}` });
      setNotice(fmt(c.rolledBack, { v: version }));
      router.refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  }

  function insert(token: string) {
    const el = textarea.current;
    if (!el) return;
    const start = el.selectionStart ?? body.length;
    const next = `${body.slice(0, start)}{${token}}${body.slice(el.selectionEnd ?? start)}`;
    setBody(next);
    requestAnimationFrame(() => {
      el.focus();
      el.selectionStart = el.selectionEnd = start + token.length + 2;
    });
  }

  return (
    <Stagger className="grid gap-3 xl:grid-cols-[1fr_20rem]" step={0.05}>
      <div className="min-w-0 space-y-3">
        <StaggerItem>
          <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <span className="text-sm font-semibold">
                {name === "summarize" ? c.prompt : c.params} · v{active.version} <span className="text-muted">({c.active})</span>
              </span>
              <div className="flex gap-1 rounded-full bg-stone p-0.5 text-xs">
                {(["edit", "diff"] as const).map((v) => (
                  <button key={v} type="button" onClick={() => setView(v)} className={clsx("rounded-full px-3 py-1 font-medium", view === v ? "bg-white text-slate shadow-[var(--shadow-card)]" : "text-muted")}>
                    {v === "edit" ? c.edit : c.diff}
                  </button>
                ))}
              </div>
            </div>
            <AnimatePresence mode="wait">
              <motion.div key={view} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }}>
                {view === "diff" ? (
                  <DiffView before={activeKey} after={draftKey} name={name} />
                ) : name === "summarize" ? (
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center gap-1.5 text-xs">
                      <span className="text-muted">{c.placeholders}:</span>
                      {data.placeholders.map((p) => (
                        <button key={p} type="button" onClick={() => insert(p)} className="rounded-full bg-light-sky px-2 py-0.5 font-mono text-evergreen hover:bg-sky">
                          {`{${p}}`}
                        </button>
                      ))}
                    </div>
                    <textarea
                      ref={textarea}
                      value={body}
                      onChange={(e) => setBody(e.target.value)}
                      spellCheck={false}
                      rows={20}
                      className="w-full resize-y rounded-[var(--radius-md)] border border-line bg-slate p-4 font-mono text-xs leading-relaxed text-linen outline-none focus:border-evergreen"
                    />
                  </div>
                ) : (
                  <ParamsForm params={params} setParams={setParams} data={data} />
                )}
              </motion.div>
            </AnimatePresence>
          </section>
        </StaggerItem>

        <StaggerItem>
          <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="flex items-center gap-2">
              <FlaskConical size={16} className="text-evergreen" />
              <h2 className="font-display text-base font-bold">{c.tryIt}</h2>
            </div>
            <p className="mt-1 text-xs text-muted">{c.tryHint}</p>
            <form
              className="mt-3 flex flex-col gap-2 sm:flex-row"
              onSubmit={(e) => {
                e.preventDefault();
                runTry();
              }}
            >
              <input value={question} onChange={(e) => setQuestion(e.target.value)} aria-label={c.question} className="h-10 flex-1 rounded-full border border-line bg-linen px-4 text-sm outline-none focus:border-evergreen" />
              <button type="submit" disabled={busy !== null || !question.trim()} className="h-10 rounded-full bg-slate px-5 text-sm font-semibold text-lime disabled:opacity-50">
                {busy === "try" ? c.running : c.tryIt}
              </button>
            </form>
            {!changed && <p className="mt-2 text-xs text-muted">{c.noChanges}</p>}
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {busy === "try" ? (
                <>
                  <Skeleton className="h-40 rounded-[var(--radius-md)]" />
                  <Skeleton className="h-40 rounded-[var(--radius-md)]" />
                </>
              ) : (
                trial && (
                  <>
                    <AnswerCard title={c.draft} a={trial.draft} highlight />
                    <AnswerCard title={`${c.activeAnswer} · v${active.version}`} a={trial.active} />
                  </>
                )
              )}
            </div>
          </section>
        </StaggerItem>

        <StaggerItem>
          <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="flex flex-col gap-2 sm:flex-row">
              <input value={note} onChange={(e) => setNote(e.target.value)} placeholder={c.note} className="h-10 flex-1 rounded-full border border-line bg-linen px-4 text-sm outline-none focus:border-evergreen" />
              <button
                type="button"
                onClick={runPublish}
                disabled={!canPublish}
                className="inline-flex h-10 items-center justify-center gap-2 rounded-full bg-lime px-5 text-sm font-semibold text-slate transition-transform duration-200 ease-[var(--ease-felix)] enabled:hover:-translate-y-0.5 disabled:opacity-40"
              >
                <Rocket size={15} /> {c.publish}
              </button>
            </div>
            <p className="mt-2 text-xs text-muted">{c.publishHint}</p>
            <AnimatePresence>
              {(error || notice) && (
                <motion.p
                  initial={{ opacity: 0, y: -4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.25, ease: EASE_FELIX }}
                  className={clsx("mt-3 rounded-[var(--radius-md)] px-3 py-2 text-sm", error ? "bg-neg-soft text-neg" : "bg-pos-soft text-pos")}
                  role="status"
                >
                  {error ?? notice}
                </motion.p>
              )}
            </AnimatePresence>
          </section>
        </StaggerItem>
      </div>

      <StaggerItem className="space-y-3">
        <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
          <div className="mb-3 flex items-center gap-2">
            <History size={16} className="text-evergreen" />
            <h2 className="font-display text-base font-bold">{c.history}</h2>
          </div>
          <ul className="space-y-2">
            {versions.map((v) => (
              <li key={v.version} className={clsx("rounded-[var(--radius-md)] border p-3", v.active ? "border-lime bg-soft-lime/25" : "border-line")}>
                <div className="flex items-center justify-between gap-2 text-sm">
                  <span className="font-semibold">
                    v{v.version}
                    {v.active && <span className="ml-1.5 rounded-full bg-lime px-1.5 py-0.5 text-[0.6rem] font-semibold">{c.active}</span>}
                  </span>
                  <span className="text-xs text-muted">{relTime(v.created_at, locale)}</span>
                </div>
                {v.note && <p className="mt-1 text-xs text-slate-70">{v.note}</p>}
                <div className="mt-2 flex gap-2 text-xs">
                  <button
                    type="button"
                    onClick={() => (name === "summarize" ? setBody(v.body ?? "") : v.params && setParams(v.params))}
                    className="rounded-full border border-line px-2 py-0.5 text-muted hover:text-slate"
                  >
                    {c.load}
                  </button>
                  {!v.active && (
                    <button type="button" disabled={busy !== null} onClick={() => runRollback(v.version)} className="inline-flex items-center gap-1 rounded-full border border-line px-2 py-0.5 text-muted hover:text-slate">
                      <RotateCcw size={11} /> {c.rollback}
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
        <section className="rounded-[var(--radius-lg)] border border-line bg-white p-5 shadow-[var(--shadow-card)]">
          <h2 className="mb-3 font-display text-base font-bold">{c.audit}</h2>
          <ul className="space-y-2 text-xs">
            {data.events.map((e, i) => (
              <li key={i} className="flex gap-2">
                <span className={clsx("mt-1 h-1.5 w-1.5 shrink-0 rounded-full", e.action === "publish" ? "bg-cactus" : e.action === "rollback" ? "bg-mango" : "bg-concrete")} />
                <span>
                  <span className="font-medium text-slate">
                    {e.name} · {e.action === "publish" ? c.publishAction : e.action === "rollback" ? c.rollbackAction : c.seed} {e.from_version ? `v${e.from_version} → ` : ""}v{e.to_version}
                  </span>
                  {e.note && <span className="text-muted"> — {e.note}</span>}
                  <span className="block text-muted">{relTime(e.at, locale)}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      </StaggerItem>
    </Stagger>
  );
}

function ParamsForm({ params, setParams, data }: { params: Params; setParams: (p: Params) => void; data: ConfigData }) {
  const { t, locale } = useI18n();
  const c = t.studio.cfg;
  const set = <K extends keyof Params>(k: K, v: Params[K]) => setParams({ ...params, [k]: v });
  return (
    <div className="grid gap-5 md:grid-cols-2">
      <label className="block text-sm">
        <span className="text-xs font-semibold text-slate-70">{c.model}</span>
        <select value={params.model ?? ""} onChange={(e) => set("model", e.target.value || null)} className="mt-1.5 h-10 w-full rounded-full border border-line bg-linen px-4 text-sm outline-none">
          <option value="">{fmt(c.defaultModel, { m: data.default_model })}</option>
          {data.models.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </label>
      <Slider label={c.temperature} value={params.temperature} min={0} max={1} step={0.05} onChange={(v) => set("temperature", v)} display={num(params.temperature, locale, 2)} />
      <div className="md:col-span-2">
        <Slider label={c.relevanceMin} value={params.relevance_min} min={0.4} max={0.9} step={0.01} onChange={(v) => set("relevance_min", v)} display={num(params.relevance_min, locale, 2)} />
        <p className="mt-1 text-xs text-muted">{c.relevanceHint}</p>
      </div>
      <NumberField label={c.semanticLimit} value={params.semantic_limit} onChange={(v) => set("semantic_limit", v)} />
      <NumberField label={c.digestLimit} value={params.digest_limit} onChange={(v) => set("digest_limit", v)} />
    </div>
  );
}

function Slider({ label, value, min, max, step, onChange, display }: { label: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; display: string }) {
  return (
    <label className="block text-sm">
      <span className="flex justify-between text-xs font-semibold text-slate-70">
        {label} <span className="tabular-nums text-slate">{display}</span>
      </span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} className="mt-3 w-full accent-[var(--color-evergreen)]" />
    </label>
  );
}

function NumberField({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  return (
    <label className="block text-sm">
      <span className="text-xs font-semibold text-slate-70">{label}</span>
      <input type="number" min={1} max={100} value={value} onChange={(e) => onChange(Number(e.target.value))} className="mt-1.5 h-10 w-full rounded-full border border-line bg-linen px-4 text-sm tabular-nums outline-none" />
    </label>
  );
}

function DiffView({ before, after, name }: { before: string; after: string; name: Name }) {
  const { t } = useI18n();
  const lines = useMemo(() => {
    if (name === "agent") {
      const fmtJson = (s: string) => JSON.stringify(JSON.parse(s || "{}"), null, 2);
      return lineDiff(fmtJson(before), fmtJson(after));
    }
    return lineDiff(before, after);
  }, [before, after, name]);
  if (before === after) return <p className="text-sm text-muted">{t.studio.cfg.noChanges}</p>;
  return (
    <pre className="max-h-[32rem] overflow-auto rounded-[var(--radius-md)] border border-line bg-linen p-3 font-mono text-xs leading-relaxed">
      {lines.map((l, i) => (
        <div key={i} className={clsx("whitespace-pre-wrap px-2", l.kind === "add" && "bg-pos-soft text-pos", l.kind === "del" && "bg-neg-soft text-neg line-through decoration-neg/40")}>
          <span className="mr-2 select-none text-muted">{l.kind === "add" ? "+" : l.kind === "del" ? "−" : " "}</span>
          {l.text || " "}
        </div>
      ))}
    </pre>
  );
}

function AnswerCard({ title, a, highlight }: { title: string; a: TryAnswer; highlight?: boolean }) {
  const { t, locale } = useI18n();
  const c = t.studio.cfg;
  const u = a.usage.at(-1);
  const ms = a.usage.reduce((s, x) => s + (x.latency_ms ?? 0), 0);
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: EASE_FELIX }}
      className={clsx("rounded-[var(--radius-md)] border p-4", highlight ? "border-lime bg-soft-lime/20" : "border-line bg-linen")}
    >
      <div className="flex items-center justify-between text-xs font-semibold">
        <span>{title}</span>
        <Link href={`/studio/runs/${a.run_id}`} className="font-medium text-evergreen hover:underline">
          {c.openRun} →
        </Link>
      </div>
      <p className="mt-2 line-clamp-6 text-sm text-slate">{a.answer}</p>
      <div className="mt-3 flex flex-wrap gap-1.5 text-[0.65rem] font-medium text-slate-70">
        <span className="rounded-full bg-white px-2 py-0.5">{a.route}</span>
        <span className="rounded-full bg-white px-2 py-0.5">
          {a.bullets.length} {c.bullets}
        </span>
        <span className="rounded-full bg-white px-2 py-0.5">
          {num(ms / 1000, locale, 1)} s {c.time}
        </span>
        {u?.input_tokens != null && <span className="rounded-full bg-white px-2 py-0.5">{num((u.input_tokens ?? 0) + (u.output_tokens ?? 0), locale)} tokens</span>}
      </div>
    </motion.div>
  );
}
