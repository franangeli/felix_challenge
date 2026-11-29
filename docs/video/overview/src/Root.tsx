import { Composition } from "remotion";
import { Overview } from "./Overview";

// 3.5 + 34.5 + 4.5 + 5 + 4.5 + 4 + 4 + 3.5 s of scenes minus 7 transitions of 0.5 s = 60.5 s.
export const RemotionRoot: React.FC = () => {
  return (
    <Composition id="Overview" component={Overview} durationInFrames={1815} fps={30} width={1920} height={1080} />
  );
};
