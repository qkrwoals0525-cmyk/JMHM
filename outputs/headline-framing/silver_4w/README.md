# 4주치 silver 라벨 (헤드라인 프레이밍)

빅카인즈 4주치(10/7~11/4)를 주별로 사건 묶기 → 기본 사실 → 코드북 v3 라벨을 붙인 결과예요.
**Claude가 붙인 silver 라벨**이고 사람 검증은 아직 안 했어요. 팀 공식 라벨(`labels/labels_claude_v3.csv`)과 검증 파일은 건드리지 않았어요.

| 파일 | 내용 |
| --- | --- |
| `events_4w.csv` | 사건 목록 (주, 사건 이름, 기본 사실, 키워드, 제목 수, 언론사 수, 기간) |
| `labels_silver_4w.csv` | 제목별 라벨 (메인·서브 프레임, 근거, 라벨 출처) |
| `ambiguous_4w.csv` | 코드북 v3로 판단이 애매했던 제목과 어떻게 뒀는지. 코드북은 고치지 않음 |
| `excluded_events_4w.csv` | 개인 피해자 중심 범죄라 뺀 사건 |
| `weeks.csv` | 주별 원본 파일과 수집 건수, 반영 여부 |
| `pipeline/` | 만들 때 쓴 스크립트와 라벨 원본(`lab_*.txt`). 경로는 작업 환경 기준이라 그대로는 안 돌아가요 |

- `라벨 출처`: `팀 v3` = 파일럿 주에서 `labels_claude_v3.csv`에 있던 제목이라 그 라벨을 그대로 씀 / `이번 silver` = 이번에 새로 붙임 / `검증 중` = 검증 30건이라 라벨을 붙이지 않음
- 대시보드 다시 만들기: 저장소 루트에서 `python outputs/headline-framing/scripts/build_dashboard_4w.py` → `pages/dashboard_4w.html`
- 사건 묶기: `python outputs/headline-framing/scripts/cluster.py <엑셀> <출력.pkl> 0.5 10`
