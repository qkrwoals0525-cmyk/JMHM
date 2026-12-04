# 아티팩트 대시보드 (공식 대시보드, D-009)

훈민이 앞으로 쓰기로 한 대시보드다. Claude 앱의 데이터 대시보드 아티팩트로 만들어져 있다.

- 링크: https://claude.ai/artifact/CymgyktmyCkR6gjNMxipNQ (지금은 훈민만 열 수 있음. 팀원이 보려면 훈민이 공유해야 함)
- `index.html`: 아티팩트 페이지 원본 (사본). 아티팩트 안에서 `files/index.html`로 저장돼 있다.
- `headlines.csv`: 아티팩트에 올린 데이터. `scripts/build_artifact_csv.py`로 만든다.

## 구성
- 사건 카드 목록 → 누르면 언론사 12곳 제목을 프레임 색과 함께 보여줌
- 주 선택 (지금은 4주 전체 / 1~4주 버튼을 HTML에 직접 넣어 둠)
- 제목마다 메인·서브 프레임, 메인 근거, "자동"(걸러냄·유사 제목), v3와 달라졌으면 "v3: …"
- "프레임은 이렇게 나눴어요": 코드북 v4 요약

## 새 주를 더할 때
1. 새 세션에서 한 주씩 라벨링 (README 순서, D-009)
2. `silver_4w/labels_silver_4w.csv`, `events_4w.csv`에 행 추가
3. `python outputs/headline-framing/scripts/build_artifact_csv.py`
4. Claude에게 이 CSV를 아티팩트 데이터로 다시 올려 달라고 하기 (주 버튼도 같이 늘려야 함. 주 카드 방식으로 바꾸면 자동)

## CSV 열
id, week, eid, event, keywords, basefact, date, outlet, outlet_type, headline, frame(v4 메인), sub(v4 서브), evidence(메인 근거), method(Claude/걸러냄/유사 제목), frame_v3(있을 때만)
