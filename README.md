# 팀 프로젝트 (Claude 공유 컨텍스트 포함)

두 사람이 각자 Claude를 써도 진행 상황이 이어지도록, GitHub에 **컨텍스트(상태·결정·로그)** 를 같이 올리는 구조입니다.

## 📰 프로젝트: 뉴스 헤드라인 프레이밍 분석 (최종)

**최종 결과는 [`outputs/headline-framing/README.md`](outputs/headline-framing/README.md)의 "최종 결과"부터 보세요.** 대시보드 최종본은 `outputs/headline-framing/pages/final_dashboard.html` (내려받아 열기).

서강대 ENG3510 「인공지능을 위한 데이터분석」 팀 프로젝트. 같은 사건을 언론사마다 어떤 프레임으로 제목을 붙이는지 비교하고, Claude가 붙인 프레임이 사람 판단과 얼마나 일치하는지 검증합니다.

**현재 단계 (2026-11-13):** 1주치 파일럿 완료, 라벨링 기준 v3 확정 → **팀원 라벨링 준비 중**

### 지금까지 한 일
1. **데이터 수집:** 빅카인즈에서 2026-10-28 ~ 11-04 기사 16,058건을 받음 (주요 언론사 12곳, 정치·경제·사회)
2. **사건 묶기:** 10곳 이상이 다룬 사건 16개를 골라 헤드라인 515건을 추림
3. **코드북:** 프레임 7개 정의 (사실 전달, 갈등, 원인·책임, 부정 결과·우려, 긍정 성과, 대응·조치, 기타)
4. **1차 분류 (v1):** Claude가 515건에 프레임을 붙임. 프레임은 언론사 유형보다 **사건에 따라** 크게 달라졌음
5. **기준 개정 (v3):** "기본 사실을 빼고 남는 표현"으로 판단하고, 두 프레임이 대등할 때만 서브 프레임을 추가하도록 바꿈
6. **라벨링 스킬:** v3 절차를 Claude 스킬로 만들고 59건으로 테스트함. v1과 메인 프레임 일치 90%였고, 사건에 따라 결론이 뒤집힐 수 있음을 확인함

### 다음 할 일
- [ ] 팀원별 독립 라벨링 (v3 코드북 기준)
- [ ] 일치도 계산 (Krippendorff's α, Cohen's κ): 사람끼리, 사람 vs v1, 사람 vs v3
- [ ] 인간적 흥미 프레임 추가 여부 결정
- [ ] 기간을 늘려 사건 30–40개, 약 2,000건으로 확대
- [ ] 빅카인즈 이용약관의 결과 공개 범위 확인
- [ ] TF-IDF + 로지스틱 회귀 기준 모델

### 파일 위치
| 무엇 | 어디 |
|---|---|
| 자세한 설명·결과 | [outputs/headline-framing/README.md](outputs/headline-framing/README.md) |
| 코드북 (판단 규칙 v3) | [outputs/headline-framing/docs/codebook.md](outputs/headline-framing/docs/codebook.md) |
| **파일럿 대시보드 (먼저 보기)** | `outputs/headline-framing/pages/pilot_dashboard.html` (내려받아 브라우저로 열기) |
| 라벨링 스킬 | [outputs/headline-framing/skills/headline-frame-labeling/SKILL.md](outputs/headline-framing/skills/headline-frame-labeling/SKILL.md) |
| 파일럿 데이터 | `data/headline-framing/pilot/` |
| 빅카인즈 원본 엑셀 | `data/headline-framing/raw/` (팀 내부용, 공개 저장소에 올리지 않기) |

---

## 저장소 사용법 (팀 컨텍스트)

```
CLAUDE.md                 ← Claude가 매번 자동으로 읽는 작업 규칙
context/
  STATUS.md               ← 현재 상태 · 담당자별 진행 중 · 다음 할 일
  DECISIONS.md            ← 합의된 결정 (임의 변경 금지)
  logs/                   ← 세션마다 새 파일 1개 (YYYY-MM-DD_HHMM_이름.md)
data/  outputs/           ← 데이터 · 산출물
scripts/ctx-sync.sh       ← pull / push 한 번에
.claude/skills/           ← /sync-start, /sync-end, headline-frame-labeling (Claude Code용, git으로 같이 공유됨)
                            Cowork용 설치는 outputs/headline-framing/skills/README.md 참고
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
