import { ConfigEditor, type ConfigData } from "@/components/studio/ConfigEditor";
import { StudioHeader } from "@/components/studio/StudioHeader";
import { studioGet } from "@/lib/studio";

export const dynamic = "force-dynamic";

export default async function StudioConfig() {
  const data = await studioGet<ConfigData>("/config");
  return (
    <div className="space-y-5">
      <StudioHeader active="config" />
      <ConfigEditor data={data} />
    </div>
  );
}
