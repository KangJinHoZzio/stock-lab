# stock-lab

삼성전자, SK하이닉스, NAVER, KT&G, SK스퀘어, SK텔레콤의 시세 화면과 시황 영상 두 편을 만드는 개인 학습용 프로젝트입니다.

공개된 데모(`docs/`)는 2026년 12월 16일부터 22일까지 5거래일의 시세를 파일로 저장한 것이며 **실시간이 아닙니다**. 실시간 화면은 아래처럼 PC에서 실행합니다.

## 실시간 화면

Python 3만 있으면 됩니다.

```
python stock_server.py
```

브라우저에서 http://127.0.0.1:8765 를 엽니다. 7초마다 갱신됩니다.

## 영상 만들기

Node.js 22 이상이 필요합니다. 처음 한 번만 설치합니다.

```
cd market-video && npm install
cd ../race-video && npm install
```

`stock-lab` 폴더에서 실행합니다.

| 명령 | 하는 일 |
|---|---|
| `python auto_update.py` | 정규장 마감을 확인한 뒤 두 영상을 만듭니다. 휴장일이면 건너뜁니다 |
| `python auto_update.py --now` | 지금 시세로 바로 만듭니다 |
| `python make_demo.py 2026-12-22` | 그 거래일의 마감 데이터로 `docs/` 데모와 영상을 새로 만듭니다 |

- `market-video/`: 시황 요약(약 39초, Remotion)
- `race-video/`: 거래대금 레이스(15초, HyperFrames)

## 데이터

- 시세는 네이버 증권에서 조회하며, 공식 제공 API가 아니라 언제든 막히거나 바뀔 수 있습니다.
- 종가는 KRX 정규장(15:30) 기준입니다. 거래대금(화면의 일별 막대와 레이스)은 분봉으로 계산한 근사치입니다.
- 네이버와 관련 없는 프로젝트이며, 투자 조언이 아닙니다.

## 외부 구성 요소

- IBM Plex 글꼴: SIL Open Font License 1.1 (`race-video/assets/OFL.txt`)
- GSAP, Remotion, HyperFrames: 각 프로젝트의 라이선스를 따릅니다. Remotion은 회사 규모에 따라 유료 라이선스가 필요할 수 있습니다.
