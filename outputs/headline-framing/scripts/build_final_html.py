"""최종 단독 HTML(pages/final_dashboard.html)을 만든다. 인터넷·Claude 없이 더블클릭으로 열린다.

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/build_final_html.py

입력: pages/artifact_dashboard/index.html (아티팩트 페이지 원본), pages/artifact_dashboard/headlines.csv
아티팩트가 쓰는 dash·d3 기능 중 이 페이지에 필요한 것만 작은 대체 코드로 넣고, 데이터는 JSON으로 안에 넣는다.
표준 라이브러리만 쓴다.
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SRC = BASE / "pages" / "artifact_dashboard"
OUT = BASE / "pages" / "final_dashboard.html"

with open(SRC / "headlines.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
events = {}
cols = ["id", "week", "eid", "date", "outlet", "outlet_type", "headline", "frame", "sub", "evidence", "method", "frame_v3"]
data = []
for r in rows:
    events.setdefault(r["eid"], [r["event"], r["keywords"], r["basefact"]])
    data.append([r[c] or None for c in cols])
payload = json.dumps({"cols": cols, "rows": data, "events": events}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

page = (SRC / "index.html").read_text(encoding="utf-8")
page = page.replace('<meta name="dash-one-writer">\n', "")
style_end = page.index("</style>")
body = page[style_end + len("</style>"):]
styles = page[: style_end + len("</style>")]

head = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>헤드라인 프레이밍 — 최종</title>
<style>
  :root {
    --font-anthropic-sans: "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif;
    --font-anthropic-serif: "Nanum Myeongjo", "AppleMyungjo", "Batang", Georgia, serif;
    --cds-font-size-title: 1.75rem; --cds-font-size-heading: 1.05rem; --cds-font-size-body: 0.95rem; --cds-font-size-caption: 0.8rem;
    --cds-font-weight-medium: 600;
    --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-xl: 32px;
    --cds-pad-xs: 2px; --cds-pad-sm: 6px; --cds-pad-md: 10px; --cds-pad-lg: 14px;
    --cds-radius: 10px; --cds-dur-slow: 240ms;
    --color-bg: #f7f7f5; --color-panel: #ffffff; --color-fg: #1d1f22; --color-fg-muted: #686b70; --color-border-line: #e2e2dd;
    --cds-chart-muted: #b8bac0;
    color-scheme: light;
  }
  @media (prefers-color-scheme: dark) { :root {
    --color-bg: #17181a; --color-panel: #202225; --color-fg: #ececea; --color-fg-muted: #a2a4a8; --color-border-line: #34363a;
    --cds-chart-muted: #6d7076; color-scheme: dark; } }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans); font-size: 15px; line-height: 1.55; }
  .hf-page { padding: 2rem 1rem 3rem; }
  @media (min-width: 720px) { .hf-page { padding-inline: 2rem; } }
  .hf-foot { max-width: 76rem; margin: 2rem auto 0; color: var(--color-fg-muted); font-size: 0.8rem; }
</style>
"""
shim = """<script>
  window.HF_DATA = %s;
  (function () {
    const D = window.HF_DATA;
    const rows = D.rows.map((a) => { const o = {}; D.cols.forEach((c, i) => { o[c] = a[i]; }); const e = D.events[o.eid]; o.event = e[0]; o.keywords = e[1]; o.basefact = e[2]; return o; });
    const calcs = {}, cache = {}, draws = {};
    window.dash = {
      calc(id, o) { calcs[id] = o; },
      data(id) {
        if (id === 'headlines') return {status: 'ok', data: rows};
        if (calcs[id]) { if (!(id in cache)) cache[id] = calcs[id].fn(...calcs[id].inputs.map((x) => window.dash.data(x).data)); return {status: 'ok', data: cache[id]}; }
        return {status: 'missing', data: []};
      },
      draw(name, fn) {
        if (fn) { draws[name] = fn; return; }
        document.querySelectorAll(`[data-draw="${name}"]`).forEach((el) => draws[name] && draws[name](el));
      },
      onData() {},
      _all() { Object.keys(draws).forEach((n) => window.dash.draw(n)); },
    };
    const fmt = (spec) => (spec === '.0%%' ? (v) => `${Math.round(v * 100)}%%` : (v) => Number(v).toLocaleString('en-US'));
    window.d3 = {format: fmt};
  })();
</script>
"""
tail = """
<p class="hf-foot">헤드라인 프레이밍 (ENG3510 「인공지능을 위한 데이터분석」 팀 헤드라인랩). 빅카인즈 데이터, Claude silver 라벨(코드북 v5.1). 프레임 분포를 기술한 것이며 특정 언론사를 평가하지 않습니다. 이 파일은 인터넷 없이 열리는 최종본이에요.</p>
</div>
<script>window.dash._all();</script>
</body>
</html>
"""
html = head + styles + "\n</head>\n<body>\n<div class=\"hf-page\">\n" + (shim % payload) + body + tail
OUT.write_text(html, encoding="utf-8")
print(f"{OUT} 생성: {len(rows)}건, 사건 {len(events)}개, {OUT.stat().st_size/1e6:.1f}MB")
