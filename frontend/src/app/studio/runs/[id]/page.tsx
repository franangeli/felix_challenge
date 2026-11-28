import { RunDetail, type RunDetailData } from "@/components/studio/RunDetail";
import { studioGet } from "@/lib/studio";

export const dynamic = "force-dynamic";

export default async function RunPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const run = await studioGet<RunDetailData>(`/runs/${encodeURIComponent(id)}`);
  return <RunDetail run={run} />;
}
