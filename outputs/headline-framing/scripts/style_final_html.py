"""최종 대시보드(pages/final_dashboard.html)에 발표용 디자인과 원문 기사 링크를 입힌다.

사용법 (JMHM 저장소 루트에서, build_final_html.py 다음에):
    python outputs/headline-framing/scripts/build_final_html.py
    python outputs/headline-framing/scripts/style_final_html.py

하는 일
- 디자인: 첫 화면에 핵심 숫자(빅카인즈에서 수집한 기사 수 포함), 위쪽에 붙는 탭(개요·사건별 비교·코드북) + 프레임 범례 바,
  번호 배지 섹션, 회색 카드, 개요의 결과 차트(전체 프레임 비율, 언론사별 평가 덧붙이기),
  사건 상세 맨 위의 "언론사 12곳 한눈에" 줄, 스크롤할 때 나타나는 효과.
  언론사별 차트 숫자는 experiments/analysis/outlet_result.csv를 그대로 읽는다.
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

  /* hero */
  .hero { padding: 1rem 0 3.25rem; }
  .hero-eyebrow { display: inline-flex; align-items: center; margin: 0 0 1.4rem; padding: .35rem .85rem; border-radius: 999px; background: var(--accent-soft); font-size: .88rem; font-weight: 600; color: var(--accent); }
  .hero-t { margin: 0; font-size: clamp(2.6rem, 5.4vw, 4.2rem); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
  .hero-t em { font-style: normal; background: linear-gradient(90deg, #2f6bdc, #E27A2E); -webkit-background-clip: text; background-clip: text; color: transparent; }
  .hero-lead { margin: 1.3rem 0 0; max-width: 40rem; font-size: 1.08rem; line-height: 1.75; color: var(--fg-2); }
  .hero-stats { display: grid; grid-template-columns: 1.35fr repeat(4, minmax(0, 1fr)); gap: 1rem; margin: 2.6rem 0 0; }
  @media (max-width: 900px) { .hero-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .hero-stats .big { grid-column: 1 / -1; } }
  .hero-stats div { display: flex; flex-direction: column-reverse; justify-content: flex-end; gap: .35rem; background: var(--card); border-radius: 16px; padding: 1.15rem 1.3rem; }
  .hero-stats dt { font-size: .86rem; color: var(--muted); }
  .hero-stats dd { margin: 0; font-size: 1.75rem; font-weight: 800; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .hero-stats dd small { font-size: .95rem; font-weight: 600; color: var(--fg-2); margin-left: 2px; }
  .hero-stats .big { background: linear-gradient(135deg, #2f6bdc, #5b8cff); box-shadow: 0 12px 28px -14px rgba(47,107,220,.7); }
  .hero-stats .big dt { color: rgba(255,255,255,.85); }
  .hero-stats .big dd, .hero-stats .big dd small { color: #fff; }
  .hero-stats .big dd { font-size: 2.15rem; }
  .nojs { margin: 0 0 1.5rem; padding: 1rem 1.2rem; border-radius: 12px; background: #fff4e5; color: #8a4b00; font-size: .92rem; line-height: 1.6; }
  .hero-note { margin: .9rem 0 0; font-size: .85rem; color: var(--muted); }

  .topbar { margin-top: 0; border-top: 0; border-top: 1px solid var(--line); box-shadow: 0 8px 24px -18px rgba(15, 25, 50, .25); }

  /* results */
  .res-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
  .res-card { background: var(--card); border-radius: 18px; padding: 1.6rem 1.75rem; display: flex; flex-direction: column; gap: 1rem; }
  .res-h { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; flex-wrap: wrap; }
  .res-h b { font-size: 1.1rem; font-weight: 800; letter-spacing: -0.01em; }
  .res-h span { font-size: .85rem; color: var(--muted); }
  .res-big { font-size: 2.6rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1; color: var(--accent); font-variant-numeric: tabular-nums; }
  .res-big small { font-size: 1rem; font-weight: 600; color: var(--fg-2); margin-left: .4rem; letter-spacing: 0; }
  .res-card .hf-bar { height: 2.6rem; border-radius: 12px; }
  .fp { display: grid; grid-template-columns: 5.5rem minmax(0, 1fr) 4.2rem; column-gap: 1rem; row-gap: .15rem; align-items: center; font-size: .9rem; }
  .fp-axis { grid-column: 2; position: relative; height: 1.4rem; font-size: .75rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  .fp-axis span { position: absolute; transform: translateX(-50%); bottom: 0; }
  .fp-n { font-weight: 600; white-space: nowrap; }
  .fp-n small { display: block; font-size: .72rem; font-weight: 400; color: var(--muted); }
  .fp-tr { position: relative; height: 2.1rem; }
  .fp-tr::before { content: ""; position: absolute; left: 0; right: 0; top: 50%; border-top: 1px dashed #dde0e5; }
  .fp-zero { position: absolute; top: -.2rem; bottom: -.2rem; width: 0; border-left: 1.5px solid #b5bac2; }
  .fp-ci { position: absolute; top: 50%; height: 4px; margin-top: -2px; border-radius: 999px; background: var(--c); opacity: .35; transform-origin: left; transform: scaleX(0); transition: transform .8s cubic-bezier(.2,.7,.2,1); }
  .fp-dot { position: absolute; top: 50%; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%; background: var(--c); box-shadow: 0 0 0 3px #fff; transform: scale(0); transition: transform .5s cubic-bezier(.3,1.6,.5,1) .35s; }
  .fp.on .fp-ci { transform: scaleX(1); } .fp.on .fp-dot { transform: scale(1); }
  .fp-v { text-align: right; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--c); }
  .fp-key { display: flex; gap: 1.2rem; flex-wrap: wrap; font-size: .82rem; color: var(--fg-2); }
  .fp-key i { display: inline-block; width: .7rem; height: .7rem; border-radius: 50%; margin-right: .35rem; vertical-align: -1px; }

  /* outlet strip in detail */
  .strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 9.5rem), 1fr)); gap: .6rem; }
  .strip-c { all: unset; box-sizing: border-box; cursor: pointer; background: var(--card); border-radius: 12px; padding: .7rem .8rem; display: flex; flex-direction: column; gap: .45rem; transition: background .15s, transform .15s; }
  .strip-c:hover { background: #fff; box-shadow: 0 0 0 1.5px var(--accent); transform: translateY(-1px); }
  .strip-c:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .strip-n { display: flex; justify-content: space-between; font-size: .82rem; font-weight: 700; }
  .strip-n small { font-weight: 400; color: var(--muted); }
  .strip-d { display: flex; flex-wrap: wrap; gap: 3px; min-height: 10px; }
  .strip-d i { width: 10px; height: 10px; border-radius: 3px; }
  .strip-e { font-size: .75rem; color: var(--muted); }
  .hf-out { scroll-margin-top: 6rem; }
  .hf-out.flash { animation: flash 1.2s ease; }
  @keyframes flash { 0%, 40% { box-shadow: 0 0 0 2px var(--accent); } 100% { box-shadow: 0 0 0 2px transparent; } }

  /* polish */
  .num { background: linear-gradient(135deg, #2f6bdc, #5b8cff); color: #fff; box-shadow: 0 6px 14px -6px rgba(47,107,220,.6); }
  .hf-ev:hover { transform: translateY(-3px); }
  .hf-ev { transition: background .15s, border-color .15s, box-shadow .2s, transform .2s; }
  .hf-wkrow { display: grid; grid-template-columns: repeat(auto-fill, minmax(6.5rem, 1fr)); gap: .6rem; overflow: visible; min-height: 0; padding: 0; }
  .hf-wc { width: auto; padding: .8rem .8rem; }
  .hf-wc-n { white-space: normal; word-break: keep-all; }
  .js .rv { opacity: 0; transform: translateY(18px); transition: opacity .6s ease, transform .6s cubic-bezier(.2,.7,.2,1); }
  .js .rv.in { opacity: 1; transform: none; }
  @media (prefers-reduced-motion: reduce) { .js .rv, .hc-list li, .fp-ci, .fp-dot { opacity: 1 !important; transform: none !important; transition: none !important; animation: none !important; } }
</style>'''

BODY = r'''<div class="hf-page">
<main class="hf-main">
@@DATA@@

<noscript><p class="nojs">지금은 미리보기 화면이라 사건 목록과 차트가 안 보여요. 파일을 Chrome·Safari·Edge 같은 브라우저로 열어 주세요. (아이패드·아이폰 파일 앱 미리보기에서는 스크립트가 돌지 않아요.)</p></noscript>
<header class="hero" id="hero">
  <p class="hero-eyebrow">인공지능을 위한 데이터분석 (ENG3510-01) · 팀 헤드라인랩</p>
  <h1 class="hero-t">같은 사건,<br><em>다른 제목</em></h1>
  <p class="hero-lead">주요 언론사 12곳이 같은 사건에 붙인 헤드라인을 8주 동안 모아, 사실만 전하는지 아니면 갈등·책임·우려 같은 평가를 덧붙이는지 프레임으로 나눠 비교했어요.</p>
  <dl class="hero-stats">
    <div class="big"><dt>빅카인즈에서 수집한 기사</dt><dd><span id="raw-n">@@RAWN@@</span><small>건</small></dd></div>
    <div><dt>기간</dt><dd><span data-draw="dFrom" data-source="summary" data-field="date_from">—</span>–<span data-draw="dTo" data-source="summary" data-field="date_to">—</span></dd></div>
    <div><dt>주요 언론사</dt><dd><span data-draw="sOutlets" data-source="summary" data-field="outlets">—</span><small>곳</small></dd></div>
    <div><dt>같이 다룬 사건</dt><dd><span data-draw="sEvents" data-source="summary" data-field="events">—</span><small>개</small></dd></div>
    <div><dt>라벨 붙인 헤드라인</dt><dd><span data-draw="sTotal" data-source="summary" data-field="headlines">—</span><small>건</small></dd></div>
  </dl>
  <p class="hero-note">같은 기간 주요 언론사 12곳의 정치·경제·사회 기사를 모두 받은 뒤, 주마다 10곳 이상이 함께 다룬 사건의 제목만 골라 프레임을 붙였어요.</p>
</header>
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
    <h3 class="sub-h" id="ov-info">① 프로젝트 소개</h3>
    <div class="info wide"><span class="info-l">프로젝트 주제</span><span class="info-v">같은 사건을 다룬 여러 언론사의 뉴스 헤드라인을 모아, 언론사마다 사건을 어떤 프레임으로 제시하는지 비교</span></div>
    <div class="info wide"><span class="info-l">데이터와 라벨</span><p>빅카인즈에서 모은 헤드라인에 Claude가 코드북 v5.1로 silver 라벨을 붙였어요. 주마다 주요 언론사 12곳 중 10곳 이상이 함께 다룬 사건을 묶었고, 사건을 누르면 언론사마다 어떤 제목을 붙였는지 나란히 볼 수 있어요. 제목을 누르면 원문 기사가 새 탭에서 열려요.</p></div>

    <h3 class="sub-h" id="ov-result">② 한눈에 보는 결과</h3>
    <div class="res-grid">
      <div class="res-card">
        <div class="res-h"><b>헤드라인 전체의 메인 프레임</b><span id="res-all-n"></span></div>
        <div class="res-big" id="res-eval">—</div>
        <div class="hf-bar" id="res-all"></div>
        <p class="hf-note">대부분은 사실만 전해요. 나머지 제목에 갈등·부정 결과·원인 같은 평가가 붙어요. 막대에 마우스를 올리면 비율이 보여요.</p>
      </div>
      <div class="res-card">
        <div class="res-h"><b>언론사별 평가 덧붙이기 — 같은 사건 안에서 비교</b><span>사건 대비 평가 비율 차이(%p), 95% 구간</span></div>
        <div class="fp-key"><span><i style="background:#2f6bdc"></i>평균보다 더 붙임</span><span><i style="background:#E27A2E"></i>평균보다 덜 붙임</span><span><i style="background:#b5bac2"></i>차이가 뚜렷하지 않음 (구간이 0을 넘음)</span></div>
        <div class="fp" id="res-fp"></div>
        <p class="hf-note">같은 사건을 다룬 12곳 평균과 비교해, 그 언론사 제목에 평가 프레임이 얼마나 더(+) 또는 덜(−) 붙는지예요. 차이는 통계적으로 있지만(사건 안 순열 p 0.0005) 크기는 작아요(Cramér V 0.060). 제목에 평가를 덧붙이는 방식의 차이일 뿐, 정치적 성향을 뜻하지 않아요. 출처: <code>experiments/analysis/RESULT.md</code></p>
      </div>
    </div>

    <h3 class="sub-h" id="ov-legend">③ 프레임 색 읽는 법</h3>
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
      <div class="hf-group"><h3>언론사 12곳 한눈에</h3><div class="strip" id="strip"></div><p class="hf-note">점 하나가 제목 하나예요. 누르면 그 언론사 카드로 가요.</p></div>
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

EXTRA_JS = r'''<script>
  window.HF_OUTLETS = @@OUTLETS@@;
  (function () {
    const rows = dash.data('headlines').data;
    const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
    const fi = (name) => Math.max(0, HF.names.indexOf(name));
    
    const byEv = {};
    rows.forEach((r) => { (byEv[r.eid] = byEv[r.eid] || []).push(r); });

    // overall bar
    const all = {};
    HF.keys.forEach((k, i) => { all[k] = rows.filter((r) => r.frame === HF.names[i]).length / rows.length; });
    HF.segments(document.getElementById('res-all'), all, true);
    const evalShare = 1 - all.f_fact;
    document.getElementById('res-eval').innerHTML = `${Math.round(evalShare * 1000) / 10}%<small>의 제목에 평가 프레임이 붙었어요</small>`;
    document.getElementById('res-all-n').textContent = `${rows.length.toLocaleString('en-US')}건`;

    // forest plot
    const fp = document.getElementById('res-fp');
    const O = (window.HF_OUTLETS || []).slice().sort((a, b) => b.d - a.d);
    if (fp && O.length) {
      const lo = Math.floor(Math.min(...O.map((o) => o.lo)) / 5) * 5, hi = Math.ceil(Math.max(...O.map((o) => o.hi)) / 5) * 5;
      const x = (v) => `${((v - lo) / (hi - lo)) * 100}%`;
      let html = '<span></span><div class="fp-axis">';
      for (let t = lo; t <= hi; t += 5) html += `<span style="left:${x(t)}">${t > 0 ? '+' : ''}${t}</span>`;
      html += '</div><span></span>';
      O.forEach((o) => {
        const c = o.lo > 0 ? '#2f6bdc' : o.hi < 0 ? '#E27A2E' : '#b5bac2';
        html += `<span class="fp-n">${esc(o.outlet)}<small>${esc(o.type)} · ${o.n.toLocaleString('en-US')}건</small></span>
          <div class="fp-tr" style="--c:${c}" title="${esc(o.outlet)} ${o.d > 0 ? '+' : ''}${o.d}%p (95% ${o.lo} ~ ${o.hi})"><span class="fp-zero" style="left:${x(0)}"></span><span class="fp-ci" style="left:${x(o.lo)};width:calc(${x(o.hi)} - ${x(o.lo)})"></span><span class="fp-dot" style="left:${x(o.d)}"></span></div>
          <span class="fp-v" style="--c:${c === '#b5bac2' ? 'var(--muted)' : c}">${o.d > 0 ? '+' : ''}${o.d.toFixed(1)}</span>`;
      });
      fp.innerHTML = html;
    }

    // detail: outlet strip
    const strip = document.getElementById('strip');
    HF.drawStrip = () => {
      if (!strip || !HF.sel) return;
      const rs = byEv[HF.sel] || [];
      strip.replaceChildren();
      HF.order.forEach((o) => {
        const mine = rs.filter((r) => r.outlet === o);
        const b = document.createElement('button'); b.type = 'button'; b.className = 'strip-c';
        b.innerHTML = `<span class="strip-n">${esc(o)}<small>${mine.length}건</small></span>` + (mine.length
          ? `<span class="strip-d">${mine.map((r) => { const i = fi(r.frame); return `<i data-f="${i}" style="background:${HF.color(i)}" title="${esc(r.frame)} · ${esc(r.headline)}"></i>`; }).join('')}</span>`
          : '<span class="strip-e">제목 없음</span>');
        b.addEventListener('click', () => { const c = document.getElementById('out-' + o); if (c) { c.scrollIntoView({behavior: 'smooth', block: 'start'}); c.classList.remove('flash'); void c.offsetWidth; c.classList.add('flash'); } });
        strip.append(b);
      });
    };
    new MutationObserver(() => { if (!document.getElementById('detail').hidden) HF.drawStrip(); }).observe(document.getElementById('detail'), {attributes: true, attributeFilter: ['hidden']});

    // reveal on scroll + count-up
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    document.documentElement.classList.add('js');
    const targets = document.querySelectorAll('.sec-h, .sub-h, .info, .res-card, .cb-dl, .step, .rules li, .src li, .hero-stats div');
    targets.forEach((el) => el.classList.add('rv'));
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); e.target.querySelectorAll && e.target.querySelectorAll('.fp').forEach((f) => f.classList.add('on')); io.unobserve(e.target); } }), {threshold: 0.12});
    targets.forEach((el) => io.observe(el));
    if (reduce) { targets.forEach((el) => el.classList.add('in')); document.querySelectorAll('.fp').forEach((f) => f.classList.add('on')); }
    document.querySelectorAll('.hero-stats dd > span').forEach((el) => {
      const txt = el.textContent; if (!/^[\d,]+$/.test(txt) || reduce) return;
      const end = Number(txt.replace(/,/g, '')), t0 = performance.now(), dur = 1100;
      const step = (t) => { const p = Math.min(1, (t - t0) / dur), v = Math.round(end * (1 - Math.pow(1 - p, 3))); el.textContent = v.toLocaleString('en-US'); if (p < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    });
  })();
</script>'''

# ── 1. 원문 URL 붙이기 ──
n1 = lambda t: re.sub(r"\s+", "", str(t or ""))
n2 = lambda t: re.sub(r"[^0-9A-Za-z가-힣一-鿿]", "", str(t or ""))
exact, loose = {}, {}
raw_days = []  # 수집한 기사 수(대시보드 기간 안)를 세기 위해 기사마다 날짜를 모은다
for f in sorted(RAW.glob("NewsResult_*.xlsx")):
    ws = openpyxl.load_workbook(f, read_only=True).active
    ws.reset_dimensions()
    it = ws.iter_rows(values_only=True)
    H = {h: i for i, h in enumerate(next(it))}
    for r in it:
        if r[H["일자"]]:
            raw_days.append(str(r[H["일자"]]))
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
logic = logic.replace("const card = document.createElement('div'); card.className = 'hf-out';", "const card = document.createElement('div'); card.className = 'hf-out'; card.id = 'out-' + o;")
logic = logic.replace(tail, "</p>\n</main>\n</div>\n<script>window.dash._all();</script>\n" + NAV_JS, 1)

head = html[: html.index("<style>")]
import csv
with open(BASE / "experiments" / "analysis" / "outlet_result.csv", encoding="utf-8-sig", newline="") as f:
    outlets = []
    for r in csv.DictReader(f):
        lo, hi = [float(v) for v in r["95% 구간"].replace("−", "-").split("~")]
        outlets.append({"outlet": r["outlet"], "type": r["유형"], "n": int(r["n"]), "d": float(r["사건 대비 평가(%p)"]), "lo": lo, "hi": hi})
logic = logic.replace("</body>", EXTRA_JS.replace("@@OUTLETS@@", json.dumps(outlets, ensure_ascii=False)) + "\n</body>", 1)

d0 = min(str(r[idt]) for r in data["rows"]).replace("-", "")
d1 = max(str(r[idt]) for r in data["rows"]).replace("-", "")
raw_n = sum(d0 <= d <= d1 for d in raw_days)
print(f"수집한 기사 ({d0}~{d1}): {raw_n:,}건")
BODY = BODY.replace("@@RAWN@@", f"{raw_n:,}")

# 첫 화면 숫자는 파일에 미리 적어 둔다. 아이패드 파일 앱 미리보기처럼 스크립트가 안 도는 곳에서도 보이게 (스크립트가 돌면 같은 값으로 다시 채움)
md = lambda d: f"{int(d[4:6])}.{int(d[6:8])}"
ie = cols.index("eid")
baked = {"dFrom": md(d0), "dTo": md(d1), "sOutlets": str(len({r[io] for r in data["rows"]})),
         "sEvents": str(len({r[ie] for r in data["rows"]})), "sTotal": f"{len(data['rows']):,}"}
for name, val in baked.items():
    BODY = re.sub(r'(<span data-draw="%s"[^>]*>)—(</span>)' % name, lambda m: m.group(1) + val + m.group(2), BODY)

out = head + CSS + "\n</head>\n<body>\n" + BODY.replace("@@DATA@@", data_script) + "\n" + logic
PAGE.write_text(out, encoding="utf-8")
print("저장:", PAGE)
