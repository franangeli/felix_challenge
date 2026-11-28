import { notFound } from "next/navigation";
import { apiGet, timeAgo, TOPIC_NAMES, type ArticleRow, type CompanyDetail, type TimelinePoint } from "@/lib/api";
import { Card, SectionTitle, Stat, ToneBadge, ToneBar, TopicChip, toneLabel } from "@/components/ui";
import { AskPanel } from "@/components/AskPanel";
import { Timeline } from "@/components/Timeline";

export const dynamic = "force-dynamic";

export default async function CompanyPage({ params }: { params: Promise<{ ticker: string }> }) {
  const { ticker } = await params;
  const t = decodeURIComponent(ticker).toUpperCase();
  let company: CompanyDetail;
  try {
    company = await apiGet<CompanyDetail>(`/api/companies/${encodeURIComponent(t)}?days=30`);
  } catch {
    notFound();
  }
  const [timeline, articles] = await Promise.all([
    apiGet<TimelinePoint[]>(`/api/companies/${encodeURIComponent(t)}/timeline?days=30`),
    apiGet<ArticleRow[]>(`/api/companies/${encodeURIComponent(t)}/articles?days=30&limit=30`),
  ]);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="text-sm text-muted">{company.tickers.join(" · ")} · {company.sector}</div>
          <h1 className="text-3xl font-bold tracking-tight">{company.name}</h1>
        </div>
        <ToneBadge label={toneLabel(company.avg_tone)} score={company.avg_tone} />
      </div>

      <section>
        <SectionTitle hint="generated from stored articles, every point cited">Digest</SectionTitle>
        <AskPanel initialQuestion={`What has the news said about ${t}?`} autoRun />
      </section>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <SectionTitle hint="bars: articles by tone · line: average tone">Last 30 days</SectionTitle>
          <Timeline data={timeline} />
        </Card>
        <Card className="space-y-4">
          <Stat label="Articles (30 days)" value={company.articles} hint={`latest ${timeAgo(company.last_article_at)}`} />
          <ToneBar positive={company.positive} neutral={company.neutral} negative={company.negative} />
          <div>
            <div className="mb-2 text-xs uppercase tracking-wide text-muted">Topics</div>
            <div className="space-y-1.5">
              {company.topics.map((tp) => (
                <div key={tp.topic} className="flex items-center justify-between text-sm">
                  <span>{TOPIC_NAMES[tp.topic] ?? tp.topic}</span>
                  <span className="text-muted">{tp.articles}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>

      <section>
        <SectionTitle hint={`${articles.length} most recent`}>Articles</SectionTitle>
        <Card className="divide-y divide-line p-0">
          {articles.map((a) => (
            <div key={a.article_id} className="space-y-1 p-4">
              {a.link ? (
                <a href={a.link} target="_blank" rel="noreferrer" className="font-semibold hover:text-accent">{a.title}</a>
              ) : (
                <span className="font-semibold">{a.title}</span>
              )}
              {a.description && <p className="text-sm text-muted">{a.description}</p>}
              <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                <span>{a.source_name}</span>
                <span>· {timeAgo(a.pub_date)}</span>
                <ToneBadge label={a.tone_label} score={a.tone_score} />
                {a.topics.map((tp) => <TopicChip key={tp} topic={tp} />)}
              </div>
            </div>
          ))}
          {!articles.length && <p className="p-4 text-sm text-muted">No articles in the last 30 days.</p>}
        </Card>
      </section>
    </div>
  );
}
