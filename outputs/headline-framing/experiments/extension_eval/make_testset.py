"""크롬 확장 정확도 시험 세트 만들기.

- 검증 30건 (사람 라벨: 훈민·재민, silver v5.1)
- silver: 검증 사건이 아닌 사건 10개를 떼어 두고
  - single: 그 사건들에서 제목 100건 무작위 (애매 사례 제외) → "기사 하나 분석"
  - cluster: 그 사건마다 제목 최대 100건 → "사건 비교" (사건당 LLM 1번)
- 누수 방지: 시험에 쓰는 사건(검증 16개 + 떼어 둔 10개)의 제목은 팀 예시에서 모두 뺀다
  (실제 뉴스는 예시에 없는 새 사건이므로). 뺄 기본 사실 목록을 testset.json에 적는다.

실행: python experiments/extension_eval/make_testset.py
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # outputs/headline-framing
SEED = 42
N_EVENTS = 10
N_SINGLE = 100
MAX_CONTEXT = 30
MAX_CLUSTER = 100


def read(p):
    return list(csv.DictReader(open(ROOT / p, encoding="utf-8-sig")))


silver = read("silver_4w/labels_silver_4w.csv")
events = {e["event"]: e for e in read("silver_4w/events_4w.csv")}
amb = {a["hid"] for a in read("silver_4w/ambiguous_4w.csv")}
val = read("labeling/검증_비교.csv")

by_event = {}
for r in silver:
    by_event.setdefault(r["event"], []).append(r)

rng = random.Random(SEED)
val_events = sorted({v["사건"] for v in val})
candidates = sorted(e for e, rows in by_event.items() if e not in val_events and len(rows) >= 15)
held = sorted(rng.sample(candidates, N_EVENTS))


def gold(r):
    return {"main": r["메인 프레임"], "sub": r["서브 프레임"], "main_ev": r["메인 근거"]}


def context_for(event, title):
    others = [r["headline"] for r in by_event[event] if r["headline"] != title]
    others = list(dict.fromkeys(others))
    rng.shuffle(others)
    return others[:MAX_CONTEXT]


single = []
for v in val:
    single.append({
        "id": f"V{int(v['순서']):02d}", "set": "검증30", "event": v["사건"], "title": v["제목"],
        "context": context_for(v["사건"], v["제목"]),
        "gold": {"훈민": v["훈민"], "재민": v["재민"], "silver": v["Claude v5.1"]},
    })

pool = [r for e in held for r in by_event[e] if r["hid"] not in amb]
for r in rng.sample(pool, N_SINGLE):
    single.append({
        "id": r["hid"], "set": "silver", "event": r["event"], "title": r["headline"],
        "context": context_for(r["event"], r["headline"]),
        "gold": {"silver": r["메인 프레임"]},
    })

clusters = []
for e in held:
    rows = [r for r in by_event[e] if r["hid"] not in amb]
    rng.shuffle(rows)
    seen, hs = set(), []
    for r in rows:
        if r["headline"] in seen:
            continue
        seen.add(r["headline"])
        hs.append({"id": r["hid"], "title": r["headline"], "gold": {"silver": r["메인 프레임"]}})
    clusters.append({"event": e, "headlines": hs[:MAX_CLUSTER]})

exclude = sorted({events[e]["기본 사실"] for e in val_events + held})
out = {
    "seed": SEED,
    "held_events": held,
    "val_events": val_events,
    "exclude_basefacts": exclude,
    "single": single,
    "clusters": clusters,
}
p = Path(__file__).with_name("testset.json")
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"single {len(single)}건 (검증 {len(val)} + silver {N_SINGLE}), "
      f"cluster {len(clusters)}개 사건 {sum(len(c['headlines']) for c in clusters)}건, 예시에서 뺄 사건 {len(exclude)}개")
print("떼어 둔 사건:", ", ".join(held))
