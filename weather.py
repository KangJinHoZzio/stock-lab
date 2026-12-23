"""서울 서초동의 현재 날씨를 받아 weather.json 으로 저장한다. GitHub Actions 가 1시간마다 실행한다.

API 키는 환경 변수 OPENWEATHER_API_KEY 로만 받고, 파일이나 오류 메시지에 싣지 않는다.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = os.environ.get("OPENWEATHER_API", "https://api.openweathermap.org/data/2.5/weather")
LAT, LON = 37.49, 127.02  # 서초동. 이름으로 찾으면 다른 곳이 잡힐 수 있어 좌표로 고정한다
# 날씨 코드 -> 우리말. API 의 한국어 설명은 '튼구름', '박무'처럼 어색하다
NAMES = {511: "어는 비", 701: "옅은 안개", 711: "연기", 721: "연무", 741: "안개", 762: "화산재", 771: "돌풍", 781: "회오리바람",
         800: "맑음", 801: "구름 조금", 802: "구름 조금", 803: "구름 많음", 804: "흐림",
         500: "약한 비", 501: "비", 600: "약한 눈", 601: "눈", 602: "많은 눈"}


def name(code):
    if code in NAMES:
        return NAMES[code]
    if 611 <= code <= 616:
        return "진눈깨비"
    if 520 <= code <= 531:
        return "소나기"
    if 620 <= code <= 622:
        return "소낙눈"
    return {2: "천둥번개", 3: "이슬비", 5: "강한 비", 6: "눈", 7: "먼지"}.get(code // 100, "")


def icon(code):
    """화면(index.html)이 그릴 아이콘 이름."""
    if code == 511 or 611 <= code <= 616:
        return "sleet"
    if code >= 800:
        return "sun" if code == 800 else "part" if code <= 802 else "cloud"
    return {2: "storm", 3: "rain", 5: "rain", 6: "snow", 7: "fog"}.get(code // 100, "")


def main():
    key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    if not key:
        sys.exit("OPENWEATHER_API_KEY 가 없습니다. 저장소의 Actions secrets 에 등록하세요.")
    query = urllib.parse.urlencode({"lat": LAT, "lon": LON, "units": "metric", "appid": key})
    try:
        with urllib.request.urlopen(f"{API}?{query}", timeout=20) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"OpenWeather 오류 HTTP {e.code}" + (": 키가 틀렸거나 아직 활성화되지 않았습니다." if e.code == 401 else ""))
    except OSError:
        sys.exit("OpenWeather 에 연결하지 못했습니다.")
    m, w = d["main"], d["weather"][0]
    out = {"place": "서초동", "at": d["dt"], "temp": m["temp"], "feels": m["feels_like"],
           "humidity": m["humidity"], "text": name(w["id"]),
           "icon": icon(w["id"]), "night": w.get("icon", "").endswith("n")}
    Path("weather.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
