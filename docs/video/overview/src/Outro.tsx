import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { DISPLAY, MONO, SANS } from "./fonts";
import { C } from "./theme";

const ease = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) } as const;

export const Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: C.slate, justifyContent: "center", alignItems: "center", fontFamily: SANS }}>
      <div style={{ fontFamily: DISPLAY, fontWeight: 700, fontSize: 84, color: C.linen, opacity: interpolate(frame, [0, 0.5 * fps], [0, 1], ease) }}>
        Try it yourself
      </div>
      <div style={{ marginTop: 40, fontFamily: MONO, fontSize: 56, color: C.slate, backgroundColor: C.lime, padding: "18px 40px", borderRadius: 16,
        scale: interpolate(frame, [0.3 * fps, 0.9 * fps], [0.9, 1], ease), opacity: interpolate(frame, [0.3 * fps, 0.8 * fps], [0, 1], ease) }}>
        make install
      </div>
      <div style={{ marginTop: 36, fontSize: 32, color: "#9fb3ad", opacity: interpolate(frame, [0.7 * fps, 1.2 * fps], [0, 1], ease) }}>
        Docker is the only requirement · no key needed to try it
      </div>
    </AbsoluteFill>
  );
};
