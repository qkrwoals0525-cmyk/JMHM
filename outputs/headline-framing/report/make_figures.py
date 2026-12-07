"""결과보고서 그림 만들기 (figures/*.png).

    python outputs/headline-framing/report/make_figures.py
"""
from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

HERE = Path(__file__).resolve().parent
HF = HERE.parent
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

INK = "#1f2933"
MUTED = "#6b7280"
BLUE = "#2f6db5"
ORANGE = "#d9822b"
GREY = "#9aa5b1"


def box(ax, x, y, w, h, title, sub, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="white", ec=color, lw=1.6))
    ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=10.5, color=INK, weight="bold")
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=8.3, color=MUTED, linespacing=1.3)


def arrow(ax, x1, y1, x2, y2, color=GREY):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, shrinkA=0, shrinkB=0))


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(10, 4.3))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.3)
    ax.axis("off")
    w, h = 1.75, 1.05
    xs = [0.1, 2.1, 4.1, 6.1, 8.1]
    y1 = 2.95
    row1 = [
        ("① 수집", "빅카인즈 8주\n12개 언론사", ),
        ("② 사건 묶기", "제목 유사도 0.5\n사건 233개", ),
        ("③ 걸러내기", "모델 확률 ≥ 0.97\n→ 사실 전달 (24%)", ),
        ("④ Claude 라벨링", "코드북 v5.1 스킬\n6,549건 silver", ),
        ("⑤ 분석·대시보드", "언론사별 비교\n검증 30건", ),
    ]
    for x, (t, s) in zip(xs, row1):
        box(ax, x, y1, w, h, t, s, BLUE)
    for i in range(4):
        arrow(ax, xs[i] + w, y1 + h / 2, xs[i + 1], y1 + h / 2, BLUE)

    # 코드북 (가운데 아래) — 라벨링과 확장이 같은 규칙을 쓴다
    cx, cy, cw, ch = 4.1, 1.35, 1.75, 1.05
    box(ax, cx, cy, cw, ch, "코드북 v5.1", "프레임 7개\n판단 절차·추가 규칙", INK)
    arrow(ax, cx + cw * 0.75, cy + ch, xs[3] + w * 0.25, y1, INK)

    # 확장 (아래 줄)
    y2 = 0.15
    row2 = [
        (6.1, "⑥ 크롬 확장", "코드북 + 팀 예시 12건\nGemini 무료 티어"),
        (8.1, "⑦ 네이버 뉴스 화면", "제목 아래 프레임·근거\n언론사 비교 패널"),
    ]
    for x, t, s in row2:
        box(ax, x, y2, w, h, t, s, ORANGE)
    arrow(ax, 6.1 + w, y2 + h / 2, 8.1, y2 + h / 2, ORANGE)
    arrow(ax, cx + cw, cy + ch * 0.35, 6.1, y2 + h * 0.75, ORANGE)
    arrow(ax, xs[3] + w * 0.6, y1, 6.1 + w * 0.6, y2 + h, ORANGE)
    ax.text(7.55, 2.18, "팀 라벨 6,308건을\n판단 예시로", fontsize=8, color=ORANGE, ha="left", va="center")

    ax.text(0.1, 4.15, "분석 (훈민)", fontsize=9, color=BLUE, weight="bold")
    ax.text(0.1, 0.55, "실시간 도구 (재민)", fontsize=9, color=ORANGE, weight="bold")
    ax.text(0.1, 0.25, "두 사람의 Claude가 context/ 폴더(STATUS·DECISIONS·로그)로\n진행 상황과 결정을 주고받음", fontsize=8, color=MUTED, va="center")
    fig.tight_layout()
    fig.savefig(OUT / "fig1_pipeline.png", dpi=200)
    plt.close(fig)


def fig_outlets():
    rows = list(csv.DictReader(open(HF / "experiments/analysis/outlet_result.csv", encoding="utf-8-sig")))
    rows.sort(key=lambda r: float(r["사건 대비 평가(%p)"]))
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for i, r in enumerate(rows):
        v = float(r["사건 대비 평가(%p)"])
        lo, hi = [float(x) for x in r["95% 구간"].split("~")]
        sig = lo > 0 or hi < 0
        c = (BLUE if v < 0 else ORANGE) if sig else GREY
        ax.plot([lo, hi], [i, i], color=c, lw=2.2, solid_capstyle="round")
        ax.plot(v, i, "o", color=c, ms=6.5, mec="white", mew=1)
        ax.text(13.8, i, f"n={int(r['n']):,}", va="center", fontsize=8, color=MUTED)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{r['outlet']} ({r['유형'].replace('종합일간지', '종합')})" for r in rows], fontsize=9)
    ax.set_xlim(-9, 16)
    ax.set_xlabel("같은 사건의 다른 언론사 평균 대비 '평가 프레임' 비율 차이 (%p, 95% 사건 단위 부트스트랩 구간)", fontsize=8.5)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e5e7eb", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylim(-1.4, len(rows) - 0.5)
    ax.text(-8.8, -1.05, "← 평가를 덜 붙임", fontsize=8.5, color=BLUE)
    ax.text(9.0, -1.05, "평가를 더 붙임 →", fontsize=8.5, color=ORANGE)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_outlets.png", dpi=200)
    plt.close(fig)


def fig_extension():
    """확장 정확도 시험 결과 (score.py가 만든 score.json이 있을 때만)."""
    p = HF / "experiments/extension_eval/results/summary.json"
    if not p.exists():
        return
    d = json.loads(p.read_text(encoding="utf-8"))
    labels = [x["label"] for x in d["bars"]]
    acc = [x["acc"] * 100 for x in d["bars"]]
    kap = [x["kappa"] for x in d["bars"]]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ys = range(len(labels))[::-1]
    ax.barh(list(ys), acc, color=[ORANGE if x.get("ext") else GREY for x in d["bars"]], height=0.55)
    for y, a, k in zip(ys, acc, kap):
        ax.text(a + 1, y, f"{a:.0f}%  (κ {k:.2f})", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(list(ys))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, 115)
    ax.set_xlabel("메인 프레임 일치율 (%)", fontsize=9)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(OUT / "fig3_extension.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    fig_pipeline()
    fig_outlets()
    fig_extension()
    print("그림 →", OUT)
