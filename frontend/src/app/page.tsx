import { Overview } from "@/components/overview/Overview";
import { apiGet, type Overview as OverviewData, type Status } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Home() {
  const [overview, status] = await Promise.all([apiGet<OverviewData>("/api/overview"), apiGet<Status>("/api/status")]);
  return <Overview data={overview} lastRunAt={status.runs[0]?.started_at ?? null} />;
}
