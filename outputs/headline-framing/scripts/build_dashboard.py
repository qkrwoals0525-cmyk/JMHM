"""파일럿 대시보드(pages/pilot_dashboard.html)를 CSV에서 다시 만든다.

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/build_dashboard.py

표준 라이브러리만 쓴다 (pandas 설치 불필요).
입력: data/headline-framing/pilot/headlines_week_v1.csv, data/headline-framing/skill-test/labeled.csv
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data" / "headline-framing"
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "pages" / "pilot_dashboard.html"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


headlines = [
    {k: r[k] for k in ("eid", "event", "keywords", "date", "outlet", "outlet_type", "headline", "frame")} | {"id": int(r["id"])}
    for r in read(DATA / "pilot" / "headlines_week_v1.csv")
]
v3 = [
    {"id": int(r["id"]), "event": r["사건"], "main": r["메인 프레임"], "sub": r["서브 프레임"]}
    for r in read(DATA / "skill-test" / "labeled.csv")
]

payload = json.dumps({"headlines": headlines, "v3": v3}, ensure_ascii=False).replace("</", "<\\/")
html = (HERE / "dashboard_template.html").read_text(encoding="utf-8").replace("/*DATA*/", payload)
OUT.write_text(html, encoding="utf-8")
print(f"{OUT} 생성: 헤드라인 {len(headlines)}건, v3 테스트 {len(v3)}건")
