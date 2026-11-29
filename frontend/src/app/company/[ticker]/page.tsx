import { notFound } from "next/navigation";
import { CompanyView } from "@/components/company/CompanyView";
import { apiGet, type ArticleRow, type CompanyDetail, type TimelinePoint } from "@/lib/api";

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
    apiGet<ArticleRow[]>(`/api/companies/${encodeURIComponent(t)}/articles?days=30&limit=200`),
  ]);
  return <CompanyView ticker={t} company={company} timeline={timeline} articles={articles} />;
}
