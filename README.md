# 팀 프로젝트 (Claude 공유 컨텍스트 포함)

두 사람이 각자 Claude를 써도 진행 상황이 이어지도록, GitHub에 **컨텍스트(상태·결정·로그)** 를 같이 올리는 구조입니다.

```
CLAUDE.md                 ← Claude가 매번 자동으로 읽는 작업 규칙
context/
  STATUS.md               ← 현재 상태 · 담당자별 진행 중 · 다음 할 일
  DECISIONS.md            ← 합의된 결정 (임의 변경 금지)
  logs/                   ← 세션마다 새 파일 1개 (YYYY-MM-DD_HHMM_이름.md)
data/  outputs/           ← 데이터 · 산출물
scripts/ctx-sync.sh       ← pull / push 한 번에
.claude/skills/           ← /sync-start, /sync-end (Claude Code용, git으로 같이 공유됨)
```

## 매일 쓰는 법

| 언제 | Claude Code | Cowork |
|---|---|---|
| 시작 | `/sync-start` | GitHub Desktop에서 **Pull** → "작업 시작, 팀 컨텍스트 읽어줘" |
| 끝 | `/sync-end` | "작업 끝, 컨텍스트 정리해줘" → GitHub Desktop에서 **Commit + Push** |

> Cowork는 컴퓨터에서 git 명령을 직접 실행하지 못할 수 있어서, pull/push만 GitHub Desktop 버튼으로 누르면 됩니다.

## 처음 한 번 설정

1. **저장소 만들기 (한 명만)** — GitHub에서 Private 저장소 생성 → Settings › Collaborators 에서 팀원 초대
2. **이 폴더 올리기 (만든 사람)**
   ```bash
   cd team-project
   git init -b main
   git add -A && git commit -m "init: 팀 컨텍스트 구조"
   git remote add origin https://github.com/<계정>/<저장소>.git
   git push -u origin main
   ```
3. **팀원 받기** — `git clone https://github.com/<계정>/<저장소>.git`
4. **둘 다 이름 설정** (로그 파일 이름에 쓰임)
   ```bash
   git config user.name "재민"
   ```
5. `context/STATUS.md` 의 "팀원 A/B" 를 실제 이름으로 바꾸고 커밋
6. Cowork 사용 시: 데스크톱 앱에서 이 저장소 폴더를 **Add folder** 로 연결

## 충돌이 안 나게 하는 규칙
- 로그는 **항상 새 파일** → 같은 파일을 동시에 고칠 일이 없음
- STATUS.md는 **자기 섹션만** 수정 → git이 자동으로 합쳐 줌
- 시작할 때 할 일을 "진행 중"에 적고 **바로 push** → 같은 일 중복 방지
- 그래도 충돌이 나면 Claude에게 "충돌 해결해줘" 라고 하면 양쪽 내용을 보여 줍니다
