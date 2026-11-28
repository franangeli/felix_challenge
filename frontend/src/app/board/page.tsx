import { Board, type BoardData } from "@/components/board/Board";
import { apiGet, type CompanySummary } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function BoardPage({ searchParams }: { searchParams: Promise<{ company?: string; days?: string; group?: string }> }) {
  const sp = await searchParams;
  const days = ["1", "7", "30"].includes(sp.days ?? "") ? Number(sp.days) : 7;
  const group = sp.group === "topic" ? "topic" : "tone";
  const company = sp.company?.toUpperCase();
  const qs = new URLSearchParams({ days: String(days), group, ...(company ? { company } : {}) });
  const [board, companies] = await Promise.all([apiGet<BoardData>(`/api/articles?${qs}`), apiGet<CompanySummary[]>("/api/companies?days=30")]);
  return <Board initial={board} tickers={companies.map((c) => c.tickers[0])} />;
}
