"""Claude 아티팩트 대시보드(pages/artifact_dashboard/)에 올릴 CSV를 만든다.

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/build_artifact_csv.py

입력: outputs/headline-framing/silver_4w/labels_silver_4w.csv, events_4w.csv
출력: outputs/headline-framing/pages/artifact_dashboard/headlines.csv
새 주를 라벨링해서 위 두 파일에 행을 더하면, 이 스크립트를 다시 돌리고 CSV만 아티팩트에 다시 올리면 된다.
표준 라이브러리만 쓴다.
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SILVER = BASE / "silver_4w"
OUT = BASE / "pages" / "artifact_dashboard" / "headlines.csv"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


events = {r["event_id"]: r for r in read(SILVER / "events_4w.csv")}
rows = []
for i, r in enumerate(read(SILVER / "labels_silver_4w.csv"), 1):
    e = events[r["event_id"]]
    rows.append({
        "id": i, "week": r["week"], "eid": r["event_id"], "event": r["event"],
        "keywords": e["keywords"], "basefact": e["기본 사실"], "date": r["date"],
        "outlet": r["outlet"], "outlet_type": r["outlet_type"], "headline": r["headline"],
        "frame": r["메인 프레임"], "sub": r["서브 프레임"], "evidence": r["메인 근거"],
        "method": r["라벨 방식"], "frame_v3": r.get("v3 메인 프레임", ""),
    })

with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"{OUT} 생성: {len(rows)}건, 사건 {len({r['eid'] for r in rows})}개")
