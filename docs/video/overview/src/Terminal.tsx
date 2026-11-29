import { Video } from "@remotion/media";
import { AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { MONO, SANS } from "./fonts";
import { C } from "./theme";

// The real `make install` on a fresh clone (docs/video/install.tape), sped up where it only waits.
// [source start s, source end s, playback rate, step label]
const CUTS: [number, number, number, string][] = [
  [0, 12, 1.5, "1-2  Checks the machine, asks four questions"],
  [12, 60, 4, "3  Builds the images and starts the services"],
  [60, 72, 1.5, "4-5  Loads first data, verifies end to end"],
  [72, 78.5, 1, "6  Ready: every URL, credits used today"],
];

const ease = { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) } as const;

const Step: React.FC<{ label: string; rate: number }> = ({ label, rate }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: 160, top: 48, display: "flex", gap: 14, alignItems: "center",
      opacity: interpolate(frame, [0, 0.3 * fps], [0, 1], ease), translate: `0 ${interpolate(frame, [0, 0.3 * fps], [12, 0], ease)}px` }}>
      <div style={{ fontFamily: SANS, fontSize: 34, fontWeight: 600, color: C.linen }}>{label}</div>
      {rate > 1 && (
        <div style={{ fontFamily: MONO, fontSize: 22, color: C.slate, backgroundColor: C.mango, padding: "4px 12px", borderRadius: 8 }}>
          {rate}× speed
        </div>
      )}
    </div>
  );
};

export const Terminal: React.FC = () => {
  const { fps } = useVideoConfig();
  let at = 0;
  const parts = CUTS.map(([from, to, rate, label]) => {
    const dur = Math.round(((to - from) / rate) * fps);
    const start = at;
    at += dur;
    return { from, to, rate, label, dur, start };
  });
  return (
    <AbsoluteFill style={{ backgroundColor: C.slate }}>
      <div style={{ position: "absolute", left: 160, right: 160, top: 112, bottom: 40, borderRadius: 18, overflow: "hidden",
        backgroundColor: C.term, boxShadow: "0 30px 80px rgba(0,0,0,.45)", border: "1px solid #ffffff1a" }}>
        <div style={{ height: 44, display: "flex", alignItems: "center", gap: 10, padding: "0 18px", backgroundColor: "#132321" }}>
          {["#f26629", "#f19d38", "#60d06f"].map((c) => (
            <div key={c} style={{ width: 14, height: 14, borderRadius: 7, backgroundColor: c }} />
          ))}
          <div style={{ flex: 1, textAlign: "center", fontFamily: MONO, fontSize: 18, color: "#9fb3ad", marginRight: 60 }}>
            ~/felix_challenge — make install
          </div>
        </div>
        <div style={{ position: "absolute", top: 44, left: 0, right: 0, bottom: 0, display: "flex", justifyContent: "center" }}>
          {parts.map((p) => (
            <Sequence key={p.label} name={p.label} from={p.start} durationInFrames={p.dur} layout="none">
              <Video src={staticFile("terminal.mp4")} trimBefore={p.from * fps} trimAfter={p.to * fps}
                playbackRate={p.rate} muted style={{ height: "100%" }} />
            </Sequence>
          ))}
        </div>
      </div>
      {parts.map((p) => (
        <Sequence key={p.label} name={`Caption ${p.label}`} from={p.start} durationInFrames={p.dur} layout="none">
          <Step label={p.label} rate={p.rate} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
