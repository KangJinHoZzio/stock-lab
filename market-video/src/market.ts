import raw from "./market.json";

export const C = {
  base: "#0f1c1f",
  rule: "#294047",
  ink: "#e8f0ee",
  ink2: "#93a9aa",
  up: "#ff6b61",
  down: "#62a8ff",
  now: "#f3c14b",
};

export type Bar = {
  t: number;
  o: number;
  h: number;
  l: number;
  c: number;
};
export type Stock = {
  code: string;
  name: string;
  price: number;
  change: number;
  rate: number;
  prevClose: number;
  high: number;
  low: number;
  market: string;
  tradedAt: string;
  bars: Bar[];
};

const OPEN = 540;
const CLOSE = 930;
const toMin = (h: string, m: string) => Number(h) * 60 + Number(m);

// 1분 시세를 5분봉으로 묶고 마지막 봉에 현재가를 반영한다 (웹 화면과 같은 규칙)
const toBars = (s: (typeof raw)[number]): Bar[] => {
  const map = new Map<number, Bar>();
  const add = (min: number, o: number, h: number, l: number, c: number) => {
    const t = OPEN + Math.floor((min - OPEN) / 5) * 5;
    const b = map.get(t);
    if (b) {
      b.h = Math.max(b.h, h);
      b.l = Math.min(b.l, l);
      b.c = c;
    } else {
      map.set(t, { t, o, h, l, c });
    }
  };
  for (const m of s.minutes) {
    const [time, c, o, h, l] = m as [string, number, number, number, number];
    add(toMin(time.slice(0, 2), time.slice(2)), o, h, l, c);
  }
  const now = Math.min(
    toMin(s.tradedAt.slice(11, 13), s.tradedAt.slice(14, 16)),
    CLOSE,
  );
  add(now, s.price, s.price, s.price, s.price);
  return [...map.values()].sort((a, b) => a.t - b.t);
};

export const stocks: Stock[] = raw.map((s) => ({ ...s, bars: toBars(s) }));
export const fmt = (n: number) => n.toLocaleString("ko-KR");
export const pct = (r: number) => `${r > 0 ? "+" : ""}${r.toFixed(2)}%`;
export const color = (n: number) => (n > 0 ? C.up : n < 0 ? C.down : C.ink2);
export const arrow = (n: number) => (n > 0 ? "▲" : n < 0 ? "▼" : "");
export const clock = (m: number) =>
  `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`;

export const isOpen = stocks.some((s) => s.market === "OPEN");
const at = stocks
  .map((s) => s.tradedAt)
  .sort()
  .at(-1) as string;
export const asOf = `${Number(at.slice(5, 7))}월 ${Number(at.slice(8, 10))}일 ${
  isOpen
    ? `${clock(toMin(at.slice(11, 13), at.slice(14, 16)))} 장중`
    : "정규장 마감"
}`;

export const headline = (() => {
  const ups = stocks.filter((s) => s.change > 0);
  const downs = stocks.filter((s) => s.change < 0);
  const n = stocks.length;
  const all = `${["네", "다섯", "여섯", "일곱", "여덟"][n - 4] ?? `${n}개`} 종목`;
  if (ups.length === n) return [all, "모두 상승"];
  if (downs.length === n) return [all, "모두 하락"];
  if (downs.length === 1 && ups.length === n - 1)
    return [`${downs[0].name}만`, "하락"];
  if (ups.length === 1 && downs.length === n - 1)
    return [`${ups[0].name}만`, "상승"];
  return [`상승 ${ups.length}종목`, `하락 ${downs.length}종목`];
})();

// 고가와 저가 중 현재가에서 더 먼 쪽을 설명한다
export const note = (s: Stock) => {
  const fromHigh = ((s.high - s.price) / s.high) * 100;
  const fromLow = ((s.price - s.low) / s.low) * 100;
  return fromHigh >= fromLow
    ? [`장중 고가 ${fmt(s.high)}원보다`, `${fromHigh.toFixed(1)}% 낮은 가격`]
    : [`장중 저가 ${fmt(s.low)}원보다`, `${fromLow.toFixed(1)}% 높은 가격`];
};
