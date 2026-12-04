# 4주치 silver 라벨 (헤드라인 프레이밍)

빅카인즈 4주치(10/7~11/4)를 주별로 사건 묶기 → 기본 사실 → 코드북 v3 라벨을 붙인 결과예요.
**코드북 v4(D-004) 기준으로 Claude가 붙인 silver 라벨**이고 사람 검증은 아직 안 했어요. 팀 공식 라벨(`labels/labels_claude_v3.csv`)과 검증 파일은 건드리지 않았어요.

| 파일 | 내용 |
| --- | --- |
| `events_4w.csv` | 사건 목록 (주, 사건 이름, 기본 사실, 키워드, 제목 수, 언론사 수, 기간) |
| `labels_silver_4w.csv` | 제목별 라벨 (메인·서브 프레임, 근거, 라벨 출처) |
| `ambiguous_4w.csv` | 코드북 v4로도 판단이 애매했던 제목과 어떻게 뒀는지 (다음 제안 후보) |
| `excluded_events_4w.csv` | 개인 피해자 중심 범죄라 뺀 사건 |
| `weeks.csv` | 주별 원본 파일과 수집 건수, 반영 여부 |
| `pipeline/` | 만들 때 쓴 스크립트와 라벨 원본(`lab_*.txt`). 2·3주는 `pipeline/w23/`(걸러내기 결과 `prefilter.csv`, 라벨 `lab*.txt`). 경로는 작업 환경 기준이라 그대로는 안 돌아가요 |

- `라벨 출처`: `silver v4` = 이번에 붙임 / `silver v4 (팀 v3에서)` = 파일럿 주에서 `labels_claude_v3.csv` 라벨로 시작해 v4에서 바뀐 규칙만 다시 판단. 검증 30건도 2026-11-28부터 라벨을 보여줌 (훈민 요청)
- `라벨 방식`: `Claude`(직접 읽음) / `걸러냄`(걸러내기로 사실 전달) / `유사 제목`(앞 제목 라벨 복사). 1·4주는 전부 Claude
- `v3 메인 프레임`: 코드북 v3 때의 메인 프레임 (v4에서 무엇이 바뀌었는지 비교용)
- `pipeline/v4_overrides.txt`: v3 라벨에서 v4로 바뀐 제목, `v4_notes.txt`: v4로도 애매한 사례
- 대시보드 다시 만들기: 저장소 루트에서 `python outputs/headline-framing/scripts/build_dashboard_4w.py` → `pages/dashboard_4w.html`
- 사건 묶기: `python outputs/headline-framing/scripts/cluster.py <엑셀> <출력.pkl> 0.5 10`
