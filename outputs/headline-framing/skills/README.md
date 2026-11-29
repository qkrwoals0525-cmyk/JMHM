# 헤드라인 프레임 라벨링 스킬 — 설치 방법

`headline-frame-labeling/SKILL.md`는 코드북 v4 기준으로 헤드라인에 메인·서브 프레임과 근거를 붙이는 Claude 스킬입니다. (훈민 작성)

## Claude Code에서 쓰기 — 설치 필요 없음

저장소의 `.claude/skills/headline-frame-labeling/SKILL.md`에 같은 파일이 들어 있어서, JMHM 폴더에서 Claude Code를 열면 자동으로 잡힙니다.

1. `git pull` (또는 `/sync-start`)
2. Claude Code를 JMHM 폴더에서 새로 실행
3. `headlines.csv`가 있는 폴더를 알려 주고 "헤드라인 프레임 라벨링해줘"라고 요청

## Cowork · claude.ai에서 쓰기 — zip 업로드

1. `headline-frame-labeling.zip`을 내려받습니다.
2. claude.ai → 설정 → 기능(Capabilities) → 스킬에서 zip을 업로드하고 켭니다.
3. 새 대화에서 `headlines.csv`를 첨부하고 "헤드라인 프레임 라벨링해줘"라고 요청합니다.

## 입력 형식

`headlines.csv` — 열 `id, 일자, 언론사, 유형, 제목, 사건` (예: `data/headline-framing/pilot/headlines.csv`).
기본 사실은 `data/headline-framing/pilot/basefacts.csv`를 같이 주면 그대로 씁니다 (D-002).

## 고칠 때 (D-003)

- 규칙은 라벨링 담당(훈민)이 코드북 버전업 → 스킬 세 곳 수정 → DECISIONS·로그 공유 순서로 바꿉니다 (D-006). 의견은 `docs/proposals/`에.
- 스킬을 고치면 **세 곳을 같이** 맞춥니다: 이 폴더의 `headline-frame-labeling/`(SKILL.md + scripts/), `.claude/skills/headline-frame-labeling/`, `headline-frame-labeling.zip`.
- 라벨링 작업 방식(걸러내기 등)은 라벨링 담당(훈민)이 정하고 DECISIONS·로그로 공유합니다 (D-005). 판단 기준(코드북)도 같은 방식입니다 (D-006).
- 2단계 걸러내기는 `scripts/prefilter.py`를 씁니다 (pandas, scikit-learn 필요).
