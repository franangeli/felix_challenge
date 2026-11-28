"use client";

import clsx from "clsx";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Search } from "lucide-react";
import { useState } from "react";
import { Stagger, StaggerItem } from "@/components/motion";
import { useI18n } from "@/i18n/client";
import { num, relTime } from "@/lib/format";

export interface RunRow {
  run_id: string;
  created_at: string;
  question: string;
  route: string | null;
  status: "ok" | "out_of_scope" | "error";
  total_ms: number;
  input_tokens: number | null;
  output_tokens: number | null;
  cost_usd: string | number | null;
  model: string | null;
  prompt_version: string | null;
  params_version: string | null;
  retries: number;
  citations: number;
}

export interface RunsPage {
  items: RunRow[];
  next_before: string | null;
}

export const ROUTE_STYLE: Record<string, string> = {
  company_digest: "bg-light-sky text-evergreen",
  free_question: "bg-soft-lime/60 text-slate",
  out_of_scope: "bg-stone text-muted",
};

export const STATUS_DOT: Record<string, string> = { ok: "bg-cactus", out_of_scope: "bg-concrete", error: "bg-papaya" };

type Filters = Record<string, string | undefined>;

export function RunsTable({ page, filters }: { page: RunsPage; filters: Filters }) {
  const { t, locale } = useI18n();
  const router = useRouter();
  const [q, setQ] = useState(filters.q ?? "");
  const f = t.studio.filters;
  const pills: { label: string; params: Record<string, string> }[] = [
    { label: f.all, params: {} },
    { label: f.digest, params: { route: "company_digest" } },
    { label: f.free, params: { route: "free_question" } },
    { label: f.outOfScope, params: { route: "out_of_scope" } },
    { label: f.errors, params: { status: "error" } },
    { label: f.slow, params: { slow_ms: "5000" } },
    { label: f.retried, params: { retried: "true" } },
  ];
  const active: Record<string, string> = Object.fromEntries(
    Object.entries(filters).filter((e): e is [string, string] => Boolean(e[1]) && e[0] !== "q" && e[0] !== "before"),
  );
  const same = (a: Record<string, string>) => JSON.stringify(a) === JSON.stringify(active);
  const go = (params: Record<string, string>) => {
    const qs = new URLSearchParams({ ...params, ...(q ? { q } : {}) }).toString();
    router.push(`/studio${qs ? `?${qs}` : ""}`);
  };
  const maxMs = Math.max(1, ...page.items.map((r) => r.total_ms));
  const routeLabel = (r: RunRow) =>
    r.route === "company_digest" ? f.digest : r.route === "free_question" ? f.free : r.route === "out_of_scope" ? f.outOfScope : f.errors;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        {pills.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() => go(p.params)}
            className={clsx(
              "rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
              same(p.params) ? "border-slate bg-slate text-linen" : "border-line bg-white text-muted hover:text-slate",
            )}
          >
            {p.label}
          </button>
        ))}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            go(active);
          }}
          className="flex min-w-48 flex-1 items-center gap-2 rounded-full border border-line bg-white px-3 sm:ml-auto sm:flex-none"
        >
          <Search size={14} className="text-muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={f.search} className="h-8 w-full bg-transparent text-xs outline-none" />
        </form>
      </div>

      <div className="overflow-hidden rounded-[var(--radius-lg)] border border-line bg-white shadow-[var(--shadow-card)]">
        <div className="hidden grid-cols-[7rem_1fr_10rem_10rem_5rem_5rem] gap-3 border-b border-line px-4 py-2.5 text-[0.65rem] font-semibold uppercase tracking-wider text-slate-50 md:grid">
          <span>{t.studio.cols.when}</span>
          <span>{t.studio.cols.question}</span>
          <span>{t.studio.cols.route}</span>
          <span>{t.studio.cols.time}</span>
          <span className="text-right">{t.studio.cols.tokens}</span>
          <span className="text-right">{t.studio.cols.cost}</span>
        </div>
        {page.items.length === 0 && <p className="p-6 text-sm text-muted">{t.studio.noRuns}</p>}
        <Stagger step={0.025}>
          {page.items.map((r) => (
            <StaggerItem key={r.run_id}>
              <Link
                href={`/studio/runs/${r.run_id}`}
                className="grid grid-cols-[1fr_auto] items-center gap-x-3 gap-y-1.5 border-b border-line px-4 py-3 transition-colors last:border-0 hover:bg-linen md:grid-cols-[7rem_1fr_10rem_10rem_5rem_5rem]"
              >
                <span className="order-3 text-xs text-muted md:order-none">{relTime(r.created_at, locale)}</span>
                <span className="order-1 flex min-w-0 items-center gap-2 md:order-none">
                  <span className={clsx("h-2 w-2 shrink-0 rounded-full", STATUS_DOT[r.status])} />
                  <span className="truncate text-sm font-medium text-slate">{r.question}</span>
                </span>
                <span className="order-2 flex items-center gap-1 md:order-none">
                  <span className={clsx("whitespace-nowrap rounded-full px-2 py-0.5 text-[0.65rem] font-semibold", ROUTE_STYLE[r.route ?? "out_of_scope"])}>
                    {routeLabel(r)}
                  </span>
                  {r.retries > 0 && <span className="rounded-full bg-lychee px-1.5 py-0.5 text-[0.6rem] font-semibold">↻{r.retries}</span>}
                </span>
                <span className="order-4 flex items-center gap-2 md:order-none">
                  <span className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-stone">
                    <span
                      className={clsx("absolute inset-y-0 left-0 rounded-full", r.total_ms > 5000 ? "bg-papaya" : "bg-evergreen")}
                      style={{ width: `${(r.total_ms / maxMs) * 100}%` }}
                    />
                  </span>
                  <span className="w-12 text-right text-xs tabular-nums text-slate">{num(r.total_ms / 1000, locale, 1)} s</span>
                </span>
                <span className="hidden text-right text-xs tabular-nums text-muted md:block">
                  {r.input_tokens !== null ? num((r.input_tokens ?? 0) + (r.output_tokens ?? 0), locale) : "—"}
                </span>
                <span className="hidden text-right text-xs tabular-nums text-muted md:block">
                  {r.cost_usd !== null ? `$${Number(r.cost_usd).toFixed(4)}` : "—"}
                </span>
              </Link>
            </StaggerItem>
          ))}
        </Stagger>
      </div>
      {page.next_before && (
        <button
          type="button"
          onClick={() => router.push(`/studio?${new URLSearchParams({ ...active, before: page.next_before ?? "" })}`)}
          className="text-sm font-medium text-evergreen hover:underline"
        >
          {t.studio.more} →
        </button>
      )}
    </div>
  );
}
