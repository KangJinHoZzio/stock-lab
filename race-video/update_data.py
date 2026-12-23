"""거래대금 레이스 데이터 갱신: python update_data.py  (이후 렌더링)

비율 = 오늘 9시부터의 누적 거래대금 / 직전 거래일 같은 시각까지의 누적 거래대금.
거래대금은 1분봉의 평균가 x 거래량으로 계산한 근사치다.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from stock_server import ALIASES, CODES, fetch, news  # noqa: E402

NEWS_MAX = 3  # 자막을 읽을 수 있는 속도로 흘리려면 3개가 한계다
START, STEP = 545, 5  # 9:05 부터 5분 간격


def label(m):
    return f"{m // 60:02d}{m % 60:02d}"


def cumulative(code, ymd):
    bars = fetch(f"https://api.stock.naver.com/chart/domestic/item/{code}/minute"
                 f"?startDateTime={ymd}0900&endDateTime={ymd}1530", 0)
    out, total = [], 0
    for b in bars:
        mean = (b["openPrice"] + b["highPrice"] + b["lowPrice"] + b["currentPrice"]) / 4
        total += mean * b["accumulatedTradingVolume"]
        out.append((b["localDateTime"][8:12], total))
    return out


def until(series, minute):
    """minute 직전까지 끝난 1분봉의 누적. 15:30 단일가 봉은 마감 시점(930)에 포함한다."""
    end = label(minute)
    return max((v for t, v in series if t < end or (minute == 930 and t == "1530")), default=0)


def load(code):
    live = fetch(f"https://polling.finance.naver.com/api/realtime/domestic/stock/{code}", 0)["datas"][0]
    today = live["localTradedAt"][:10]
    days = fetch(f"https://m.stock.naver.com/api/stock/{code}/price?pageSize=3&page=1", 0)
    prev = next(d["localTradedAt"] for d in days if d["localTradedAt"] < today)
    return {"code": code, "today": today, "prev": prev, "market": live["marketStatus"], "tradedAt": live["localTradedAt"],
            "a": cumulative(code, today.replace("-", "")), "b": cumulative(code, prev.replace("-", ""))}


def headline(code):
    """화면의 관련 기사 중 자막으로 쓸 제목 하나. 종목명으로 시작하고 잘리지 않은 제목만 쓴다. 없으면 None."""
    for title in (a["title"] for a in news(code)["named"]):
        body = re.sub(r"^(\s*\[[^\]]*\])+\s*", "", title)  # [단독] 같은 머리말은 빼고 본다
        if any(body.startswith(n) for n in (*ALIASES[code], CODES[code])) and not title.endswith(("...", "…")):
            return title
    return None


with ThreadPoolExecutor(len(CODES)) as ex:
    rows = list(ex.map(load, CODES))
    try:
        titles = [t for t in ex.map(headline, CODES) if t]
    except Exception as e:  # 뉴스가 없어도 영상은 만든다
        print("뉴스 조회 실패, 자막 없이 진행:", e)
        titles = []
if len({(r["today"], r["prev"]) for r in rows}) != 1:
    sys.exit("종목마다 거래일이 달라 비교할 수 없습니다.")

last = max(int(t[:2]) * 60 + int(t[2:]) for r in rows for t, _ in r["a"])  # 진행 중인 마지막 분은 뺀다
if last >= 930 or rows[0]["market"] != "OPEN":
    last = 930
if last <= START:
    sys.exit("9시 5분이 지난 뒤에 실행하세요.")
# 새해 첫 거래일은 10시에 연다. 개장 시각이 다른 두 날은 초반 비율이 수십 배로 튀므로 늦은 개장 1시간 뒤부터 비교한다
opens = [int(r[k][0][0][:2]) * 60 + int(r[k][0][0][2:]) for r in rows for k in "ab" if r[k]]
start = START if max(opens) - min(opens) < 30 else max(opens) + 60
times = [m for m in [*range(start, last, STEP), last] if all(until(r[k], m) for r in rows for k in "ab")]
if not times:
    sys.exit("직전 거래일과 비교할 거래가 없는 종목이 있습니다.")
data = {
    "date": rows[0]["today"], "prev": rows[0]["prev"], "end": last,
    "market": rows[0]["market"], "tradedAt": max(r["tradedAt"] for r in rows), "times": times, "news": list(dict.fromkeys(titles))[:NEWS_MAX],
    "series": [{"name": CODES[r["code"]],
                "amount": [round(until(r["a"], m) / 1e8, 2) for m in times],
                "ratio": [round(until(r["a"], m) / until(r["b"], m), 4) for m in times]} for r in rows],
}
text = json.dumps(data, ensure_ascii=False)
(HERE / "data.json").write_text(text, encoding="utf-8")
(HERE / "data.js").write_text("window.RACE = " + text.replace("</", "<\\/") + ";\n", encoding="utf-8")
print(data["date"], "vs", data["prev"], label(last), data["market"], "시점", len(times))
for s in data["series"]:
    print(s["name"], s["amount"][-1], "억", s["ratio"][-1])
print(*data["news"], sep="\n")
