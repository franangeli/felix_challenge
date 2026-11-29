import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { MONO, SANS } from "./fonts";
import { C } from "./theme";

const ease = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) } as const;

// A real screenshot of the running app (1440 px wide at 2x) in a browser frame, scrolled slowly.
export const AppShot: React.FC<{ src: string; url: string; title: string; caption: string; scrollTo: number }> = ({
  src, url, title, caption, scrollTo,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const W = 1360; // page width inside the frame
  const scale = W / 1440;
  return (
    <AbsoluteFill style={{ backgroundColor: C.stone, fontFamily: SANS }}>
      <div style={{ position: "absolute", left: 80, top: 60, width: W, bottom: 0, borderRadius: "16px 16px 0 0", overflow: "hidden",
        backgroundColor: C.linen, boxShadow: "0 24px 70px rgba(8,36,34,.22)",
        scale: interpolate(frame, [0, durationInFrames], [1, 1.025]) }}>
        <div style={{ height: 52, display: "flex", alignItems: "center", gap: 10, padding: "0 18px", backgroundColor: "#fff", borderBottom: "1px solid #0824221f" }}>
          {["#f26629", "#f19d38", "#60d06f"].map((c) => (
            <div key={c} style={{ width: 13, height: 13, borderRadius: 7, backgroundColor: c }} />
          ))}
          <div style={{ marginLeft: 18, flex: 1, maxWidth: 620, height: 32, borderRadius: 8, backgroundColor: C.stone, display: "flex",
            alignItems: "center", padding: "0 14px", fontFamily: MONO, fontSize: 17, color: C.slate70 }}>
            {url}
          </div>
        </div>
        <div style={{ position: "absolute", top: 52, left: 0, right: 0, bottom: 0, overflow: "hidden" }}>
          <Img src={staticFile(src)} style={{ width: W, display: "block",
            translate: `0 ${-interpolate(frame, [0.6 * fps, durationInFrames - 0.2 * fps], [0, scrollTo * scale], ease)}px` }} />
        </div>
      </div>
      <div style={{ position: "absolute", left: 1480, right: 70, top: 0, bottom: 0, display: "flex", flexDirection: "column", justifyContent: "center",
        opacity: interpolate(frame, [0.2 * fps, 0.7 * fps], [0, 1], ease), translate: `${interpolate(frame, [0.2 * fps, 0.7 * fps], [24, 0], ease)}px 0` }}>
        <div style={{ width: 56, height: 8, borderRadius: 4, backgroundColor: C.lime, marginBottom: 24 }} />
        <div style={{ fontSize: 44, fontWeight: 600, color: C.slate, lineHeight: 1.1 }}>{title}</div>
        <div style={{ fontSize: 30, color: C.slate70, marginTop: 18, lineHeight: 1.3 }}>{caption}</div>
      </div>
    </AbsoluteFill>
  );
};
