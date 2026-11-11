# 팀 프로젝트 — Claude 작업 규칙

이 저장소는 두 사람이 각자의 Claude(Claude Code / Cowork)로 함께 작업한다.
서로의 진행 상황을 놓치지 않도록 **모든 공유 컨텍스트는 `context/` 폴더**에 있다.

## 작업 시작할 때 (반드시)
1. `git pull --rebase --autostash` 로 최신 상태를 받는다. (또는 `bash scripts/ctx-sync.sh pull`)
2. 다음 순서로 읽는다.
   - `context/STATUS.md` — 현재 상태, 담당자별 진행 중인 일, 다음 할 일
   - `context/DECISIONS.md` — 합의된 결정. **여기 적힌 내용을 임의로 뒤집지 않는다.** 바꿔야 하면 사용자에게 먼저 묻는다.
   - `context/logs/` 에서 최근 파일 3~5개 (파일명 날짜순) — 특히 **상대 팀원의 로그**
3. 사용자에게 "지난 작업 이후 바뀐 점"을 3~5줄로 요약해 준 뒤 작업을 시작한다.

## 작업 중
- 다른 팀원이 STATUS.md에서 "진행 중"으로 잡아 둔 일은 건드리지 않는다. 필요하면 사용자에게 알린다.
- 중요한 방향 결정이 나오면 바로 `context/DECISIONS.md` 에 추가한다.

## 작업 끝낼 때 (반드시)
1. `context/logs/YYYY-MM-DD_HHMM_<이름>.md` 새 파일로 이번 세션 로그를 쓴다. (양식: `context/logs/_TEMPLATE.md`)
   - 이름은 `git config user.name` 값을 쓴다.
   - 기존 로그 파일은 수정하지 않는다 (충돌 방지).
2. `context/STATUS.md` 에서 **자기 섹션만** 갱신하고, 공통 "다음 할 일"을 정리한다.
3. `bash scripts/ctx-sync.sh push "context: <한 줄 요약>"` 으로 커밋·푸시한다.

## 파일 규칙
- 원본 데이터: `data/`, 분석 결과·산출물: `outputs/`
- 50MB 넘는 파일은 커밋하지 말고 공유 드라이브 링크를 STATUS.md에 적는다.
- API 키·비밀번호는 절대 커밋하지 않는다 (`.env` 는 .gitignore 처리됨).
