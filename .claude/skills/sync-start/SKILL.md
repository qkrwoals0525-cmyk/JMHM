---
name: sync-start
description: 팀 프로젝트 작업을 시작할 때 GitHub에서 최신 컨텍스트를 받고 팀원의 진행 상황을 요약한다. "/sync-start", "작업 시작", "최신 받아와", "팀원 뭐 했어" 같은 요청에 사용.
---

# 작업 시작 동기화

1. 저장소 루트에서 `bash scripts/ctx-sync.sh pull` 실행.
   - 충돌이 나면 멈추고 충돌 파일과 양쪽 내용을 사용자에게 보여 준 뒤 어떻게 합칠지 묻는다.
2. `git config user.name` 으로 내 이름을 확인한다.
3. 읽기:
   - `context/STATUS.md`
   - `context/DECISIONS.md`
   - `context/logs/` 최근 파일 3~5개 (내 이름이 아닌 로그 우선)
4. 사용자에게 다음 형식으로 짧게 보고:
   - **팀원이 새로 한 일** (마지막 내 로그 이후)
   - **새 결정 사항**
   - **나에게 온 요청 / 막힌 점**
   - **오늘 내가 이어서 하면 좋을 일** (STATUS.md 기준, 팀원이 진행 중인 일은 제외)
5. 사용자가 할 일을 고르면 STATUS.md의 내 섹션 "진행 중"에 적고 `bash scripts/ctx-sync.sh push "context: <이름> 작업 시작 - <할 일>"` 로 바로 푸시한다. (상대가 같은 일을 잡지 않도록)
