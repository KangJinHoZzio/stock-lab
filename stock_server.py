"""주요 종목 실시간 시세 화면. 실행: python stock_server.py  ->  http://127.0.0.1:8765

과거 종가 주의: 네이버 일봉의 closePrice 는 시간외(~20:00) 마지막 가격이다.
정규장(15:30) 종가는 '다음 거래일 가격 - 다음 거래일 전일대비'로 구한다.
"""
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CODES = {"005930": "삼성전자", "000660": "SK하이닉스", "035420": "NAVER", "033780": "KT&G",
         "402340": "SK스퀘어", "017670": "SK텔레콤"}
# 기사 제목에서 종목을 알아보는 이름
ALIASES = {"005930": ["삼성전자"], "000660": ["하이닉스"], "035420": ["네이버", "NAVER"], "033780": ["KT&G"],
           "402340": ["SK스퀘어"], "017670": ["SK텔레콤", "SKT"]}
NEWS_MAX, NEWS_MIN = 10, 5
DAYS = 5
PAGE = Path(__file__).with_name("index.html")
HERE = Path(__file__).resolve().parent
# id: (이름, 영상 파일, 그 영상을 만든 시세 파일)
VIDEOS = {
    "market": ("시황 요약", HERE / "market-video/out/market-today.mp4", HERE / "market-video/src/market.json"),
    "race": ("거래대금 레이스", HERE / "race-video/renders/race.mp4", HERE / "race-video/data.json"),
}

_cache = {}
_locks = {}
_guard = threading.Lock()


AS_OF = os.environ.get("STOCK_LAB_DATE")  # 2026-12-22 처럼 주면 그날 정규장 마감 상태를 돌려준다(데모 제작용)


def fetch(url, ttl):
    return fetch_as_of(url) if AS_OF else fetch_live(url, ttl)


def fetch_as_of(url):
    """지난 거래일의 일봉으로 '그날 마감 직후'의 응답을 만든다. 분봉은 주소에 날짜가 있어 그대로 쓴다."""
    if "/price?" in url:
        rows = fetch_live(url.split("?")[0] + "?pageSize=60&page=1", 300)
        return [r for r in rows if r["localTradedAt"] <= AS_OF]
    if "/realtime/" not in url:
        return fetch_live(url, 300)
    code = url.rsplit("/", 1)[1]
    row = fetch_as_of(f"https://m.stock.naver.com/api/stock/{code}/price?")[0]
    if row["localTradedAt"] != AS_OF:
        raise ValueError(f"{AS_OF} 은 거래일이 아닙니다")
    live = {k + "Raw": str(row[k]).replace(",", "") for k in (
        "closePrice", "compareToPreviousClosePrice", "fluctuationsRatio",
        "openPrice", "highPrice", "lowPrice", "accumulatedTradingVolume")}
    return {"datas": [{**live, "marketStatus": "CLOSE", "localTradedAt": AS_OF + "T15:30:00+09:00"}]}


def fetch_live(url, ttl):
    """TTL 캐시. 같은 URL 은 동시에 한 번만 요청한다. 실패는 그대로 올린다."""
    with _guard:
        lock = _locks.setdefault(url, threading.Lock())
    with lock:
        hit = _cache.get(url)
        if hit and time.monotonic() - hit[0] < ttl:
            return hit[1]
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        _cache[url] = (time.monotonic(), data)
        return data


def num(s):
    return int(float(str(s).replace(",", "")))


def daily_closes(rows, live_date, price, change):
    """정규장 종가 [(날짜, 종가)] 를 오래된 순으로 돌려준다. 마지막은 현재가."""
    rows = [r for r in rows if r["localTradedAt"] <= live_date]
    out = [(live_date, price)]
    prev_close = price - change
    for r in rows:
        if r["localTradedAt"] == live_date:
            continue
        out.append((r["localTradedAt"], prev_close))
        # 이 날의 기준가(= 그 전 거래일 정규장 종가)
        prev_close = num(r["closePrice"]) - num(r["compareToPreviousClosePrice"])
    return out[::-1]


def traded_value(code, date):
    """지난 거래일의 정규장 거래대금(1분봉 가격 x 거래량의 합, 근사치). 받지 못하면 None."""
    ymd = date.replace("-", "")
    try:
        bars = fetch(
            f"https://api.stock.naver.com/chart/domestic/item/{code}/minute"
            f"?startDateTime={ymd}0900&endDateTime={ymd}1530", 43200)  # 지난 날은 바뀌지 않는다
        return sum(num(b["currentPrice"]) * num(b["accumulatedTradingVolume"]) for b in bars
                   if "0900" <= b["localDateTime"][8:12] <= "1530") or None
    except Exception:  # 거래대금이 없어도 시세는 보여준다
        return None


def stock(code):
    live = fetch(f"https://polling.finance.naver.com/api/realtime/domestic/stock/{code}", 5)["datas"][0]
    price = num(live["closePriceRaw"])
    change = num(live["compareToPreviousClosePriceRaw"])
    traded = live["localTradedAt"]
    date = traded[:10]
    ymd = date.replace("-", "")
    bars = fetch(
        f"https://api.stock.naver.com/chart/domestic/item/{code}/minute"
        f"?startDateTime={ymd}0900&endDateTime={ymd}1530", 20)
    bars = [b for b in bars if "0900" <= b["localDateTime"][8:12] <= "1530"]
    # [시각, 종가, 시가, 고가, 저가, 거래량]
    minutes = [[b["localDateTime"][8:12], num(b["currentPrice"]), num(b["openPrice"]),
                num(b["highPrice"]), num(b["lowPrice"]), num(b["accumulatedTradingVolume"])]
               for b in bars]
    rate, high, low = float(live["fluctuationsRatioRaw"]), num(live["highPriceRaw"]), num(live["lowPriceRaw"])
    volume, opened = num(live["accumulatedTradingVolumeRaw"]), num(live["openPriceRaw"])
    # 네이버는 15:30 이 지나도 한동안 OPEN 을 보내므로, 15:30 단일가 체결이 있으면 마감으로 본다
    # 평소 15:20~15:29 는 종가 단일가 접수라 분봉이 없다. 거래가 있으면 수능일처럼 늦게 끝나는 날이다
    late = sum("1520" <= m[0] < "1530" and m[5] > 0 for m in minutes) >= 3
    final = not late and bool(minutes) and minutes[-1][0] == "1530" and (live["marketStatus"] != "OPEN" or traded[11:16] >= "15:30")
    if final:  # 마감 후에는 시간외 가격이 섞이지 않게 15:30 단일가를 종가로 확정한다
        prev_close = price - change
        price = minutes[-1][1]
        change = price - prev_close
        rate = round(change / prev_close * 100, 2)
        high, low = max(m[3] for m in minutes), min(m[4] for m in minutes)
        volume = sum(m[5] for m in minutes)
        opened = minutes[0][2]  # 일봉의 시가에는 NXT 장전 거래가 섞이므로 정규장 첫 분봉의 시가를 쓴다
        traded = date + "T15:30:00+09:00"  # 시간외 체결 시각이 아니라 종가의 시각
    rows = fetch(f"https://m.stock.naver.com/api/stock/{code}/price?pageSize={DAYS + 3}&page=1", 300)
    closes = daily_closes(rows, date, price, change)
    days = [
        {"date": d, "close": c, "change": c - p, "rate": round((c - p) / p * 100, 2)}
        for (_, p), (d, c) in zip(closes, closes[1:])
    ][-DAYS:]
    for d in days:
        d["value"] = sum(m[1] * m[5] for m in minutes) if d["date"] == date else traded_value(code, d["date"])
    return {
        "code": code, "name": CODES[code], "price": price, "change": change,
        "rate": rate, "prevClose": price - change,
        "open": opened, "high": high,
        "low": low, "volume": volume,
        "market": "CLOSE" if final else live["marketStatus"], "final": final, "late": late, "tradedAt": traded, "days": days, "minutes": minutes,
    }


def safe_stock(code):
    try:
        return stock(code)
    except Exception as e:  # 한 종목 실패가 다른 종목을 막지 않게 하고, 오류는 화면에 보인다
        return {"code": code, "name": CODES[code], "error": f"{type(e).__name__}: {e}"}


def news(code):
    """종목 뉴스의 제목, 언론사, 시각, 링크만 돌려준다. 본문은 저작권이 있어 내보내지 않는다.

    네이버의 종목 분류에는 이름만 스친 기사가 많아 제목에 종목명이 있는 기사(named)를 먼저 고르고,
    그 수가 NEWS_MIN 보다 적으면 나머지 최신 기사(other)로 채운다.
    """
    groups = fetch_live(f"https://m.stock.naver.com/api/news/stock/{code}?pageSize=60&page=1", 60)  # 60건이 상한
    named, other, seen = [], [], set()
    for g in groups:
        for a in g["items"][:1]:  # 같은 사건을 다룬 기사 묶음의 대표 기사
            title = html.unescape(a.get("titleFull") or a["title"]).strip()
            office, article, t = a["officeId"], a["articleId"], a["datetime"]
            if not title or title in seen or not (office + article + t).isdigit():
                continue
            seen.add(title)
            (named if any(n in title for n in ALIASES[code]) else other).append({
                "title": title, "press": html.unescape(a["officeName"]),
                "at": f"{t[:4]}-{t[4:6]}-{t[6:8]}T{t[8:10]}:{t[10:12]}",
                "url": f"https://n.news.naver.com/mnews/article/{office}/{article}"})
    named = named[:NEWS_MAX]
    return {"named": named, "other": other[:max(0, NEWS_MIN - len(named))]}


YOUTUBE_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()  # 서버에서만 쓰고 응답이나 오류에 싣지 않는다
YOUTUBE_API = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_ERRORS = {"quotaExceeded": "오늘 YouTube 검색 한도를 모두 썼습니다. 영상 주소를 직접 입력해 주세요.",
                  "keyInvalid": "YouTube API 키가 올바르지 않습니다.", "badRequest": "YouTube API 키나 요청이 올바르지 않습니다."}


def youtube_search(q):
    """다른 사이트에 삽입할 수 있는 공개 영상의 정보만 돌려준다. 영상 파일은 받거나 저장하지 않는다."""
    hit = _cache.get(("youtube", q))
    if hit and time.monotonic() - hit[0] < 600:  # 검색은 하루 사용 한도가 작다
        return hit[1]
    params = urllib.parse.urlencode({"part": "snippet", "type": "video", "videoEmbeddable": "true", "maxResults": 12,
                                     "regionCode": "KR", "relevanceLanguage": "ko", "q": q})
    req = urllib.request.Request(f"{YOUTUBE_API}?{params}", headers={"X-Goog-Api-Key": YOUTUBE_KEY})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            items = json.load(r)["items"]
    except urllib.error.HTTPError as e:
        try:
            reason = json.load(e)["error"]["errors"][0]["reason"]
        except Exception:
            reason = ""
        raise RuntimeError(YOUTUBE_ERRORS.get(reason, f"YouTube 검색이 실패했습니다(HTTP {e.code} {reason}).")) from None
    except OSError:
        raise RuntimeError("YouTube 에 연결하지 못했습니다.") from None
    out = []
    for i in items:
        s, vid = i["snippet"], i["id"].get("videoId", "")
        if re.fullmatch(r"[\w-]{11}", vid, re.ASCII):
            out.append({"id": vid, "title": html.unescape(s["title"]), "channel": html.unescape(s["channelTitle"]),
                        "channelId": s["channelId"], "publishedAt": s["publishedAt"]})
    _cache[("youtube", q)] = (time.monotonic(), out)
    return out


def video_info(vid):
    """영상 유무와 기준 시각. 시세 파일이 영상보다 새것이면 기준 시각을 알 수 없으므로 비운다."""
    title, video, source = VIDEOS[vid]
    info = {"id": vid, "title": title, "exists": video.is_file(), "tradedAt": None, "market": None}
    if not info["exists"]:
        return info
    made = video.stat().st_mtime
    info["version"] = int(made)
    if source.is_file() and source.stat().st_mtime <= made:
        data = json.loads(source.read_text(encoding="utf-8"))
        if vid == "race":
            info["tradedAt"] = f"{data['date']}T{data['end'] // 60:02d}:{data['end'] % 60:02d}"
            info["market"] = "CLOSE" if data["end"] == 930 else "OPEN"
        else:
            info["tradedAt"] = max(s["tradedAt"] for s in data)
            info["market"] = "OPEN" if any(s["market"] == "OPEN" for s in data) else "CLOSE"
    return info


def byte_range(header, size):
    """Range 헤더 -> (시작, 끝). 범위 요청이 아니면 None, 만족할 수 없으면 ValueError."""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", header or "")
    if not m or m.groups() == ("", ""):
        return None
    a, b = m.groups()
    if a == "":
        start, end = max(0, size - int(b)), size - 1
    else:
        start, end = int(a), min(int(b), size - 1) if b else size - 1
    if start > end or start >= size:
        raise ValueError
    return start, end


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif path == "/api/stocks":
            with ThreadPoolExecutor(len(CODES)) as ex:
                body = {"stocks": list(ex.map(safe_stock, CODES))}
            self.reply(200, "application/json; charset=utf-8",
                       json.dumps(body, ensure_ascii=False).encode())
        elif (m := re.fullmatch(r"/api/news/(\d{6})", path)) and m[1] in CODES:
            try:
                status, body = 200, news(m[1])
            except Exception as e:
                status, body = 502, {"error": f"{type(e).__name__}: {e}"}
            self.reply(status, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())
        elif path == "/api/videos" and "q" in (query := urllib.parse.parse_qs(self.path.partition("?")[2], True)):
            # q 가 있으면 YouTube 검색, 없으면 아래의 시황 영상 목록. 빈 q 는 검색을 쓸 수 있는지만 묻는다
            q, body, status = query["q"][0].strip()[:100], {"enabled": bool(YOUTUBE_KEY), "videos": []}, 200
            if self.headers.get("Sec-Fetch-Site") == "cross-site":  # 다른 사이트가 검색 한도를 쓰지 못하게 한다
                status, body = 403, {"error": "이 페이지에서만 검색할 수 있습니다."}
            elif q and YOUTUBE_KEY:
                try:
                    body["videos"] = youtube_search(q)
                except Exception as e:
                    status, body = 502, {"error": str(e) if isinstance(e, RuntimeError) else "YouTube 응답을 읽지 못했습니다."}
            self.reply(status, "application/json; charset=utf-8", json.dumps(body, ensure_ascii=False).encode())
        elif path == "/api/videos":
            self.reply(200, "application/json; charset=utf-8",
                       json.dumps([video_info(v) for v in VIDEOS], ensure_ascii=False).encode())
        elif (m := re.fullmatch(r"/video/(\w+)\.mp4", path)) and m[1] in VIDEOS and VIDEOS[m[1]][1].is_file():
            self.send_video(VIDEOS[m[1]][1])
        else:
            self.reply(404, "text/plain; charset=utf-8", b"not found")

    def send_video(self, video):
        with video.open("rb") as f:
            size = f.seek(0, 2)
            try:
                part = byte_range(self.headers.get("Range"), size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            start, end = part or (0, size - 1)
            self.send_response(206 if part else 200)
            if part:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            f.seek(start)
            left = end - start + 1
            try:
                while left and (chunk := f.read(min(left, 1 << 16))):
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except ConnectionError:
                self.close_connection = True  # 탐색하거나 닫으면 브라우저가 연결을 끊는다

    def reply(self, status, ctype, body):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
