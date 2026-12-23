import { Composition } from "remotion";
import "./fonts";
import { DURATION, MarketVideo } from "./MarketVideo";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="MarketToday"
    component={MarketVideo}
    durationInFrames={DURATION}
    fps={30}
    width={1080}
    height={1920}
  />
);
