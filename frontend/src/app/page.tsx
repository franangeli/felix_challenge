import Link from "next/link";
import { apiGet, timeAgo, type CompanySummary, type Status } from "@/lib/api";
import { Card, SectionTitle, Stat, ToneBadge, ToneBar, toneLabel } from "@/components/ui";
import { AskPanel } from "@/components/AskPanel";

export const dynamic = "force-dynamic";

export default async function Home() {
  const [companies, status] = await Promise.all([
    apiGet<CompanySummary[]>("/api/companies?days=7"),
    apiGet<Status>("/api/status"),
  ]);
  const total = companies.reduce((s, c) => s + c.articles, 0);
  const lastRun = status.runs[0];

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h1 className="text-3xl font-bold tracking-tight">What is the news saying?</h1>
        <p className="text-muted">Ask about any of the 11 tracked companies. Answers cite the stored articles.</p>
        <AskPanel examples={["What has the news said about AMZN?", "What did the news say about Nvidia export controls?", "Eli Lilly earnings this week"]} />
      </section>

      <Card className="grid grid-cols-2 gap-6 md:grid-cols-4">
        <Stat label="Articles (7 days)" value={total} hint={`${status.layers.gold ?? 0} enriched in total`} />
        <Stat label="Credits today" value={`${status.credits.credits_today} / ${status.credits.daily_budget}`} hint={`reserve ${status.credits.reserve}`} />
        <Stat label="Polling" value={`every ${status.schedule.poll_interval_minutes} min`} hint={status.newsdata_key_configured ? "live NewsData key" : "demo mode: no NewsData key"} />
        <Stat label="Last run" value={lastRun ? lastRun.status : "—"} hint={lastRun ? timeAgo(lastRun.started_at) : "no runs yet"} />
      </Card>

      <section>
        <SectionTitle hint="last 7 days · click a company for its digest">Companies</SectionTitle>
        {total === 0 && (
          <Card className="mb-4 text-sm">
            No articles yet. Run <code className="rounded bg-canvas px-1">make demo</code> to load the synthetic demo dataset, or add a NewsData key with <code className="rounded bg-canvas px-1">make setup</code>.
          </Card>
        )}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {companies.map((c) => (
            <Link key={c.slug} href={`/company/${encodeURIComponent(c.tickers[0])}`}>
              <Card className="h-full space-y-3 transition hover:border-accent">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-bold">{c.name}</div>
                    <div className="text-xs text-muted">{c.tickers.join(" · ")} · {c.sector}</div>
                  </div>
                  <ToneBadge label={toneLabel(c.avg_tone)} score={c.avg_tone} />
                </div>
                <ToneBar positive={c.positive} neutral={c.neutral} negative={c.negative} />
                <div className="flex justify-between text-xs text-muted">
                  <span>{c.articles} article(s)</span>
                  <span>latest {timeAgo(c.last_article_at)}</span>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
