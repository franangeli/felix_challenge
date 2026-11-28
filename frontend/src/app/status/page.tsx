import { StatusView } from "@/components/status/StatusView";
import { apiGet, type Status } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function StatusPage() {
  const s = await apiGet<Status>("/api/status");
  return <StatusView s={s} />;
}
