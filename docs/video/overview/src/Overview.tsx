import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { AbsoluteFill, useVideoConfig } from "remotion";
import { AppShot } from "./AppShot";
import { Outro } from "./Outro";
import { Terminal } from "./Terminal";
import { Title } from "./Title";
import "./fonts";

export const Overview: React.FC = () => {
  const { fps } = useVideoConfig();
  const t = linearTiming({ durationInFrames: Math.round(0.5 * fps) });
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <TransitionSeries name="Scenes">
        <TransitionSeries.Sequence name="Title" durationInFrames={Math.round(3.5 * fps)}>
          <Title />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Install" durationInFrames={Math.round(34.5 * fps)}>
          <Terminal />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={slide({ direction: "from-bottom" })} timing={t} />
        <TransitionSeries.Sequence name="Overview page" durationInFrames={Math.round(4.5 * fps)}>
          <AppShot src="app-home.jpg" url="localhost:3000" scrollTo={260}
            title="Overview" caption="Volume, tone and the story of the moment for 11 companies" />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Company page" durationInFrames={Math.round(5 * fps)}>
          <AppShot src="app-company.jpg" url="localhost:3000/company/AMZN" scrollTo={620}
            title="What has the news said about AMZN?" caption="A digest by theme where every claim cites its articles" />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Ask page" durationInFrames={Math.round(4.5 * fps)}>
          <AppShot src="app-ask.jpg" url="localhost:3000/ask" scrollTo={420}
            title="Ask anything" caption="Answers from the stored news only, with the sources listed" />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Board page" durationInFrames={Math.round(4 * fps)}>
          <AppShot src="app-board.jpg" url="localhost:3000/board" scrollTo={380}
            title="News board" caption="Every article, sorted by tone or by topic" />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Status page" durationInFrames={Math.round(4 * fps)}>
          <AppShot src="app-status.jpg" url="localhost:3000/status" scrollTo={120}
            title="Pipeline status" caption="Credits within the free plan, the data funnel and every ingestion run" />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />
        <TransitionSeries.Sequence name="Outro" durationInFrames={Math.round(3.5 * fps)}>
          <Outro />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
};
