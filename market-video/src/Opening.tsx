import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { NUM, TEXT } from "./fonts";
import { asOf, C, color, headline, Stock, stocks } from "./market";

const ROW = Math.min(170, 750 / stocks.length);

const Spark: React.FC<{ stock: Stock; progress: number }> = ({
  stock,
  progress,
}) => {
  const W = 480;
  const H = Math.min(110, ROW - 32);
  const v = stock.bars.flatMap((b) => [b.c]).concat(stock.prevClose);
  const lo = Math.min(...v);
  const hi = Math.max(...v);
  const x = (i: number) => (i / Math.max(1, stock.bars.length - 1)) * W;
  const y = (p: number) => 6 + ((hi - p) / (hi - lo || 1)) * (H - 12);
  const shown = stock.bars.slice(
    0,
    Math.max(1, Math.ceil(progress * stock.bars.length)),
  );
  return (
    <svg width={W} height={H} style={{ overflow: "visible" }}>
      <line
        x1={0}
        x2={W}
        y1={y(stock.prevClose)}
        y2={y(stock.prevClose)}
        stroke={C.ink2}
        strokeWidth={2}
        strokeDasharray="8 8"
      />
      <polyline
        points={shown.map((b, i) => `${x(i)},${y(b.c)}`).join(" ")}
        fill="none"
        stroke={color(stock.change)}
        strokeWidth={6}
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
};

const Rows: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = interpolate(frame, [0.5 * fps, 2.2 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.4, 0, 0.2, 1),
  });
  return (
    <div style={{ position: "absolute", left: 80, right: 80, top: 890 }}>
      {stocks.map((s) => (
        <div
          key={s.code}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            height: ROW,
            borderTop: `2px solid ${C.rule}`,
          }}
        >
          <div style={{ fontSize: 56, fontWeight: 700 }}>{s.name}</div>
          <Spark stock={s} progress={progress} />
        </div>
      ))}
    </div>
  );
};

export const Opening: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill
      style={{ backgroundColor: C.base, color: C.ink, fontFamily: TEXT }}
    >
      <Interactive.Div
        name="As of"
        style={{
          position: "absolute",
          left: 80,
          top: 230,
          fontSize: 52,
          fontWeight: 600,
          color: "#f3c14b",
          fontFamily: NUM,
        }}
      >
        {asOf}
      </Interactive.Div>
      <Interactive.Div
        name="Headline"
        style={{
          position: "absolute",
          left: 80,
          top: 330,
          fontSize: 164,
          fontWeight: 700,
          lineHeight: 1.2,
          letterSpacing: "-0.04em",
          whiteSpace: "nowrap",
          translate: interpolate(
            frame,
            [0, 0.6 * fps],
            ["0px 50px", "0px 0px"],
            {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            },
          ),
        }}
      >
        {headline[0]}
        <br />
        {headline[1]}
      </Interactive.Div>
      <Rows />
    </AbsoluteFill>
  );
};
