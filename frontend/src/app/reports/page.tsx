import { Reports, type ReportData } from "@/components/reports/Reports";
import { apiGet } from "@/lib/api";

export const dynamic = "force-dynamic";

const METRICS = ["articles", "tone", "credits"] as const;
const GROUPS = ["day", "company", "topic"] as const;

export default async function ReportsPage({ searchParams }: { searchParams: Promise<{ metric?: string; group?: string }> }) {
  const sp = await searchParams;
  const metric = METRICS.find((m) => m === sp.metric) ?? "articles";
  let group = GROUPS.find((g) => g === sp.group) ?? "day";
  if (metric === "credits" && group === "topic") group = "day";
  const data = await apiGet<ReportData>(`/api/reports?metric=${metric}&group=${group}&days=30`);
  return <Reports initial={data} />;
}
