import { apiGet, timeAgo, type Status } from "@/lib/api";
import { Card, SectionTitle, Stat } from "@/components/ui";

export const dynamic = "force-dynamic";

const STATUS_COLOR: Record<string, string> = {
  success: "text-pos",
  partial: "text-accent",
  failed: "text-neg",
  skipped: "text-muted",
  running: "text-accent",
};

export default async function StatusPage() {
  const s = await apiGet<Status>("/api/status");
  const used = s.credits.credits_today;
  const pct = Math.min(100, (used / s.credits.daily_budget) * 100);
  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold tracking-tight">Pipeline</h1>

      <Card className="space-y-4">
        <SectionTitle hint="UTC day · free plan 200/day, reserve never spent">NewsData credits</SectionTitle>
        <div className="h-3 overflow-hidden rounded-full bg-line">
          <div className="h-full bg-accent" style={{ width: `${pct}%` }} />
        </div>
        <div className="grid grid-cols-2 gap-6 md:grid-cols-4">
          <Stat label="Used today" value={`${used} / ${s.credits.daily_budget}`} />
          <Stat label="Requests (15 min)" value={`${s.credits.requests_15m} / ${s.credits.max_requests_15m}`} />
          <Stat label="Errors (24 h)" value={s.credits.errors_24h} hint="cost 0 credits" />
          <Stat label="Schedule" value={`${s.schedule.poll_interval_minutes} min`} hint={`${s.schedule.polls_per_day} polls/day`} />
        </div>
        {!s.newsdata_key_configured && (
          <p className="rounded-md bg-accent-soft px-3 py-2 text-sm text-accent">
            No NewsData key: ingestion runs are skipped. Add one with <code>make setup</code>, then <code>make up</code>.
          </p>
        )}
      </Card>

      <Card>
        <SectionTitle hint="bronze -> silver -> gold">Layers</SectionTitle>
        <div className="grid grid-cols-2 gap-6 md:grid-cols-6">
          {Object.entries(s.layers).map(([k, v]) => <Stat key={k} label={k.replace("_", " ")} value={v} />)}
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <SectionTitle hint="latest 10">Ingestion runs</SectionTitle>
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase text-muted">
              <tr><th className="py-1">Started</th><th>Status</th><th>Req</th><th>Credits</th><th>New</th></tr>
            </thead>
            <tbody>
              {s.runs.map((r) => (
                <tr key={r.run_id} className="border-t border-line" title={r.message ?? ""}>
                  <td className="py-1.5">{timeAgo(r.started_at)}</td>
                  <td className={STATUS_COLOR[r.status] ?? ""}>{r.status}</td>
                  <td>{r.requests}</td><td>{r.credits}</td><td>{r.new_articles}</td>
                </tr>
              ))}
              {!s.runs.length && <tr><td colSpan={5} className="py-2 text-muted">No runs yet.</td></tr>}
            </tbody>
          </table>
        </Card>
        <Card>
          <SectionTitle hint="optimizer state">Query groups</SectionTitle>
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase text-muted">
              <tr><th className="py-1">Group</th><th>Last polled</th><th>Yield</th><th>Polls</th></tr>
            </thead>
            <tbody>
              {s.query_groups.map((g) => (
                <tr key={g.query_group} className="border-t border-line">
                  <td className="py-1.5">{g.query_group}</td>
                  <td>{timeAgo(g.last_polled_at)}</td>
                  <td>{g.yield_ewma}</td>
                  <td>{g.polls}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
      <p className="text-xs text-muted">LLM: {s.llm.provider} / {s.llm.model} · generated {new Date(s.generated_at).toLocaleString()}</p>
    </div>
  );
}
