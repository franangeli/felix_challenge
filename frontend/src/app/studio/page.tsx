import { studioEnabled, studioGet } from "@/lib/studio";
import { getDictionary } from "@/i18n/server";
import { StudioHeader } from "@/components/studio/StudioHeader";
import { RunsTable, type RunsPage } from "@/components/studio/RunsTable";

export const dynamic = "force-dynamic";

export default async function StudioHome({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const { t } = await getDictionary();
  if (!(await studioEnabled())) return <p className="text-sm text-muted">{t.studio.disabled}</p>;
  const params = await searchParams;
  const qs = new URLSearchParams(Object.entries(params).filter((e): e is [string, string] => Boolean(e[1]))).toString();
  const runs = await studioGet<RunsPage>(`/runs${qs ? `?${qs}` : ""}`);
  return (
    <div className="space-y-5">
      <StudioHeader active="runs" />
      <RunsTable page={runs} filters={params} />
    </div>
  );
}
