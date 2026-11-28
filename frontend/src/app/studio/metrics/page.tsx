import { MetricsView, type MetricsData } from "@/components/studio/MetricsView";
import { StudioHeader } from "@/components/studio/StudioHeader";
import { studioGet } from "@/lib/studio";

export const dynamic = "force-dynamic";

export default async function StudioMetrics({ searchParams }: { searchParams: Promise<{ days?: string }> }) {
  const { days } = await searchParams;
  const n = [1, 7, 30].includes(Number(days)) ? Number(days) : 7;
  const data = await studioGet<MetricsData>(`/metrics?days=${n}`);
  return (
    <div className="space-y-5">
      <StudioHeader active="metrics" />
      <MetricsView data={data} />
    </div>
  );
}
