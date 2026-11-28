"use client";

import { Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { TimelinePoint } from "@/lib/api";

export function Timeline({ data }: { data: TimelinePoint[] }) {
  if (!data.length) return <p className="text-sm text-muted">No articles in this period yet.</p>;
  const rows = data.map((d) => ({ ...d, day: d.day.slice(5, 10), avg_tone: d.avg_tone === null ? null : Number(d.avg_tone.toFixed(2)) }));
  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={rows} margin={{ left: -20, right: 0, top: 8 }}>
          <CartesianGrid stroke="var(--color-line)" vertical={false} />
          <XAxis dataKey="day" tick={{ fontSize: 11, fill: "var(--color-muted)" }} />
          <YAxis yAxisId="n" allowDecimals={false} tick={{ fontSize: 11, fill: "var(--color-muted)" }} />
          <YAxis yAxisId="t" orientation="right" domain={[-1, 1]} tick={{ fontSize: 11, fill: "var(--color-muted)" }} />
          <Tooltip />
          <Bar yAxisId="n" dataKey="positive" stackId="a" fill="var(--color-cactus)" name="positive" isAnimationActive={false} />
          <Bar yAxisId="n" dataKey="neutral" stackId="a" fill="var(--color-concrete)" name="neutral" isAnimationActive={false} />
          <Bar yAxisId="n" dataKey="negative" stackId="a" fill="var(--color-papaya)" name="negative" isAnimationActive={false} />
          <Line yAxisId="t" dataKey="avg_tone" stroke="var(--color-evergreen)" strokeWidth={2} dot={false} name="avg tone" connectNulls isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
