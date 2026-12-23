# 시황 요약 영상

6종목의 하루 시세를 약 39초로 요약하는 세로 영상입니다. Remotion으로 만듭니다. 설치와 전체 설명은 상위 폴더의 `README.md`에 있습니다.

```
npm install
python update_data.py
npx remotion render MarketToday out/market-today.mp4
```

- `update_data.py`: 네이버 증권 시세를 받아 `src/market.json`을 만듭니다. 이 파일은 저장소에 없으므로 처음 한 번 실행해야 합니다.
- `src/MarketVideo.tsx`: 장면 구성. `Opening`, `StockScene`, `Ranking` 순서입니다.
- 미리보기는 `npx remotion studio`로 엽니다. 켜져 있는 동안 같은 네트워크의 다른 기기에서도 열릴 수 있으니 다 쓰면 `Ctrl + C`로 끄세요.
