# stock-lab

삼성전자, SK하이닉스, NAVER, KT&G, SK스퀘어, SK텔레콤의 시세 화면과 시황 영상 두 편을 만드는 개인 학습용 프로젝트입니다.

## 접속 주소

- 시세 화면: https://kangjinhozzio.github.io/stock-lab/
- 소개 영상(15초): https://kangjinhozzio.github.io/stock-lab/intro.html
- 둘러보기 영상(46초): https://kangjinhozzio.github.io/stock-lab/intro.html#tour

휴대폰 카메라로 QR 코드를 비추면 바로 열립니다.

| 시세 화면 | 소개 영상 |
|:---:|:---:|
| <a href="https://kangjinhozzio.github.io/stock-lab/"><img src="docs/qr.png" width="200" alt="시세 화면 접속 QR 코드"></a> | <a href="https://kangjinhozzio.github.io/stock-lab/intro.html"><img src="docs/qr-intro.png" width="200" alt="소개 영상 접속 QR 코드"></a> |

공개된 데모(`docs/`)는 2026년 12월 17일부터 23일까지 5거래일의 시세를 파일로 저장한 것이며 **실시간이 아닙니다**. 실시간 화면은 아래처럼 PC에서 실행합니다. 데모의 `관련 기사`는 만들 때 한 번 저장한 제목, 언론사, 시각, 원문 링크이며(출처: 네이버 뉴스, 각 언론사) YouTube 검색은 없습니다.

## 실시간 화면

Python 3만 있으면 됩니다.

```
python stock_server.py
```

브라우저에서 http://127.0.0.1:8765 를 엽니다. 7초마다 갱신됩니다.

오른쪽 위 "관련 기사"를 누르면 선택한 종목의 최신 기사 제목, 언론사, 시각이 나오고, 제목을 누르면 원문이 새 탭으로 열립니다. 제목에 종목명이 있는 기사를 최대 10건 보여주고, 5건이 안 되면 네이버가 같은 종목으로 분류한 다른 기사로 채웁니다. 패널 위쪽의 회사 버튼으로 종목을 바꾸면 차트도 함께 바뀝니다. 열려 있는 동안 5분마다 갱신됩니다.

## 날씨

화면 위쪽에 서울 서초동의 현재 날씨가 아이콘과 함께 나옵니다. GitHub Actions(`.github/workflows/weather.yml`)가 1시간마다 `weather.py`로 OpenWeather에서 받아 `weather` 브랜치에 저장하고, 화면은 그 파일만 읽습니다. API 키는 저장소의 Actions secrets에 `OPENWEATHER_API_KEY`로 넣으며 코드에는 적지 않습니다. 시세 데모와 달리 날씨는 계속 바뀝니다.

## 기업 공식 YouTube 영상

시세 화면의 `공식 영상` 버튼을 누르면 각 회사 홈페이지가 연결한 YouTube 채널의 최신 영상을 YouTube 플레이어로 봅니다. 영상 주소를 붙여넣어 재생할 수도 있습니다. SK스퀘어는 공식 채널이 확인되지 않아 방송사와 언론사의 일반 영상을 모아 보여줍니다. 영상은 내려받거나 저장하지 않습니다.

영상 검색은 YouTube Data API v3 키가 있을 때만 됩니다(주소 칸에 검색어 입력). 키는 파일에 적지 말고 환경 변수로 넣습니다.

```
$env:YOUTUBE_API_KEY = "발급받은 키"
python stock_server.py
```

## 영상 만들기

Node.js 22 이상이 필요합니다. 처음 한 번만 설치합니다.

```
cd market-video && npm install
cd ../race-video && npm install
```

`stock-lab` 폴더에서 실행합니다.

| 명령 | 하는 일 |
|---|---|
| `python auto_update.py` | 정규장 마감을 확인한 뒤 두 영상을 만듭니다. 휴장일과 수능일처럼 늦게 끝나는 날은 건너뜁니다 |
| `python auto_update.py --now` | 지금 시세로 바로 만듭니다 |
| `python make_demo.py 2026-12-23` | 그 거래일의 마감 데이터로 `docs/` 데모와 영상을 새로 만듭니다. 분봉이 최근 7거래일치만 제공되므로 그날부터 2거래일 안에 실행하세요 |

- `market-video/`: 시황 요약(약 39초, Remotion)
- `race-video/`: 거래대금 레이스(15초, HyperFrames)
- `intro-video/`: 서비스 소개(15초, 세로, HyperFrames). 완성본은 `docs/video/intro.mp4`, 보는 화면은 `docs/intro.html`입니다. 12월 23일 데이터로 고정되어 있어 위 명령으로 갱신되지 않습니다
- `tour-video/`: 기능 둘러보기(46초, 가로, HyperFrames). 완성본은 `docs/video/tour.mp4`입니다. 화면이 바뀌면 `capture.mjs`로 다시 찍은 뒤 렌더링합니다. 기사 제목과 YouTube 화면은 찍을 때 가립니다

## 데이터

- 시세는 네이버 증권에서 조회하며, 공식 제공 API가 아니라 언제든 막히거나 바뀔 수 있습니다.
- 종가는 KRX 정규장(15:30) 기준입니다. 거래대금(화면의 일별 막대와 레이스)은 분봉으로 계산한 근사치입니다.
- 네이버와 관련 없는 프로젝트이며, 투자 조언이 아닙니다.

## 외부 구성 요소

- IBM Plex 글꼴: SIL Open Font License 1.1 (`race-video/assets/OFL.txt`)
- GSAP, Remotion, HyperFrames: 각 프로젝트의 라이선스를 따릅니다. Remotion은 회사 규모에 따라 유료 라이선스가 필요할 수 있습니다.
