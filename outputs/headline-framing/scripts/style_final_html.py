"""최종 대시보드(pages/final_dashboard.html)에 발표용 디자인과 원문 기사 링크를 입힌다.

사용법 (JMHM 저장소 루트에서, build_final_html.py 다음에):
    python outputs/headline-framing/scripts/build_final_html.py
    python outputs/headline-framing/scripts/style_final_html.py

하는 일
- 디자인: 흰 배경, 위쪽에 붙는 탭(개요·사건별 비교·코드북) + 프레임 범례 바, 번호 배지 섹션, 회색 카드.
  사건을 열면 탭 자리가 "사건별 비교 › 사건 이름"으로 바뀐다. 데이터·계산·그리기 코드는 build_final_html.py 그대로다.
- 원문 링크: data/headline-framing/raw/의 빅카인즈 엑셀 URL 열을 (언론사, 제목)으로 맞춰 데이터에 url 열을 붙이고,
  언론사 카드의 제목을 누르면 원문 기사가 새 탭에서 열리게 한다. 못 찾은 제목은 글자로만 둔다.
- 글꼴은 Pretendard를 인터넷에서 불러오고, 오프라인이면 맑은 고딕 등으로 보인다. 나머지는 인터넷 없이 열린다.

이미 입힌 파일에 다시 돌리면 아무것도 하지 않는다. 필요한 패키지: openpyxl
"""
import json
import re
import sys
import warnings
from pathlib import Path

import openpyxl

warnings.filterwarnings("ignore")
BASE = Path(__file__).resolve().parent.parent
ROOT = BASE.parent.parent
PAGE = BASE / "pages" / "final_dashboard.html"
RAW = ROOT / "data" / "headline-framing" / "raw"

html = PAGE.read_text(encoding="utf-8")
if 'class="topbar"' in html:
    print("이미 디자인이 입혀져 있어요:", PAGE)
    sys.exit(0)

CSS = r'''<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable.min.css">
<style>
  :root {
    --font: "Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", system-ui, sans-serif;
    --bg: #ffffff; --card: #f5f6f8; --card-2: #eef0f3; --fg: #191c21; --fg-2: #4b5058; --muted: #8a8f98; --line: #e6e8ec;
    --accent: #2f6bdc; --accent-soft: #e9f0fd;
    --cds-chart-muted: #c3c6cc; --cds-dur-slow: 240ms;
    --r: 14px;
    color-scheme: light;
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html { scroll-behavior: smooth; }
  body { margin: 0; background: var(--bg); color: var(--fg); font-family: var(--font); font-size: 15.5px; line-height: 1.65; -webkit-font-smoothing: antialiased; letter-spacing: -0.005em; }

  /* layout */
  body { overflow-x: clip; }
  .hf-page { max-width: 76rem; margin: 0 auto; padding: 3.5rem 2.5rem 4rem; }
  @media (max-width: 760px) { .hf-page { padding: 2rem 1.25rem 3rem; } }

  /* sticky top bar: tabs + legend */
  .topbar { position: sticky; top: 0; z-index: 20; margin: 2.75rem calc(50% - 50vw) 0; padding: 0 calc(50vw - 50%); background: rgba(255,255,255,.92); backdrop-filter: saturate(1.4) blur(10px); -webkit-backdrop-filter: saturate(1.4) blur(10px); border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
  .topbar-in { display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; min-height: 3.6rem; }
  .tabs { display: flex; gap: 0.25rem; flex: none; }
  .tab { color: var(--fg-2); text-decoration: none; font-weight: 600; font-size: 0.95rem; padding: 0.45rem 0.85rem; border-radius: 9px; white-space: nowrap; }
  .tab:hover { background: var(--card); color: var(--fg); }
  .tab.on { background: var(--accent-soft); color: var(--accent); }
  .crumb { display: flex; align-items: center; gap: 0.5rem; min-width: 0; font-size: 0.95rem; }
  .crumb button { all: unset; cursor: pointer; color: var(--accent); font-weight: 600; padding: 0.45rem 0.85rem; border-radius: 9px; background: var(--accent-soft); white-space: nowrap; }
  .crumb button:hover { filter: brightness(.97); }
  .crumb button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .crumb .sep { color: var(--muted); }
  .crumb .cur { font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .topbar .hf-legend { flex-wrap: nowrap; gap: 0.3rem; overflow-x: auto; scrollbar-width: none; font-size: 0.84rem; }
  .topbar .hf-legend::-webkit-scrollbar { display: none; }
  .topbar .hf-lg { padding: 0.3rem 0.7rem; white-space: nowrap; }
  @media (max-width: 1000px) { .topbar-in { flex-direction: column; align-items: stretch; gap: 0.4rem; padding: 0.5rem 0; } }

  /* main column */
  .hf-main { min-width: 0; max-width: 68rem; }
  .eyebrow { color: var(--accent); font-weight: 600; font-size: 0.98rem; margin: 0 0 0.9rem; }
  .doc-title { font-size: clamp(2rem, 3.4vw, 2.75rem); font-weight: 800; line-height: 1.28; letter-spacing: -0.025em; margin: 0; }
  
  .hf { display: flex; flex-direction: column; gap: 5.5rem; padding-top: 4rem; }
  .sec { display: flex; flex-direction: column; gap: 1.1rem; scroll-margin-top: 5.5rem; }
  .sec-h { display: flex; align-items: center; gap: 0.9rem; font-size: 1.85rem; font-weight: 800; letter-spacing: -0.02em; margin: 0 0 0.6rem; line-height: 1.3; }
  .num { display: inline-flex; align-items: center; justify-content: center; min-width: 2rem; height: 2rem; padding: 0 0.5rem; border-radius: 9px; background: var(--accent-soft); color: var(--accent); font-size: 1.05rem; font-weight: 700; }
  .sub-h { font-size: 1.3rem; font-weight: 700; margin: 2rem 0 0.2rem; letter-spacing: -0.015em; scroll-margin-top: 5.5rem; }
  .sec > .sub-h:first-of-type { margin-top: 0.4rem; }

  /* info cards */
  .info-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
  @media (max-width: 760px) { .info-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .info { background: var(--card); border-radius: var(--r); padding: 1.35rem 1.5rem; display: flex; flex-direction: column; gap: 0.45rem; min-width: 0; }
  .info-l { font-size: 0.9rem; color: var(--muted); }
  .info-v { font-size: 1.3rem; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }
  .info-v small { font-size: 0.95rem; font-weight: 500; color: var(--fg-2); margin-left: 2px; }
  .info.wide .info-v { font-size: 1.12rem; line-height: 1.55; }
  .info p { margin: 0; color: var(--fg-2); }

  .hf-note { color: var(--muted); font-size: 0.9rem; margin: 0; line-height: 1.65; max-width: 52rem; }

  /* frame colors & focus (logic unchanged) */
  :root, .hf { --hf-f0: var(--cds-chart-muted); --hf-f1: #E27A2E; --hf-f2: #3A78D4; --hf-f3: #D2423F; --hf-f4: #23935F; --hf-f5: #8A58C6; --hf-f6: #dfe1e5; }
  .hf [data-f] { transition: opacity var(--cds-dur-slow); }
  .hf.hf-focus-0 [data-f]:not([data-f="0"]):not([data-fs="0"]) { opacity: .15; } .hf.hf-focus-0 [data-fs="0"]:not([data-f="0"]) { opacity: .6; }
  .hf.hf-focus-1 [data-f]:not([data-f="1"]):not([data-fs="1"]) { opacity: .15; } .hf.hf-focus-1 [data-fs="1"]:not([data-f="1"]) { opacity: .6; }
  .hf.hf-focus-2 [data-f]:not([data-f="2"]):not([data-fs="2"]) { opacity: .15; } .hf.hf-focus-2 [data-fs="2"]:not([data-f="2"]) { opacity: .6; }
  .hf.hf-focus-3 [data-f]:not([data-f="3"]):not([data-fs="3"]) { opacity: .15; } .hf.hf-focus-3 [data-fs="3"]:not([data-f="3"]) { opacity: .6; }
  .hf.hf-focus-4 [data-f]:not([data-f="4"]):not([data-fs="4"]) { opacity: .15; } .hf.hf-focus-4 [data-fs="4"]:not([data-f="4"]) { opacity: .6; }
  .hf.hf-focus-5 [data-f]:not([data-f="5"]):not([data-fs="5"]) { opacity: .15; } .hf.hf-focus-5 [data-fs="5"]:not([data-f="5"]) { opacity: .6; }
  .hf.hf-focus-6 [data-f]:not([data-f="6"]):not([data-fs="6"]) { opacity: .15; } .hf.hf-focus-6 [data-fs="6"]:not([data-f="6"]) { opacity: .6; }

  /* legend */
  .hf-legend { display: flex; flex-wrap: wrap; gap: 0.5rem; list-style: none; margin: 0; padding: 0; font-size: 0.92rem; }
  .hf-lg { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 0.5rem; padding: 0.45rem 0.9rem; border-radius: 999px; background: var(--card); color: var(--fg-2); border: 1.5px solid transparent; }
  .hf-lg:hover { background: var(--card-2); color: var(--fg); }
  .hf-lg[aria-pressed="true"] { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 600; }
  .hf-lg:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .hf-sw { width: 0.7rem; height: 0.7rem; border-radius: 3px; display: inline-block; flex: none; }

  /* week cards */
  .hf-wkrow { display: flex; gap: 0.75rem; overflow-x: auto; padding: 2px 2px 6px; scroll-snap-type: x proximity; min-height: 6rem; }
  .hf-wc { all: unset; box-sizing: border-box; flex: 0 0 auto; width: 11rem; display: flex; flex-direction: column; gap: 0.3rem; padding: 0.95rem 1.1rem; border-radius: var(--r); background: var(--card); border: 1.5px solid transparent; cursor: pointer; scroll-snap-align: start; }
  .hf-wc:hover { background: var(--card-2); }
  .hf-wc[aria-pressed="true"] { background: #fff; border-color: var(--accent); box-shadow: 0 2px 10px rgba(47, 107, 220, .12); }
  .hf-wc[aria-pressed="true"] .hf-wc-t { color: var(--accent); }
  .hf-wc:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .hf-wc-t { font-weight: 700; font-size: 1.05rem; }
  .hf-wc-d, .hf-wc-n { font-size: 0.82rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  .hf-mini { display: flex; height: 0.45rem; border-radius: 999px; overflow: hidden; margin-top: 0.35rem; background: var(--card-2); }

  /* event cards */
  .hf-events { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 18rem), 1fr)); gap: 1rem; min-height: 20rem; }
  .hf-ev { all: unset; box-sizing: border-box; display: flex; flex-direction: column; gap: 0.7rem; background: var(--card); border: 1.5px solid transparent; border-radius: var(--r); padding: 1.3rem 1.4rem; cursor: pointer; min-width: 0; transition: background .15s, border-color .15s, box-shadow .15s; }
  .hf-ev:hover { background: #fff; border-color: var(--accent); box-shadow: 0 4px 16px rgba(25, 28, 33, .06); }
  .hf-ev:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .hf-ev-name { font-size: 1.08rem; font-weight: 700; line-height: 1.4; letter-spacing: -0.01em; }
  .hf-kws { display: flex; flex-wrap: wrap; gap: 0.35rem; }
  .hf-kw { font-size: 0.8rem; padding: 0.1rem 0.6rem; border-radius: 999px; background: #fff; color: var(--fg-2); white-space: nowrap; border: 1px solid var(--line); }
  .hf-ev-meta { font-size: 0.82rem; color: var(--muted); font-variant-numeric: tabular-nums; margin-top: auto; }

  /* detail */
  .hf-back { all: unset; cursor: pointer; font-size: 0.92rem; color: var(--accent); font-weight: 600; align-self: flex-start; padding: 0.4rem 0.9rem; border-radius: 999px; background: var(--accent-soft); }
  .hf-back:hover { filter: brightness(.97); }
  .hf-back:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .hf-dtitle { font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.35; margin: 0.3rem 0 0; }
  .hf-meta { color: var(--muted); font-size: 0.9rem; margin: 0; font-variant-numeric: tabular-nums; }
  .hf-base { margin: 0; font-size: 1rem; line-height: 1.6; padding: 1.1rem 1.35rem; border-radius: var(--r); background: var(--accent-soft); color: var(--fg); }
  .hf-base span { display: block; font-size: 0.82rem; color: var(--accent); font-weight: 600; margin-bottom: 0.2rem; }
  .hf-bar { display: flex; height: 2.25rem; border-radius: 10px; overflow: hidden; }
  .hf-seg { display: flex; align-items: center; justify-content: center; font-size: 0.82rem; font-weight: 600; color: #fff; white-space: nowrap; overflow: hidden; font-variant-numeric: tabular-nums; }
  .hf-seg.is-muted { color: var(--fg); }
  .hf-group { display: flex; flex-direction: column; gap: 0.75rem; margin-top: 1rem; }
  .hf-group h3 { font-size: 1.2rem; font-weight: 700; margin: 0; letter-spacing: -0.01em; }
  .hf-outlets { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 20rem), 1fr)); gap: 1rem; align-items: start; min-height: 6rem; }
  .hf-out { background: var(--card); border-radius: var(--r); padding: 1.1rem 1.25rem; display: flex; flex-direction: column; gap: 0.7rem; min-width: 0; }
  .hf-out-h { display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem; }
  .hf-out-name { font-weight: 700; font-size: 1.02rem; }
  .hf-out-n { font-size: 0.82rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  .hf-hl { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.6rem; }
  .hf-hl li { display: grid; grid-template-columns: 0.7rem 1fr; gap: 0.6rem; align-items: start; line-height: 1.5; background: #fff; border-radius: 10px; padding: 0.7rem 0.85rem; }
  .hf-hl .hf-sw { margin-top: 0.42em; }
  .hf-hl-sub { display: flex !important; align-items: center; gap: 0.4rem; flex-wrap: wrap; margin-top: 0.35rem; font-size: 0.8rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  .hf-chip { display: inline-block; font-size: 0.76rem; line-height: 1.5; padding: 0 0.55rem; border-radius: 999px; color: #fff; white-space: nowrap; font-weight: 600; }
  .hf-chip.is-muted { color: var(--fg); }
  .hf-chip.is-sub { background: transparent !important; color: var(--fg); font-weight: 500; border: 1.5px solid; padding: 0 0.45rem; }
  .hf-was { font-size: 0.76rem; color: var(--muted); }
  .hf-empty { font-size: 0.85rem; color: var(--muted); }

  /* codebook */
  .cb-dl { display: grid; grid-template-columns: minmax(9rem, max-content) 1fr; gap: 0; margin: 0; background: var(--card); border-radius: var(--r); overflow: hidden; }
  .cb-dl dt, .cb-dl dd { padding: 1rem 1.35rem; border-top: 1px solid #fff; }
  .cb-dl dt:first-of-type, .cb-dl dd:first-of-type { border-top: 0; }
  .cb-dl dt { display: flex; align-items: center; gap: 0.55rem; font-weight: 700; }
  .cb-dl dd { margin: 0; color: var(--fg-2); font-size: 0.95rem; }
  @media (max-width: 600px) { .cb-dl { grid-template-columns: 1fr; } .cb-dl dd { border-top: 0; padding-top: 0; } }
  .steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
  @media (max-width: 760px) { .steps { grid-template-columns: 1fr; } }
  .step { background: var(--card); border-radius: var(--r); padding: 1.2rem 1.35rem; display: flex; flex-direction: column; gap: 0.4rem; }
  .step b { color: var(--accent); font-size: 0.85rem; }
  .step span { color: var(--fg-2); font-size: 0.95rem; }
  .rules { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 0.6rem; counter-reset: r; }
  .rules li { counter-increment: r; display: grid; grid-template-columns: 1.8rem 1fr; gap: 0.5rem; color: var(--fg-2); font-size: 0.95rem; line-height: 1.6; padding: 0.85rem 1.1rem; background: var(--card); border-radius: 12px; }
  .rules li::before { content: counter(r); display: inline-flex; align-items: center; justify-content: center; width: 1.5rem; height: 1.5rem; border-radius: 7px; background: #fff; color: var(--accent); font-weight: 700; font-size: 0.8rem; margin-top: 0.1rem; }
  .src { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 0.75rem; }
  .src li { padding: 1.05rem 1.3rem; background: var(--card); border-radius: var(--r); color: var(--fg-2); font-size: 0.93rem; line-height: 1.65; }
  .src b { color: var(--fg); display: block; margin-bottom: 0.15rem; }
  .src a { color: var(--accent); text-decoration: none; }
  .src a:hover { text-decoration: underline; }

  .hf-foot { margin: 5rem 0 0; padding-top: 1.5rem; border-top: 1px solid var(--line); color: var(--muted); font-size: 0.85rem; }
  .hf-link { color: inherit; text-decoration: none; }
  .hf-link:hover { color: var(--accent); text-decoration: underline; text-underline-offset: 3px; }
  .hf-link::after { content: "↗"; font-size: 0.75em; color: var(--muted); margin-left: 0.25em; }
  .hf-link:hover::after { color: var(--accent); }
  .hf-link:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 3px; }
</style>'''

BODY = r'''<div class="hf-page">
<main class="hf-main">
@@DATA@@

<p class="eyebrow">인공지능을 위한 데이터분석 (ENG3510-01) · 팀 헤드라인랩</p>
<h1 class="doc-title">같은 사건, 다른 제목<br>헤드라인 프레이밍 비교</h1>
<div class="topbar" id="topbar">
  <div class="topbar-in">
    <nav class="tabs" aria-label="섹션">
      <a class="tab" href="#overview">개요</a>
      <a class="tab" href="#top">사건별 비교</a>
      <a class="tab" href="#codebook">코드북</a>
    </nav>
    <div class="crumb" hidden><button type="button" id="crumb-back">사건별 비교</button><span class="sep">›</span><span class="cur"></span></div>
    <ul class="hf-legend">
      <li><button type="button" class="hf-lg" data-lg="0" aria-pressed="false"><span class="hf-sw" data-frame="0"></span>사실 전달</button></li>
      <li><button type="button" class="hf-lg" data-lg="1" aria-pressed="false"><span class="hf-sw" data-frame="1"></span>갈등</button></li>
      <li><button type="button" class="hf-lg" data-lg="2" aria-pressed="false"><span class="hf-sw" data-frame="2"></span>원인·책임</button></li>
      <li><button type="button" class="hf-lg" data-lg="3" aria-pressed="false"><span class="hf-sw" data-frame="3"></span>부정 결과·우려</button></li>
      <li><button type="button" class="hf-lg" data-lg="4" aria-pressed="false"><span class="hf-sw" data-frame="4"></span>긍정 성과</button></li>
      <li><button type="button" class="hf-lg" data-lg="5" aria-pressed="false"><span class="hf-sw" data-frame="5"></span>대응·조치</button></li>
      <li><button type="button" class="hf-lg" data-lg="6" aria-pressed="false"><span class="hf-sw" data-frame="6"></span>기타</button></li>
    </ul>
  </div>
</div>

<div class="hf">
  <section class="sec" id="overview">
    <h2 class="sec-h"><span class="num">1</span>개요</h2>
    <h3 class="sub-h" id="ov-info">① 기본 정보</h3>
    <div class="info-grid">
      <div class="info"><span class="info-l">기간</span><span class="info-v"><span data-draw="dFrom" data-source="summary" data-field="date_from">—</span>–<span data-draw="dTo" data-source="summary" data-field="date_to">—</span></span></div>
      <div class="info"><span class="info-l">주요 언론사</span><span class="info-v"><span data-draw="sOutlets" data-source="summary" data-field="outlets">—</span><small>곳</small></span></div>
      <div class="info"><span class="info-l">사건</span><span class="info-v"><span data-draw="sEvents" data-source="summary" data-field="events">—</span><small>개</small></span></div>
      <div class="info"><span class="info-l">헤드라인</span><span class="info-v"><span data-draw="sTotal" data-source="summary" data-field="headlines">—</span><small>건</small></span></div>
    </div>
    <div class="info wide"><span class="info-l">프로젝트 주제</span><span class="info-v">같은 사건을 다룬 여러 언론사의 뉴스 헤드라인을 모아, 언론사마다 사건을 어떤 프레임으로 제시하는지 비교</span></div>
    <div class="info wide"><span class="info-l">데이터와 라벨</span><p>빅카인즈에서 모은 헤드라인에 Claude가 코드북 v5.1로 silver 라벨을 붙였어요. 주마다 주요 언론사 12곳 중 10곳 이상이 함께 다룬 사건을 묶었고, 사건을 누르면 언론사마다 어떤 제목을 붙였는지 나란히 볼 수 있어요. 제목을 누르면 원문 기사가 새 탭에서 열려요.</p></div>

    <h3 class="sub-h" id="ov-legend">② 프레임 색 읽는 법</h3>
    <p class="hf-note">프레임 범례는 화면 위쪽 바에 계속 붙어 있어요. 색이 채워진 이름표가 메인 프레임, 테두리만 있는 이름표가 서브 프레임이에요. 프레임 이름을 누르면 그 프레임이 메인인 제목은 진하게, 서브인 제목은 반쯤 진하게 보여요.</p>
  </section>

  <div class="sec" id="top">
    <h2 class="sec-h"><span class="num">2</span>사건별 비교</h2>
    <section class="sec" id="events">
      <h3 class="sub-h" id="weeks">① 주 선택</h3>
      <div class="hf-wkrow" data-draw="weekCards" data-source="weeks" role="group" aria-label="주 선택"></div>
      <p class="hf-note">주 카드를 누르면 그 주 사건만 보여요. 처음엔 가장 최근 주가 열려 있어요. 카드의 막대는 그 주 제목 전체의 메인 프레임 비율이에요.</p>
      <h3 class="sub-h">② 사건 목록</h3>
      <p class="hf-note">사건 카드의 막대는 그 사건 제목들의 메인 프레임 비율이에요. 사건은 다룬 언론사가 많은 순서예요.</p>
      <div class="hf-events" data-draw="eventList" data-source="events">—</div>
    </section>

    <section class="sec" id="detail" hidden>
      <button type="button" class="hf-back" id="hf-back">← 사건 목록으로</button>
      <h3 class="hf-dtitle" data-draw="dTitle" data-source="events">—</h3>
      <div class="hf-kws" data-draw="dKws" data-source="events"></div>
      <p class="hf-meta" data-draw="dMeta" data-source="events">—</p>
      <p class="hf-base" data-draw="dBase" data-source="events">—</p>
      <div class="hf-bar" data-draw="dBar" data-source="events"></div>
      <p class="hf-note" data-draw="dSub" data-source="events">—</p>
      <div class="hf-group">
        <h3>종합일간지</h3>
        <div class="hf-outlets" data-draw="outletGroup" data-type="종합일간지" data-source="headlines"></div>
      </div>
      <div class="hf-group">
        <h3>경제지</h3>
        <div class="hf-outlets" data-draw="outletGroup" data-type="경제지" data-source="headlines"></div>
      </div>
      <div class="hf-group">
        <h3>방송</h3>
        <div class="hf-outlets" data-draw="outletGroup" data-type="방송" data-source="headlines"></div>
      </div>
    </section>
  </div>

  <section class="sec" id="codebook">
    <h2 class="sec-h"><span class="num">3</span>프레임 코드북 v5.1</h2>
    <h3 class="sub-h" id="cb-def">① 프레임 정의</h3>
    <dl class="cb-dl">
      <dt><span class="hf-sw" data-frame="0"></span>사실 전달</dt><dd>기본 사실 말고는 남는 표현이 없음. 의결, 상정, 추진, 비자 발급, 강화안 발표, 판결 뒤 상고·항소</dd>
      <dt><span class="hf-sw" data-frame="1"></span>갈등</dt><dd>행위자 사이의 대립과 반발, 주고받기(맞대응)를 앞세움. 강행, 반발, 퇴장, 대치, 막말, 초강수, 맞불, 항의성, 제3자의 비판·유감, 사건 뒤 당사자가 상대나 판결을 공격하는 말</dd>
      <dt><span class="hf-sw" data-frame="2"></span>원인·책임</dt><dd>이유나 책임 주체, 일이 벌어진 배경을 밝힘. ~에, ~로, ~후, 직후, 틈타, 영향, ~ 후폭풍에, 책임 규명, “대북 경고성?” 같은 해석 질문</dd>
      <dt><span class="hf-sw" data-frame="3"></span>부정 결과·우려</dt><dd>손실, 위험, 대가, 고통을 앞세움. 대상을 비꼬거나 깎아내리는 말, 나쁜 쪽 기록도 포함. 뜀박질, 토해내나, 날리나, 뒤늦게, 절망감, 비상, 주의보, 후폭풍, 파장, 개미 울린 ~, 헌정사 첫 실형</dd>
      <dt><span class="hf-sw" data-frame="4"></span>긍정 성과</dt><dd>기록, 회복, 혜택을 앞세움. 기본 사실 위에 얹은 평가와 제3자의 환영·지지. 신기록 썼다, 껑충, 회복, 다행, 대란 피했다, “환영”, “출발점 돼야”</dd>
      <dt><span class="hf-sw" data-frame="5"></span>대응·조치</dt><dd>문제를 막거나 수습하려는 대책을 앞세움. 체불 막는다, 부정행위 → 형사고발, 기관의 수습 사과, 협의, 제3자의 다짐·“~하라” 요구</dd>
      <dt><span class="hf-sw" data-frame="6"></span>기타</dt><dd>어느 쪽으로도 보기 어려운 제목. 사설의 당부 등</dd>
    </dl>

    <h3 class="sub-h" id="cb-how">② 판단 방법</h3>
    <div class="steps">
      <div class="step"><b>STEP 1</b><span>사건의 기본 사실을 제목에서 지워요.</span></div>
      <div class="step"><b>STEP 2</b><span>남은 표현을 프레임으로 바꾸고, 주절·따옴표·앞쪽 위치로 가장 강조된 것을 메인으로 붙여요.</span></div>
      <div class="step"><b>STEP 3</b><span>두 표현이 따로 있고, 한쪽이 수식어가 아니며, 우열이 갈리지 않을 때만 서브를 하나 더 붙여요.</span></div>
    </div>
    <p class="hf-note">라벨은 Claude가 코드북 v5.1로 붙인 silver 라벨이에요. 남는 말이 거의 없는 제목은 걸러내기 모델이 사실 전달로 두고, 거의 같은 제목은 앞 제목 라벨을 따랐어요. 이런 제목에는 “자동”이 붙어 있고, 걸러낸 것 중 일부는 Claude가 다시 봤어요. 예전 v3 라벨이 있는 제목은 지금 라벨과 메인이 달라졌을 때 “v3: …”로 보여줘요. 사진 설명 제목과 개인 피해자 중심 범죄 사건은 뺐고, 주가처럼 날마다 방향이 바뀌는 지표는 날짜별로 따로 묶었어요.</p>

    <h3 class="sub-h" id="cb-rules">③ v5·v5.1 세부 규칙</h3>
    <p class="hf-note">같은 제목이면 누가 봐도 같은 라벨이 나오도록 v5에서 경계를 정했고, v5.1에서 두 가지를 다듬었어요.</p>
    <ol class="rules">
      <li><span>기본 사실은 중심 사건 하나예요. 그 사건 제목 절반 이상에 나오는 수치·대가·기록·결과 표현(“역대 최대”, “열차 지연 우려”)도 기본 사실이에요.</span></li>
      <li><span>사건 자체가 비난·항의면 그 비난과 같은 방향의 말(“규탄”, “반발”)은 기본 사실이고, 언론사가 덧붙인 “막말”, “발끈” 같은 말만 갈등이에요.</span></li>
      <li><span>단서 표에 없는 약한 말 하나만 남으면(“또”, “이번엔”, “7개만”, “대폭”) 사실 전달이에요.</span></li>
      <li><span>연설·담화처럼 발언이 곧 사건이면 그 인용은 기본 사실이에요. 사건 뒤 당사자의 사과·해명은 사실 전달, 상대나 판결을 공격하는 말만 갈등이에요.</span></li>
      <li><span>제3자 반응은 환영·지지 → 긍정 성과, 다짐·요구 → 대응·조치, 비판·유감 → 갈등이에요.</span></li>
      <li><span>질문은 평가가 담긴 동사(“날리나”)일 때만 프레임이고, “몰수되나”처럼 중립 동사거나 두 해석을 같이 물으면 사실 전달이에요. 전망(“청문회 달굴 듯”)도 사실 전달이에요.</span></li>
      <li><span>대책 발표 사건은 문제와 대책을 함께 담으면(“체불 막는다”, “가정폭력 피해자 원치 않아도 처벌”) 대응·조치, 대책 이름·절차만 담으면 사실 전달이에요.</span></li>
      <li><span>언론사가 따옴표 없이 직접 쓴 평가성 꾸밈말(“운동권 노후 보장 논란 민주유공자법”)도 프레임으로 봐요. 주절과 프레임이 다르면 앞에 나온 쪽이 메인, 뒤가 서브예요.</span></li>
      <li><span>해설 기사는 뺐고, 사설은 평가어가 있으면 그 프레임, 당부만 있으면 기타예요. 사람 이야기(인간적 흥미)는 따로 프레임이 없어요.</span></li>
    </ol>

    <h3 class="sub-h" id="cb-src">④ 어디서 가져왔나요</h3>
    <ul class="src">
      <li><b>갈등, 원인·책임, 경제적 결과</b>Semetko와 Valkenburg가 뉴스에서 정리한 다섯 가지 일반 프레임(갈등, 인간적 흥미, 경제적 결과, 도덕, 책임 귀인)에서 가져왔어요. 경제적 결과는 득실 방향에 따라 긍정 성과와 부정 결과·우려로 나눴어요. <a href="https://doi.org/10.1111/j.1460-2466.2000.tb02843.x" target="_blank" rel="noopener">Semetko &amp; Valkenburg, Framing European politics, Journal of Communication</a></li>
      <li><b>원인·책임, 대응·조치</b>Entman이 말한 프레임의 네 가지 기능 중 원인 해석과 해결책 제시에 맞춰 나눴어요. <a href="https://doi.org/10.1111/j.1460-2466.1993.tb01304.x" target="_blank" rel="noopener">Entman, Framing: Toward clarification of a fractured paradigm, Journal of Communication</a></li>
      <li><b>헤드라인 단위 분류</b>기사 전체가 아니라 제목 하나에 프레임을 붙이는 방식은 이 연구를 참고했어요. <a href="https://aclanthology.org/K19-1047/" target="_blank" rel="noopener">Liu et al., Detecting Frames in News Headlines, CoNLL</a> · 프레임 코드북을 사람이 함께 만드는 방법은 <a href="https://aclanthology.org/P15-2072/" target="_blank" rel="noopener">Card et al., The Media Frames Corpus, ACL</a></li>
      <li><b>사실 전달, 기타</b>선행 연구의 범주가 아니라 이 프로젝트에서 둔 범주예요. 제목이 짧아 프레임이 드러나지 않는 경우를 따로 세기 위해서예요.</li>
    </ul>
  </section>
</div>
'''

NAV_JS = r'''<script>
  (function () {
    const tabs = [...document.querySelectorAll('.tab')];
    const targets = tabs.map((a) => document.querySelector(a.getAttribute('href')));
    const tabBox = document.querySelector('.tabs'), crumb = document.querySelector('.crumb');
    const detail = document.querySelector('#detail');
    document.querySelector('#crumb-back').addEventListener('click', () => document.querySelector('#hf-back').click());
    function update() {
      const inDetail = !detail.hidden;
      tabBox.hidden = inDetail; crumb.hidden = !inDetail;
      if (inDetail) { const ev = HF.current(); crumb.querySelector('.cur').textContent = ev ? ev.event : ''; }
      const y = 160; let cur = 0;
      targets.forEach((t, i) => { if (t && t.getBoundingClientRect().top <= y) cur = i; });
      if (window.innerHeight + window.scrollY >= document.body.scrollHeight - 4) cur = targets.length - 1;
      tabs.forEach((a, i) => a.classList.toggle('on', i === cur));
    }
    new MutationObserver(update).observe(detail, {attributes: true, attributeFilter: ['hidden']});
    window.addEventListener('scroll', update, {passive: true});
    window.addEventListener('resize', update);
    update();
  })();
</script>'''

# ── 1. 원문 URL 붙이기 ──
n1 = lambda t: re.sub(r"\s+", "", str(t or ""))
n2 = lambda t: re.sub(r"[^0-9A-Za-z가-힣一-鿿]", "", str(t or ""))
exact, loose = {}, {}
for f in sorted(RAW.glob("NewsResult_*.xlsx")):
    ws = openpyxl.load_workbook(f, read_only=True).active
    ws.reset_dimensions()
    it = ws.iter_rows(values_only=True)
    H = {h: i for i, h in enumerate(next(it))}
    for r in it:
        u = r[H["URL"]]
        if u:
            o, t, day = r[H["언론사"]], r[H["제목"]], str(r[H["일자"]])
            # 같은 제목이 다른 날 또 나오는 경우(속보 등)가 있어 날짜까지 맞춘 것을 먼저 쓴다
            for k in ((o, day, n1(t)), (o, n1(t))):
                exact.setdefault(k, u)
            for k in ((o, day, n2(t)), (o, n2(t))):
                loose.setdefault(k, u)

KEY = "window.HF_DATA = "
a = html.index(KEY) + len(KEY)
data, ln = json.JSONDecoder().raw_decode(html[a:])
cols = data["cols"]
io, ih, idt = cols.index("outlet"), cols.index("headline"), cols.index("date")
cols.append("url")
missing = dated = 0
for r in data["rows"]:
    o, t, day = r[io], r[ih], str(r[idt]).replace("-", "")
    u = (exact.get((o, day, n1(t))) or loose.get((o, day, n2(t)))
         or exact.get((o, n1(t))) or loose.get((o, n2(t))))
    missing += u is None
    dated += bool(exact.get((o, day, n1(t))) or loose.get((o, day, n2(t))))
    r.append(u)
payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = html[:a] + payload + html[a + ln:]
print(f"원문 링크: {len(data['rows']) - missing:,} / {len(data['rows']):,}건 (날짜까지 맞음 {dated:,}건)")

# ── 2. 쪼개기: 데이터 스크립트, 그리기 스크립트 ──
ds = html.rindex("<script>", 0, a)
de = html.index("</script>", a) + len("</script>")
data_script = html[ds:de]
ls = html.index("<script>\n  dash.calc(")
logic = html[ls:]

old = "const t = document.createElement('span'); t.textContent = d.headline;"
assert old in logic, "build_final_html.py의 제목 그리기 코드가 바뀌었어요"
logic = logic.replace(old, "const t = document.createElement('span'); if (d.url) { const a = document.createElement('a'); a.className = 'hf-link'; a.href = d.url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = d.headline; a.title = '원문 기사 새 탭으로 열기'; t.append(a); } else { t.append(d.headline); }")
tail = "</p>\n</div>\n<script>window.dash._all();</script>"
assert tail in logic
logic = logic.replace(tail, "</p>\n</main>\n</div>\n<script>window.dash._all();</script>\n" + NAV_JS, 1)

head = html[: html.index("<style>")]
out = head + CSS + "\n</head>\n<body>\n" + BODY.replace("@@DATA@@", data_script) + "\n" + logic
PAGE.write_text(out, encoding="utf-8")
print("저장:", PAGE)
