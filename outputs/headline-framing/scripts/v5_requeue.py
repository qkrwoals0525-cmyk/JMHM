"""코드북 v5로 바뀐 규칙에 걸릴 수 있는 제목만 골라 다시 볼 목록을 만든다 (D-010).

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/v5_requeue.py

입력: silver_4w/labels_silver_4w.csv, events_4w.csv, ambiguous_4w.csv
출력: silver_4w/v5_queue.csv (hid, week, event_id, 이유, 제목, 지금 메인·근거·서브)
넓게 고른다. 다시 읽고 v4 라벨이 v5에서도 맞으면 그대로 두면 된다.
표준 라이브러리만 쓴다.
"""
import collections
import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "silver_4w"


def read(name):
    with open(BASE / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


labels = read("labels_silver_4w.csv")
events = {r["event_id"]: r for r in read("events_4w.csv")}
amb = {r.get("hid") or r.get("id") for r in read("ambiguous_4w.csv")}

WEAK = re.compile(r"(^|[\s'‘“\"])(또다시|또|이번엔|이번에도|벌써|대폭|큰 폭|전격|깜짝)|\d+\s*(개|명|건|곳)만")
QUESTION = re.compile(r"\?|(되나|될까|할까|풀까|지켜질까|나서나|하나|날리나|토하나)\s*$")
FORECAST = re.compile(r"듯|전망|좁힐까|쟁점|시험대|예고")
RECORD = re.compile(r"(^|\s)첫\s|최초|사상\s?(첫|최대|최악)|역대\s?(최대|최악)|헌정사")
QUOTE = re.compile(r"[“\"'‘]")
CONDEMN = re.compile(r"규탄|반발|대혼란|깨졌다")
EDIT = re.compile(r"사설|무엇일까|뭐길래|란\?")

# 사건 안에서 절반 넘게 나오는 근거 표현 (결과 표현 기본 사실, H-17)
ev_rows = collections.defaultdict(list)
for r in labels:
    ev_rows[r["event_id"]].append(r)

out = []
for r in labels:
    if r["라벨 방식"] != "Claude" and r["hid"] not in amb:
        continue  # 걸러냄·유사 제목은 사실 전달 그대로 (약한 단서 규칙으로 더 사실 전달 쪽이 됨)
    t, main, ev, sub = r["headline"], r["메인 프레임"], r["메인 근거"], r["서브 프레임"]
    base = events[r["event_id"]]["기본 사실"]
    why = []
    if r["hid"] in amb:
        why.append("애매 목록")
    if main != "사실 전달" and WEAK.search(ev or ""):
        why.append("약한 단서")
    if "(대책 발표 사건)" in base and (main == "대응·조치" or sub == "대응·조치"):
        why.append("대책 발표 사건")
    if main == "원인·책임" and "후폭풍" in (ev or ""):
        why.append("후폭풍")
    if QUESTION.search(t):
        why.append("질문")
    if main != "사실 전달" and FORECAST.search(ev or ""):
        why.append("전망")
    if RECORD.search(t) and main in ("사실 전달", "긍정 성과", "부정 결과·우려"):
        why.append("기록")
    if QUOTE.search(t) and main in ("갈등", "대응·조치", "긍정 성과"):
        why.append("발언·반응")
    if main == "갈등" and CONDEMN.search(ev or ""):
        why.append("비난 동의어")
    if EDIT.search(t):
        why.append("사설·해설")
    if main != "사실 전달" and ev:
        k = ev.split(" / ")[0].strip()
        rows = ev_rows[r["event_id"]]
        if len(k) >= 2 and sum(k in x["headline"] for x in rows) * 2 >= len(rows):
            why.append("절반 넘는 표현")
    if why:
        out.append({"hid": r["hid"], "week": r["week"], "event_id": r["event_id"], "이유": " / ".join(why),
                    "제목": t, "v4 메인": main, "v4 근거": ev, "v4 서브": sub})

with open(BASE / "v5_queue.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)

print(f"다시 볼 제목 {len(out)}건 / 전체 {len(labels)}건")
print("주별:", dict(sorted(collections.Counter(x["week"] for x in out).items())))
c = collections.Counter(y for x in out for y in x["이유"].split(" / "))
print("이유별:", dict(c.most_common()))
