"""거래대금 레이스 데이터 갱신: python update_data.py  (이후 렌더링)

비율 = 오늘 9시부터의 누적 거래대금 / 직전 거래일 같은 시각까지의 누적 거래대금.
거래대금은 1분봉의 평균가 x 거래량으로 계산한 근사치다.
"""
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from stock_server import CODES, fetch  # noqa: E402

NEWS_NAMES = {"005930": ["삼성전자"], "000660": ["하이닉스"], "035420": ["네이버", "NAVER"], "033780": ["KT&G"],
              "402340": ["SK스퀘어"], "017670": ["SK텔레콤", "SKT"]}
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


def news(code):
    """종목명이 제목에 들어간 최신 기사 제목 하나. 없으면 None."""
    q = urllib.parse.urlencode({"q": NEWS_NAMES[code][0], "display": 20, "sort": "date"})
    items = fetch(f"https://k-skill-proxy.nomadamas.org/v1/naver-news/search?{q}", 0)["items"]
    return next((i["title"] for i in items if any(n in i["title"] for n in NEWS_NAMES[code])), None)


with ThreadPoolExecutor(len(CODES)) as ex:
    rows = list(ex.map(load, CODES))
    try:
        titles = [t for t in ex.map(news, CODES) if t]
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
times = list(range(START, last, STEP)) + [last]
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
