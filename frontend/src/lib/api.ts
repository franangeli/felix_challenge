// Types mirror the FastAPI models (backend/src/newstracker/agent/schemas.py, api/main.py).

export type ToneLabel = "positive" | "neutral" | "negative" | "mixed";

export interface CompanySummary {
  slug: string;
  name: string;
  sector: string;
  tickers: string[];
  articles: number;
  filings?: number;
  avg_tone: number | null;
  positive: number;
  neutral: number;
  negative: number;
  last_article_at: string | null;
}

export interface CompanyDetail extends CompanySummary {
  topics: { topic: string; articles: number; avg_tone: number | null }[];
  period_days: number;
}

export interface ArticleRow {
  article_id: string;
  title: string | null;
  description: string | null;
  link: string | null;
  source_name: string | null;
  source_priority?: number | null;
  pub_date: string | null;
  tone_label: string;
  tone_score: number;
  topics: string[];
}

export type SourceTier = "own" | "major" | "mid" | "long_tail";

export interface TimelinePoint {
  day: string;
  articles: number;
  filings: number;
  avg_tone: number | null;
  positive: number;
  neutral: number;
  negative: number;
}

export interface Citation extends ArticleRow {
  ref: number;
  company: string;
  similarity: number | null;
  source_tier: SourceTier | null;
}

export interface AskResponse {
  run_id?: string | null;
  question: string;
  route: "company_digest" | "free_question" | "out_of_scope";
  companies: string[];
  topics: string[];
  period_days: number;
  answer: string;
  bullets: { topic: string; text: string; citations: number[] }[];
  tone: { label: ToneLabel; score: number; positive: number; neutral: number; negative: number } | null;
  tone_rationale: string | null;
  citations: Citation[];
  filings?: number;
  provider: string;
  model: string;
  warnings: string[];
  usage: { node: string; provider: string; model: string; input_tokens: number | null; output_tokens: number | null; latency_ms: number }[];
}

export interface Status {
  credits: {
    credits_today: number;
    requests_15m: number;
    errors_24h: number;
    daily_budget: number;
    reserve: number;
    max_requests_15m: number;
  };
  schedule: { poll_interval_minutes: number; polls_per_day: number };
  newsdata_key_configured: boolean;
  llm: { provider: string; model: string };
  layers: Record<string, number>;
  funnel: { fetched: number; duplicates: number; unique_articles: number; linked: number; links: number; filings: number; not_linked: number };
  runs: {
    run_id: string;
    started_at: string;
    finished_at: string | null;
    status: string;
    requests: number;
    credits: number;
    new_articles: number;
    message: string | null;
  }[];
  query_groups: { query_group: string; last_polled_at: string | null; yield_ewma: number; polls: number }[];
  generated_at: string;
}

/** Server-side fetch straight to the API container (runtime env, not baked at build). */
export interface Health {
  status: string;
  database: boolean;
  llm_provider: string;
  llm_model: string;
  newsdata_key_configured: boolean;
  demo_data: boolean;
  version: string;
}

/** What the setup notice needs to know: are we on demo data, is there a news key, an LLM key. */
export interface SetupState {
  demoData: boolean;
  newsKey: boolean;
  llmKey: boolean;
}

export async function apiGet<T>(path: string): Promise<T> {
  const base = process.env.API_URL ?? "http://localhost:8000";
  const res = await fetch(`${base}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API ${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

export type StreamEvent = { event: "node"; node: string } | { event: "result"; data: AskResponse } | { event: "error"; message: string };

/** Client-side: POST /api/ask/stream (proxied by Next) and yield SSE events as they arrive. */
export async function* askStream(question: string, signal?: AbortSignal, lang: "en" | "es" = "en"): AsyncGenerator<StreamEvent> {
  const res = await fetch("/api/ask/stream", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ question, lang }),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`Request failed (${res.status})`);
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let idx;
    while ((idx = buffer.indexOf("\n\n")) >= 0) {
      const chunk = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);
      const event = /^event: (.*)$/m.exec(chunk)?.[1];
      const data = /^data: (.*)$/m.exec(chunk)?.[1];
      if (!event || !data) continue;
      const parsed = JSON.parse(data);
      if (event === "node") yield { event, node: parsed.node };
      else if (event === "result") yield { event, data: parsed };
      else if (event === "error") yield { event: "error", message: parsed.message };
    }
  }
}



export interface Delta {
  value: number | null;
  previous: number | null;
  change: number | null;
  pct: number | null;
}

export interface CompanyTone {
  slug: string;
  name: string;
  ticker: string;
  articles: number;
  filings: number;
  avg_tone: number | null;
  positive: number;
  neutral: number;
  negative: number;
}

export interface FeedArticle {
  article_id: string;
  title: string | null;
  link: string | null;
  source_name: string | null;
  pub_date: string | null;
  tone_label: ToneLabel | null;
  company_slug: string;
  ticker: string | null;
}

export interface Overview {
  kpis: {
    new_articles_24h: Delta;
    credits_left: { value: number; used: number; budget: number; plan: number; reserve: number };
    avg_tone_7d: Delta;
    companies_7d: Delta;
  };
  volume: { days: { day: string; articles: number }[]; average: number; data_days: number };
  tone_by_company: CompanyTone[];
  highlight: {
    company_slug: string;
    company_name: string;
    ticker: string | null;
    topic: string;
    articles: number;
    avg_tone: number | null;
    hours: number;
    latest: { title: string | null; link: string | null; source_name: string | null; pub_date: string | null; tone_label: ToneLabel | null }[];
  } | null;
  today: FeedArticle[];
  topics: { topic: string; articles: number; avg_tone: number | null }[];
  filings_7d: number;
  coverage_start: string | null;
  generated_at: string;
}
