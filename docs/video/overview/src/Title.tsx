import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { DISPLAY, SANS } from "./fonts";
import { C } from "./theme";

const ease = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) } as const;

export const Title: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const chips = ["11 companies", "NewsData.io every 15 min", "Postgres medallion", "LangGraph agent"];
  return (
    <AbsoluteFill style={{ backgroundColor: C.linen, justifyContent: "center", padding: "0 160px", fontFamily: SANS, color: C.slate }}>
      <div style={{ fontSize: 34, fontWeight: 600, color: C.evergreen, opacity: interpolate(frame, [0, 0.5 * fps], [0, 1], ease) }}>
        Take-home for Felix · ML Data Engineer
      </div>
      <div style={{ fontFamily: DISPLAY, fontWeight: 700, fontSize: 132, lineHeight: 1.02, marginTop: 18,
        opacity: interpolate(frame, [0.15 * fps, 0.8 * fps], [0, 1], ease),
        translate: `0 ${interpolate(frame, [0.15 * fps, 0.8 * fps], [40, 0], ease)}px` }}>
        Company News Tracker
      </div>
      <div style={{ fontSize: 48, marginTop: 28, color: C.slate70, opacity: interpolate(frame, [0.5 * fps, 1.1 * fps], [0, 1], ease) }}>
        From a fresh clone to cited answers, with one command.
      </div>
      <div style={{ display: "flex", gap: 16, marginTop: 56 }}>
        {chips.map((c, i) => (
          <div key={c} style={{ fontSize: 30, fontWeight: 500, padding: "12px 24px", borderRadius: 999,
            backgroundColor: i === 0 ? C.lime : C.stone,
            opacity: interpolate(frame, [(0.9 + i * 0.12) * fps, (1.3 + i * 0.12) * fps], [0, 1], ease),
            translate: `0 ${interpolate(frame, [(0.9 + i * 0.12) * fps, (1.3 + i * 0.12) * fps], [16, 0], ease)}px` }}>
            {c}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
