"""장 마감 후 두 영상을 다시 만든다. 작업 스케줄러가 평일 15:40 에 실행한다.

python auto_update.py          마감을 확인한 뒤 제작 (휴장일이면 아무것도 하지 않음)
python auto_update.py --now    장중이라도 지금 시세로 바로 제작
기록: auto_update.log
"""
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True
from stock_server import CODES, VIDEOS, stock  # noqa: E402

HERE = Path(__file__).resolve().parent
LOG = HERE / "auto_update.log"
KST = timezone(timedelta(hours=9))
WAIT_MINUTES = 40


def now_kst():
    return datetime.now(KST)


def log(msg):
    line = f"{now_kst():%Y-%m-%d %H:%M:%S} {msg}"
    if sys.stdout:  # pythonw 로 실행하면 표준 출력이 없다
        print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(args, cwd):
    r = subprocess.run(args, cwd=cwd, env={**os.environ, "PYTHONUTF8": "1"}, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode:
        raise RuntimeError(f"{Path(args[1]).name} 종료 코드 {r.returncode}\n"
                           + r.stdout.decode("utf-8", "replace")[-1500:])


def swap(new, target):
    """완성된 파일만 교체한다. 재생 중이라 잠겨 있으면 잠시 뒤 다시 시도한다."""
    for _ in range(60):
        try:
            os.replace(new, target)
            return
        except PermissionError:
            time.sleep(2)
    raise RuntimeError(f"{target.name} 파일이 계속 사용 중이라 교체하지 못했습니다")


def build(vid):
    title, target, _ = VIDEOS[vid]
    folder = HERE / f"{vid}-video"
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node 를 찾을 수 없습니다")
    python = str(Path(sys.executable).with_name("python.exe")) if os.name == "nt" else sys.executable
    new = target.with_name("new-" + target.name)
    target.parent.mkdir(exist_ok=True)
    run([python, str(folder / "update_data.py")], folder)
    if vid == "market":
        run([node, "node_modules/@remotion/cli/remotion-cli.js", "render", "MarketToday", str(new)], folder)
    else:
        run([node, "render.mjs", str(new)], folder)
    if not new.is_file() or new.stat().st_size < 100_000:
        raise RuntimeError("렌더링 결과 파일이 비정상입니다")
    swap(new, target)
    log(f"완료: {title} ({target.stat().st_size / 1e6:.1f} MB)")


def wait_for_close():
    """오늘 정규장 종가가 모든 종목에서 확정되면 True, 만들 필요가 없으면 False."""
    deadline = time.monotonic() + WAIT_MINUTES * 60
    while True:
        now = now_kst()
        if now.hour * 60 + now.minute < 930:
            log("아직 정규장이 끝나지 않아 건너뜁니다")
            return False
        try:
            stocks = [stock(c) for c in CODES]
            if any(s["tradedAt"][:10] != f"{now:%Y-%m-%d}" for s in stocks):
                log("오늘 거래가 없어 건너뜁니다(휴장일)")
                return False
            if any(s["late"] for s in stocks):
                log("정규장이 15:30 이후에 끝나는 날(수능일 등)이라 건너뜁니다")
                return False
            if all(s["final"] for s in stocks):
                return True
            reason = "종가가 아직 확정되지 않았습니다"
        except Exception as e:
            reason = f"시세 조회 실패({type(e).__name__}: {e})"
        if time.monotonic() > deadline:
            raise RuntimeError(f"{WAIT_MINUTES}분 동안 기다렸지만 만들지 못했습니다. {reason}")
        time.sleep(60)


def main():
    if "--now" not in sys.argv and not wait_for_close():
        return 0
    failed = 0
    for vid in VIDEOS:
        for attempt in (1, 2):
            try:
                build(vid)
                break
            except Exception as e:
                log(f"실패({attempt}/2): {VIDEOS[vid][0]}: {e}")
        else:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        log(f"중단: {e}")
        sys.exit(1)
