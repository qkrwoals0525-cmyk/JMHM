"""4주치 대시보드(pages/dashboard_4w.html)를 silver_4w/ 의 CSV에서 만든다.

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/build_dashboard_4w.py

표준 라이브러리만 쓴다.
입력: outputs/headline-framing/silver_4w/{weeks,events_4w,labels_silver_4w,ambiguous_4w,excluded_events_4w}.csv
      scripts/dashboard_4w_template.html, scripts/dashboard_4w.js
"""
import csv
import html
import json
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = HERE.parent / "silver_4w"
OUT = HERE.parent / "pages" / "dashboard_4w.html"
OUTLETS = ["경향신문", "동아일보", "조선일보", "중앙일보", "한겨레", "한국일보", "매일경제", "한국경제", "KBS", "MBC", "SBS", "YTN"]
OTYPE = {o: ("방송" if o in {"KBS", "MBC", "SBS", "YTN"} else "경제지" if o in {"매일경제", "한국경제"} else "종합일간지") for o in OUTLETS}


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


weeks = [{"id": r["week"], "label": r["label"], "range": r["range"], "collected": int(r["collected"]),
          "available": r["available"] == "True"} for r in read(SRC / "weeks.csv")]
events = [{"key": r["event_id"], "w": r["week"], "name": r["event"], "basefact": r["기본 사실"], "kw": r["keywords"]}
          for r in read(SRC / "events_4w.csv")]
rows = read(SRC / "labels_silver_4w.csv")

headlines = [{"id": r["hid"], "w": r["week"], "ev": r["event_id"], "date": r["date"], "outlet": r["outlet"],
              "type": r["outlet_type"], "headline": r["headline"], "main": r["메인 프레임"], "mev": r["메인 근거"],
              "sub": r["서브 프레임"], "sev": r["서브 근거"], "how": r.get("라벨 방식", "Claude")} for r in rows]
changed = sum(1 for r in rows if r["메인 프레임"] != "검증 중" and r["v3 메인 프레임"] != r["메인 프레임"])
evname = {e["key"]: e["name"] for e in events}
amb = [{"w": r["week"], "evname": evname[r["event_id"]], "headline": r["headline"], "main": r["이렇게 둠(메인)"],
        "sub": r["서브"], "memo": r["애매한 점"]} for r in read(SRC / "ambiguous_4w.csv")]
excluded = read(SRC / "excluded_events_4w.csv")
wl = {w["id"]: w["label"] for w in weeks}

avail = [w for w in weeks if w["available"]]
n_hl = len(headlines)
steps = [
    ("데이터 수집", f"빅카인즈 {len(avail)}주 · {sum(w['collected'] for w in avail):,}건", True),
    ("사건 묶기", f"주별 {len(events)}개 사건", True),
    ("기본 사실", "사건마다 한 줄", True),
    ("코드북 v4", "제안 H·P 합의 반영", True),
    ("silver 라벨", f"코드북 v4 · {n_hl:,}건", True),
    ("애매 사례 정리", f"v4로도 애매한 {len(amb)}건", True),
    ("2·3주 추가", "걸러내기 + Claude 라벨", all(w["available"] for w in weeks)),
]
todo = [
    "남은 제안(P-02·P-07·P-08·P-09 Q3·Q5)과 v4 애매 사례를 정리해 다음 코드북 버전으로",
    "사건 묶기 개선 (다른 사건이 이어 붙는 문제: 평균 연결 군집, 날짜 창)",
    "디자인 개편 (시안 A~D 중 고르기, 프레임 색 개선, 사실·프레임 하이라이트)",
    "TF-IDF + 로지스틱 회귀 기준 모델 (silver 라벨로 학습해 보기)",
    "빅카인즈 이용약관의 결과 공개 범위 확인",
]
if not all(w["available"] for w in weeks):
    todo.insert(0, "빠진 주(" + ", ".join(f"{w['label']} {w['range']}" for w in weeks if not w["available"]) + ") 엑셀 받아서 같은 방법으로 추가")
crime = [r for r in excluded if r["제외 이유"] == "개인 피해자 중심 범죄 사건"]
other = [r for r in excluded if r["제외 이유"] != "개인 피해자 중심 범죄 사건"]
ex_li = "".join(f"<li>{html.escape(wl[r['week']])} · {html.escape(r['사건'])} ({r['기사 수']}건, {r['언론사 수']}곳)</li>" for r in crime)
ex_other = "".join(f"<li>{html.escape(wl[r['week']])} · {html.escape(r['사건'])}: {html.escape(r['제외 이유'])}</li>" for r in other)
n_how = {}
for r in rows: n_how[r.get("라벨 방식", "Claude")] = n_how.get(r.get("라벨 방식", "Claude"), 0) + 1
method = (
    "<ul>"
    "<li>빅카인즈 엑셀(언론사 12곳, 통합분류 정치·경제·사회)을 주별로 받아, 분석제외(중복·예외) 기사와 사진 설명 제목을 뺐어요.</li>"
    "<li>제목 글자 2~3개 묶음(char 2~3gram) TF-IDF와 빅카인즈 키워드 TF-IDF를 반반 섞고, 코사인 유사도 0.5 이상이면 같은 사건으로 이었어요(union-find). <code>scripts/cluster.py</code></li>"
    "<li>12곳 중 10곳 이상이 다룬 묶음만 남겼어요. 그 뒤에 날마다 방향이 바뀌는 주가 사건(코스피 급등·급락)과 다른 날 따로 쏜 북한 미사일은 날짜별로 나눴고, 묶음에 섞여 들어온 다른 주제 제목은 뺐어요. 그래서 9곳만 남은 사건도 있어요.</li>"
    "<li>라벨은 코드북 v4(D-004) 기준이에요. 파일럿 주(4주)에서 팀 v3 라벨(<code>labels_claude_v3.csv</code>)이 있던 제목은 그 라벨에서 시작해 v4에서 바뀐 규칙만 다시 판단했어요. 전부 Claude가 붙인 silver 라벨이에요.</li>"
    f"<li>개인 피해자 중심 범죄 사건은 뺐어요:<ul>{ex_li}</ul></li>"
    + (f"<li>그 밖에 뺀 사건:<ul>{ex_other}</ul></li>" if ex_other else "")
    + f"<li>2·3주는 라벨링 스킬의 걸러내기(D-005)를 썼어요. 사실 전달이 확실한 제목 {n_how.get('걸러냄', 0)}건과 거의 같은 제목 {n_how.get('유사 제목', 0)}건은 Claude가 읽지 않고 처리했고, 그중 10%를 표본으로 다시 읽어 확인했어요. 제목에 마우스를 올리면 라벨 방식이 보여요.</li>"
    "<li>막대는 각 사건·유형의 제목 프레임 비율일 뿐이에요. 특정 언론사의 성향을 판정하는 자료로 쓰지 않아요.</li>"
    "</ul>"
)
payload = {"weeks": weeks, "events": events, "headlines": headlines, "amb": amb, "steps": steps, "todo": todo,
           "method": method, "outlets": OUTLETS, "otype": OTYPE, "changed": changed}
data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
page = (HERE / "dashboard_4w_template.html").read_text(encoding="utf-8")
page = page.replace("/*DATA*/", data).replace("/*JS*/", (HERE / "dashboard_4w.js").read_text(encoding="utf-8"))
page = page.replace("/*BUILT*/", date.today().isoformat())
OUT.write_text(page, encoding="utf-8")
print(f"{OUT} 생성: 사건 {len(events)}개, 헤드라인 {n_hl}건, 애매 사례 {len(amb)}건")
