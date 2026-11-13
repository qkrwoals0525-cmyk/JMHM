# 결정 사항

> 합의된 결정만 적습니다. 새 결정은 **맨 아래에 추가**하고, 번복하면 기존 항목에 ~~취소선~~ + 새 항목 번호를 적어 주세요.
> Claude는 이 파일의 결정을 사용자 확인 없이 바꾸지 않습니다.

## D-001 · 2026-11-13 · 재민
- **결정:** 파일럿 515건의 프레임 라벨링은 Claude가 v3 코드북으로 전부 맡는다. 판단이 애매한 제목은 Claude가 묶어서 팀원에게 묻고, 팀원 답으로 최종 확정한다. 대신 무작위 검증용 30건(`data/headline-framing/pilot/verify_ids.csv`)은 두 팀원이 Claude 라벨을 보지 않고 각자 분류해 일치도를 계산한다.
- **이유:** 팀원 독립 라벨링(515건 × 2명)의 부담이 커서 줄이되, 탐구 질문 3("Claude 라벨이 사람 판단과 얼마나 일치하는가")은 검증용 30건으로 유지하기 위해.
- **영향 범위:** `outputs/headline-framing/labels/labels_claude_v3.csv`, `outputs/headline-framing/labeling/검증_*.xlsx`, README의 "팀원별 독립 라벨링" 단계(→ 검증 30건 라벨링으로 바뀜)

## D-002 · 2026-11-13 · 재민
- **결정:** 사건 16개의 기본 사실은 `data/headline-framing/pilot/basefacts.csv`를 따른다. (13개는 Claude 초안을 그대로 채택. SK하이닉스는 "역대 최대"를 기본 사실에 넣지 않고, 주식 결제주기 단축은 대책 발표 사건으로 본다.)
- **이유:** 기본 사실이 프레임 판단의 기준점이라 모든 라벨러(사람·Claude)가 같은 것을 써야 함.
- **영향 범위:** 라벨링 전체, 검증용 엑셀의 '사건 기본 사실' 시트

## D-003 · 2026-11-13 · 재민 — ✅ 훈민 동의 (2026-11-13, 확정)
- **결정:** 라벨링 규칙은 `outputs/headline-framing/docs/codebook.md` 한 곳에만 둔다. 각자 Claude의 메모리·Cowork 지침에는 규칙을 적지 않는다. 규칙을 바꾸려면 `docs/proposals/<이름>_<날짜>.md`에 제안을 쓰고, 두 사람이 합의한 뒤에만 코드북 버전을 올린다. 이때 라벨링 스킬도 같이 맞춘다. 불일치 건은 `labels/disagreements.csv`의 `처리` 열(규칙 보완/예시 추가/오류/보류)로 분류한다.
- **이유:** 두 Claude가 따로 라벨링하면서 규칙 해석이 갈라졌기 때문이다(v1 vs v3 불일치 71건, 확인 질문 Q1~Q8). 기준이 하나여야 일치도를 사람 차이로 해석할 수 있다.
- **영향 범위:** `docs/codebook.md`, `docs/proposals/`, `skills/headline-frame-labeling/SKILL.md`, `labels/`, `scripts/compare_labels.py`
