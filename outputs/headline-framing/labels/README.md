# 프레임 라벨 모음

라벨러마다 **파일을 따로** 둡니다. 남의 파일은 고치지 않고, 비교는 스크립트로 합니다.

| 파일 | 누가 | 내용 |
| --- | --- | --- |
| `labels_claude_v3.csv` | Claude (재민 세션, 2026-11-13) | 515건 v3 라벨. **팀원 질문 반영 전** 원본이라 검증 30건 일치도는 이 파일로 계산합니다. `확인 질문` 열(Q1~Q8)은 팀원에게 물어본 제목 |
| `compare.csv` | 스크립트 | 제목별로 모든 라벨러의 메인·서브를 나란히, `메인 모두 일치` O/X |
| `compare_summary.md` | 스크립트 | 라벨러 쌍별 일치율·Cohen's κ, 사건별 차이 수 |

v1 라벨은 원래 자리(`data/headline-framing/pilot/headlines_week_v1.csv`)에서 바로 읽습니다.

## 새 라벨 추가하는 법

- **CSV로 라벨링했다면:** 이 폴더에 `labels_<이름>.csv`로 넣습니다. 필요한 열은 `id`, `메인 프레임`, `서브 프레임`(없으면 빈칸). 프레임 이름은 코드북 글자 그대로.
- **검증용 엑셀을 채웠다면:** `outputs/headline-framing/labeling/검증_<이름>.xlsx`를 그대로 덮어 올리면 됩니다. 스크립트가 엑셀에서 바로 읽습니다.
- 그다음 저장소 루트에서 `python outputs/headline-framing/scripts/compare_labels.py` 를 실행하면 `compare.csv`, `compare_summary.md`가 다시 만들어집니다.

질문(Q1~Q8)에 답을 받아 고친 최종본은 `labels_claude_v3_final.csv`로 따로 저장할 예정입니다 (원본은 덮어쓰지 않음).
