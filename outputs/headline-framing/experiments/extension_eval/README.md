# 크롬 확장 정확도·속도 시험 (2026-12-04, 재민)

확장 `extension/background/service-worker.js`를 **고치지 않고 그대로** Node에서 불러 실제 Gemini 무료 티어로 라벨을 받아 팀 라벨과 비교한다. `chrome.*`만 가짜로 넣는다.

## 시험 세트 (`testset.json`, `make_testset.py`, seed 42)
- **검증 30건**: 사람 라벨(훈민·재민)과 silver v5.1
- **silver**: 검증 사건이 아닌 사건 10개를 떼어 둠
  - 기사 하나 분석: 제목 100건 무작위 (애매 사례 제외), 같은 사건 다른 제목 최대 30건을 참고로
  - 사건 비교: 사건마다 최대 100건 → 사건당 LLM 1번 (338건)
- **누수 방지**: 시험 사건 26개(검증 16 + 떼어 둔 10)의 제목은 팀 예시에서 모두 뺀다 (6,308건 중 804건). 실제 뉴스는 예시에 없는 새 사건이기 때문

## 실행
```
# 저장소 맨 위 .env 에 GEMINI_API_KEY=... (git 제외됨)
node run_eval.cjs --mode single           # 기사 하나 분석, 기본 gemini-3.5-flash-lite, 130번 호출
node run_eval.cjs --mode cluster          # 사건 비교, 기본 gemini-3.5-flash, 10번 호출
node run_eval.cjs --mode single --mock    # LLM 없이 흐름만 확인
python score.py                           # results/*.jsonl 채점 → score.md
```
- 호출 사이 4.5초(single)·8초(cluster) 쉼 (무료 한도), 429면 60초 쉼. 끊겨도 다시 돌리면 이어 감
- `--model <이름>`으로 다른 모델 비교 가능

## 채점 (`score.py`)
일치율, Cohen κ, 사실 전달 vs 나머지 2분류 κ, 프레임별 정밀도·재현율, 혼동표, LLM 응답 시간(중앙값·90%), 토큰, 재요청·실패 수.
참고: 검증 30건 κ — 훈민–Claude 0.75, 재민–Claude 0.42, 훈민–재민 0.29.

## 지금까지 결과
- 확장 안 계산: 예시 고르기 기사 하나 약 4ms, 16건 묶음 약 29ms. 기사 하나 분석 프롬프트 약 1만 5천 자
- **실제 LLM 정확도는 아직 안 돌림** (API 키 필요)
