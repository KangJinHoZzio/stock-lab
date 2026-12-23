"""GitHub Pages 용 데모(docs/)를 만든다. 지정한 거래일의 마감 데이터로 화면과 두 영상을 고정한다.

python make_demo.py 2026-12-22

레이스 영상에는 기사 제목을 넣지 않는다. PC 에서 쓰는 영상과 데이터 파일은 바꾸지 않는다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
if len(sys.argv) != 2 or not re.fullmatch(r"\d{4}-\d\d-\d\d", sys.argv[1]):
    sys.exit(__doc__)
DAY = os.environ["STOCK_LAB_DATE"] = sys.argv[1]  # 아래 import 와 영상 스크립트가 이 날짜를 쓴다
from stock_server import CODES, VIDEOS, stock  # noqa: E402

HERE = Path(__file__).resolve().parent
DOCS = HERE / "docs"


# 데모에는 기사 제목을 싣지 않고 종목별 네이버 뉴스 페이지로만 연결한다
NEWS_LINK = """function loadNews(){
  const s=data[newsOf=sel],a=el('a','',`네이버 증권에서 ${s.name} 뉴스 보기`);$('#newsT').textContent=s.name+' 관련 기사';
  $('#nnote').textContent='이 데모에는 기사 목록을 싣지 않습니다. 아래 링크가 새 탭으로 열립니다.';
  a.href='https://m.stock.naver.com/domestic/stock/'+s.code+'/news';a.target='_blank';a.rel='noopener noreferrer';$('#nlist').replaceChildren(a)}
"""


def page(days):
    html = (HERE / "index.html").read_text(encoding="utf-8")
    first, last = (f"{int(d[5:7])}월 {int(d[8:])}일" for d in (days[0], days[-1]))
    label = f"데모: {first}~{last} 데이터, {last} 정규장 마감 기준. 실시간 아님"
    start = html.index("    st.textContent=ok.length?")
    html = html[:start] + f"    st.textContent={json.dumps(label, ensure_ascii=False)};" + html[html.index("\n", start):]
    start, end = html.index("async function loadNews(){"), html.index("function closeNews(){")
    html = html[:start] + NEWS_LINK + html[end:]
    for old, new, count in [
        ("fetch('/api/stocks')", "fetch('data/stocks.json')", 1),
        ("fetch('/api/videos')", "fetch('data/videos.json')", 1),
        ("`/video/${vid}.mp4", "`video/${vid}.mp4", 1),
        ("\n  setTimeout(poll,POLL)}", "}", 1),
        ("const POLL=7000,$=", "const $=", 1),
        ("갱신이 멈췄습니다(", "시세를 불러오지 못했습니다(", 1),
        ("stock_server.py가 실행 중인지 확인하세요.", "페이지를 새로고침해 보세요.", 2),
        ("ytGet({q:''}).then(", "Promise.reject().then(", 1),  # 검색은 서버와 API 키가 필요해 뺀다
        ("확인하지 못했습니다. http://127.0.0.1 주소로 여세요.", "확인하지 못했습니다. 원문 링크에서 보세요.", 1),
        ("<footer>네이버 증권 시세입니다.", "<footer>네이버 증권 시세를 파일로 저장한 개인 학습용 데모입니다.", 1),
    ]:
        if html.count(old) != count:
            raise SystemExit(f"index.html 이 바뀌어 데모로 변환할 수 없습니다: {old}")
        html = html.replace(old, new)
    if "'/api/news" in html or "fetch('/api/stocks" in html:
        raise SystemExit("데모에 서버 호출이 남아 있습니다")
    return html


def render(vid):
    """그날 데이터로 바꿔 렌더링한 뒤, 원래 데이터 파일을 수정 시각까지 되돌린다."""
    folder, out = HERE / f"{vid}-video", DOCS / f"video/{vid}.mp4"
    files = [folder / "src/market.json"] if vid == "market" else [folder / "data.json", folder / "data.js"]
    saved = [f.with_name(f.name + ".bak") for f in files if f.is_file()]
    for b in saved:
        shutil.copy2(b.with_suffix(""), b)
    run = dict(cwd=folder, check=True, timeout=300, stdout=subprocess.DEVNULL)
    node = shutil.which("node")
    try:
        subprocess.run([sys.executable, "-X", "utf8", "update_data.py"], **run)
        if vid == "market":
            subprocess.run([node, "node_modules/@remotion/cli/remotion-cli.js", "render", "MarketToday", str(out)], **run)
        else:
            data = json.loads(files[0].read_text(encoding="utf-8"))
            if (data["date"], data["end"]) != (DAY, 930):
                raise SystemExit("레이스 데이터가 지정한 날의 마감 데이터가 아닙니다")
            data["news"] = []
            files[1].write_text("window.RACE = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
            subprocess.run([node, "render.mjs", str(out)], **run)
    finally:
        for b in saved:
            b.replace(b.with_suffix(""))


def main():
    stocks = [stock(c) for c in CODES]
    if not all(s["final"] and s["days"][-1]["date"] == DAY for s in stocks):
        raise SystemExit(f"{DAY} 정규장 종가를 확정할 수 없습니다")
    for d in ("data", "video"):
        (DOCS / d).mkdir(parents=True, exist_ok=True)
    (DOCS / ".nojekyll").touch()
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(render, VIDEOS))
    videos = [{"id": v, "title": VIDEOS[v][0], "exists": True, "tradedAt": f"{DAY}T15:30", "market": "CLOSE",
               "version": int(time.time())} for v in VIDEOS]
    for name, value in (("stocks", {"stocks": stocks}), ("videos", videos)):
        (DOCS / f"data/{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    days = [d["date"] for d in stocks[0]["days"]]
    (DOCS / "index.html").write_text(page(days), encoding="utf-8", newline="\n")
    print("완료:", *days)


if __name__ == "__main__":
    main()
