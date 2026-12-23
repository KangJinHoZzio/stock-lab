import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { slide } from "@remotion/transitions/slide";
import { Fragment } from "react";
import { AbsoluteFill } from "remotion";
import { stocks } from "./market";
import { Opening } from "./Opening";
import { Ranking } from "./Ranking";
import { StockScene } from "./StockScene";

const OPENING = 105;
const SCENE = 165;
const SLIDE = 12;

// 종목 수만큼 장면이 늘고, 장면 사이 전환만큼 겹친다
export const DURATION = OPENING + (stocks.length + 1) * (SCENE - SLIDE);

const next = (
  <TransitionSeries.Transition
    presentation={slide({ direction: "from-bottom" })}
    timing={linearTiming({ durationInFrames: SLIDE })}
  />
);

export const MarketVideo: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#0f1c1f" }}>
    <TransitionSeries>
      <TransitionSeries.Sequence name="Opening" durationInFrames={OPENING}>
        <Opening />
      </TransitionSeries.Sequence>
      {stocks.map((s) => (
        <Fragment key={s.code}>
          {next}
          <TransitionSeries.Sequence name={s.name} durationInFrames={SCENE}>
            <StockScene code={s.code} />
          </TransitionSeries.Sequence>
        </Fragment>
      ))}
      {next}
      <TransitionSeries.Sequence name="Ranking" durationInFrames={SCENE}>
        <Ranking />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  </AbsoluteFill>
);
