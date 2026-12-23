import {
  AbsoluteFill,
  Easing,
  Interactive,
  interpolate,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { NUM, TEXT } from "./fonts";
import { asOf, C, color, fmt, pct, stocks } from "./market";

const ROW = 940 / stocks.length;
const k = Math.min(1, 0.4 + ROW / 392); // 줄이 좁아지면 글자와 막대를 함께 줄인다

const Bars: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sorted = [...stocks].sort((a, b) => b.rate - a.rate);
  const lo = Math.min(0, ...sorted.map((s) => s.rate));
  const hi = Math.max(0, ...sorted.map((s) => s.rate));
  const x = (r: number) => ((r - lo) / (hi - lo || 1)) * 920;
  return (
    <div style={{ position: "absolute", left: 80, width: 920, top: 600 }}>
      {sorted.map((s, i) => {
        const p = interpolate(
          frame,
          [(0.4 + i * 0.15) * fps, (1.2 + i * 0.15) * fps],
          [0, 1],
          {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          },
        );
        const w = Math.abs(x(s.rate) - x(0)) * p;
        return (
          <div key={s.code} style={{ height: ROW }}>
            <div
              style={{
                display: "flex",
                alignItems: "baseline",
                justifyContent: "space-between",
              }}
            >
              <span style={{ fontSize: 60 * k, fontWeight: 700 }}>
                {s.name}
              </span>
              <span style={{ fontFamily: NUM, fontWeight: 600 }}>
                <span
                  style={{ fontSize: 48 * k, color: C.ink2, marginRight: 28 }}
                >
                  {fmt(s.price)}원
                </span>
                <span
                  style={{
                    fontSize: 88 * k,
                    lineHeight: 1.2,
                    color: color(s.rate),
                  }}
                >
                  {pct(s.rate)}
                </span>
              </span>
            </div>
            <div
              style={{
                position: "relative",
                height: 40 * k * k,
                marginTop: 6 * k,
              }}
            >
              <div
                style={{
                  position: "absolute",
                  height: 40 * k * k,
                  width: w,
                  left: s.rate < 0 ? x(0) - w : x(0),
                  backgroundColor: color(s.rate),
                }}
              />
              <div
                style={{
                  position: "absolute",
                  left: x(0) - 2,
                  top: -8 * k,
                  width: 4,
                  height: 40 * k * k + 16 * k,
                  backgroundColor: C.ink2,
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};

export const Ranking: React.FC = () => (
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
      name="Title"
      style={{
        position: "absolute",
        left: 80,
        top: 320,
        fontSize: 120,
        fontWeight: 700,
        letterSpacing: "-0.04em",
      }}
    >
      등락률 순위
    </Interactive.Div>
    <Bars />
    <Interactive.Div
      name="Source"
      style={{
        position: "absolute",
        left: 80,
        top: 1580,
        fontSize: 38,
        fontWeight: 500,
        lineHeight: 1.5,
        color: "#93a9aa",
      }}
    >
      전일 정규장 종가 대비. 자료: 네이버 증권
      <br />
      투자 조언이 아닙니다
    </Interactive.Div>
  </AbsoluteFill>
);
