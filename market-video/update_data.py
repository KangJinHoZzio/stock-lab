"""영상용 시세 갱신: python update_data.py  (이후 npx remotion render 로 다시 렌더링)"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from stock_server import CODES, stock  # noqa: E402

stocks = [stock(c) for c in CODES]  # 하나라도 실패하면 중단하고 기존 파일을 유지한다
for s in stocks:
    if not s["minutes"]:
        sys.exit(f"{s['name']}: 분봉이 없습니다. 장이 열린 뒤 다시 실행하세요.")
out = HERE / "src" / "market.json"
out.write_text(json.dumps(stocks, ensure_ascii=False, indent=1), encoding="utf-8")
for s in stocks:
    print(s["name"], s["price"], s["change"], s["rate"], s["tradedAt"][:19], s["market"])
