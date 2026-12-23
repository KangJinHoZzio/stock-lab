import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { NUM, TEXT } from "./fonts";
import {
  arrow,
  C,
  clock,
  color,
  fmt,
  note,
  pct,
  Stock,
  stocks,
} from "./market";

const W = 920;
const H = 760;
const AXIS = 190;
const GAP = 16;

// 봉이 하나씩 열리면서 시각, 가격, 등락률이 실제 봉 값을 따라간다
const Replay: React.FC<{ stock: Stock }> = ({ stock }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { bars, prevClose } = stock;
  const count = Math.round(
    interpolate(frame, [0.4 * fps, 3.4 * fps], [1, bars.length], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.3, 0, 0.3, 1),
    }),
  );
  const last = bars[count - 1];
  const done = count === bars.length;
  const change = done ? stock.change : last.c - prevClose;
  const rate = done ? stock.rate : (change / prevClose) * 100;
  const time = done
    ? stock.market === "OPEN"
      ? stock.tradedAt.slice(11, 16)
      : "15:30"
    : clock(Math.min(last.t + 5, 930));

  const values = bars.flatMap((b) => [b.h, b.l]).concat(prevClose);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = (max - min || 1) * 0.06;
  const y = (p: number) => ((max + pad - p) / (max - min + 2 * pad)) * H;
  const slot = (W - AXIS - GAP) / bars.length;
  const body = slot * 0.68;
  const tagY = y(last.c);

  return (
    <>
      <div
        style={{
          position: "absolute",
          left: 80,
          right: 80,
          top: 330,
          fontFamily: NUM,
          fontWeight: 600,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        <div style={{ fontSize: 210, lineHeight: 1, letterSpacing: "-0.02em" }}>
          {fmt(last.c)}
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            marginTop: 26,
            fontSize: 76,
            lineHeight: 1,
          }}
        >
          <span style={{ color: color(change) }}>
            {arrow(change)} {fmt(Math.abs(change))} {pct(rate)}
          </span>
          <span style={{ color: C.now }}>
            {Number(time.split(":")[0])}:{time.split(":")[1]}
          </span>
        </div>
      </div>
      <svg
        width={W}
        height={H}
        style={{
          position: "absolute",
          left: 80,
          top: 700,
          overflow: "visible",
        }}
      >
        <line
          x1={0}
          x2={W - AXIS}
          y1={y(prevClose)}
          y2={y(prevClose)}
          stroke={C.ink2}
          strokeWidth={3}
          strokeDasharray="14 10"
        />
        {Math.abs(y(prevClose) - tagY) > 62 ? (
          <text
            x={W}
            y={y(prevClose) + 13}
            textAnchor="end"
            fill={C.ink2}
            fontFamily={TEXT}
            fontWeight={500}
            fontSize={38}
          >
            전일 종가
          </text>
        ) : null}
        {bars.slice(0, count).map((b, i) => {
          const cx = slot * (i + 0.5);
          const top = y(Math.max(b.o, b.c));
          const height = Math.max(4, y(Math.min(b.o, b.c)) - top);
          return (
            <g key={b.t} fill={color(b.c - b.o)} stroke={color(b.c - b.o)}>
              <line x1={cx} x2={cx} y1={y(b.h)} y2={y(b.l)} strokeWidth={3} />
              <rect
                x={cx - body / 2}
                y={top}
                width={body}
                height={height}
                stroke="none"
              />
            </g>
          );
        })}
        <line
          x1={slot * (count - 0.5)}
          x2={W - AXIS}
          y1={tagY}
          y2={tagY}
          stroke={C.now}
          strokeWidth={3}
        />
        <rect
          x={W - AXIS}
          y={tagY - 30}
          width={AXIS}
          height={60}
          fill={C.now}
        />
        <text
          x={W - AXIS / 2}
          y={tagY + 15}
          textAnchor="middle"
          fill={C.base}
          fontFamily={NUM}
          fontWeight={600}
          fontSize={last.c >= 1_000_000 ? 42 : 46}
        >
          {fmt(last.c)}
        </text>
      </svg>
    </>
  );
};

export const StockScene: React.FC<{ readonly code: string }> = ({ code }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const stock = stocks.find((s) => s.code === code);
  if (!stock) throw new Error(`market.json에 ${code} 종목이 없습니다`);
  const [a, b] = note(stock);
  return (
    <AbsoluteFill
      style={{ backgroundColor: C.base, color: C.ink, fontFamily: TEXT }}
    >
      <Interactive.Div
        name="Stock name"
        style={{
          position: "absolute",
          left: 80,
          top: 190,
          fontSize: 88,
          fontWeight: 700,
          lineHeight: 1.2,
        }}
      >
        {stock.name}
      </Interactive.Div>
      <Replay stock={stock} />
      <Interactive.Div
        name="Note"
        style={{
          position: "absolute",
          left: 80,
          top: 1510,
          fontSize: 60,
          fontWeight: 700,
          lineHeight: 1.35,
          opacity: interpolate(frame, [3.4 * fps, 3.8 * fps], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
        }}
      >
        {a}
        <br />
        {b}
      </Interactive.Div>
    </AbsoluteFill>
  );
};
