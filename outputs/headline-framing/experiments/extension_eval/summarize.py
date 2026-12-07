"""시험 결과(results/*.jsonl)를 보고서용 요약(results/summary.json)으로 만든다.

    python outputs/headline-framing/experiments/extension_eval/summarize.py
보고서: outputs/headline-framing/report/build_report.js 가 읽는다.
"""
from pathlib import Path
from collections import Counter
import json
import statistics
import sys

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]


def kappa(pairs):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None and a != "모름"]
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return n, po, (po - pe) / (1 - pe) if pe < 1 else 0.0


def binary(pairs):
    return kappa([(a == "사실 전달", b == "사실 전달") for a, b in pairs if a and b and a != "모름"])


def load(name):
    p = RES / name
    last = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r["id"] not in last or not r.get("error"):
                last[r["id"]] = r
    return [r for r in last.values() if not r.get("error")]


def med(recs):
    xs = [r["llmMs"] for r in recs if r.get("llmMs")]
    return statistics.median(xs) / 1000 if xs else float("nan")


def main():
    single = load("single_gemini-3.5-flash-lite.jsonl")
    cluster = load("cluster_gemini-3.5-flash.jsonl")
    val = [r for r in single if r["set"] == "검증30"]
    held = [r for r in single if r["set"] == "silver"]
    labs = [l for r in cluster for l in r["labels"]]

    def row(name, model, pairs, sec):
        n, acc, k = kappa(pairs)
        _, _, kb = binary(pairs)
        return [name, model, str(n), f"{acc*100:.0f}%", f"{k:.2f}", f"{kb:.2f}", f"{sec:.1f}초"], (n, acc, k)

    rows, stats = [], {}
    for key, name, pairs, model, sec in [
        ("val_h", "검증 30건 vs 훈민", [(r["gold"]["훈민"], r["pred"]) for r in val], "flash-lite", med(val)),
        ("val_j", "검증 30건 vs 재민", [(r["gold"]["재민"], r["pred"]) for r in val], "flash-lite", med(val)),
        ("val_s", "검증 30건 vs 팀 Claude 라벨", [(r["gold"]["silver"], r["pred"]) for r in val], "flash-lite", med(val)),
        ("held", "처음 보는 사건 제목 (기사 하나)", [(r["gold"]["silver"], r["pred"]) for r in held], "flash-lite", med(held)),
        ("clu", "처음 보는 사건 7개 (사건 비교)", [(l["gold"]["silver"], l.get("pred")) for l in labs], "flash", med(cluster)),
    ]:
        rw, st = row(name, model, pairs, sec)
        rows.append(rw)
        stats[key] = st

    # 참고 기준: 떼어 둔 사건에서 전부 사실 전달로 답했을 때
    base_pairs = [(r["gold"]["silver"], "사실 전달") for r in held]
    base_acc = sum(a == b for a, b in base_pairs) / len(base_pairs)

    # 프레임별 재현율 (기사 하나 + 사건 비교, 정답 = silver)
    allp = [(r["gold"]["silver"], r["pred"]) for r in val + held] + [(l["gold"]["silver"], l.get("pred")) for l in labs]
    rec = {}
    for f in FRAMES:
        g = [(a, b) for a, b in allp if a == f]
        if len(g) >= 5:
            rec[f] = (sum(a == b for a, b in g) / len(g), len(g))
    pred_fact = sum(b == "사실 전달" for _, b in allp) / len(allp)
    gold_fact = sum(a == "사실 전달" for a, _ in allp) / len(allp)
    wrong = [(a, b) for a, b in allp if b is not None and a != b]
    fact_to_frame = sum(a == "사실 전달" and b != "사실 전달" for a, b in wrong)
    clu_fact = sum(l["gold"]["silver"] == "사실 전달" for l in labs) / len(labs)
    miss = sum(l.get("pred") is None for l in labs)
    salv = sum(any("깨져" in p for p in r.get("problems", [])) for r in cluster)
    warn = sum(bool(r.get("warnings")) for r in val + held)
    tok = statistics.median([r["usage"]["prompt_tokens"] for r in single if r.get("usage")])

    notes = [
        f"**틀린 방향은 한쪽이다:** 틀린 {len(wrong)}건 중 {fact_to_frame}건이 팀은 사실 전달, 확장은 평가 프레임으로 본 경우다. 확장이 사실 전달로 답한 비율은 {pred_fact*100:.0f}%로 팀 라벨({gold_fact*100:.0f}%)보다 낮다. 평가 프레임의 재현율은 높지만(갈등·대응·조치 100%) 정밀도가 낮다(사건 비교에서 갈등 45%, 대응·조치 35%).",
        "**원인:** 사건 당사자의 발언(법관대표회의 \"부당한 탄핵 반대\", 한동훈 \"조작 제명\")과 사건 자체의 결과(\"시험발사 성공\", 제목 절반 이상에 나오는 \"역대 최대\")를 기본 사실로 지우지 못했다(코드북 추가 규칙 7, 수치·기록 규칙). 같은 사건 제목을 모두 받는 사건 비교에서도 같은 오류가 나와, 참고 제목 수보다 기본 사실을 정하는 단계의 문제로 본다.",
        f"**참고 기준:** 팀 라벨의 대부분이 사실 전달이라, 전부 사실 전달로 답해도 떼어 둔 사건 제목에서 {base_acc*100:.0f}%, 사건 비교에서 {clu_fact*100:.0f}%가 맞는다(κ 0). 그래서 일치율보다 κ로 본다. 사람끼리는 검증 30건에서 50%(κ 0.27)였다.",
        f"**안정성:** 사건 비교 응답에서 빠진 제목 {miss}건/{len(labs)}건, JSON이 깨져 살려 읽은 호출 {salv}번, 근거가 제목에 없다는 ⚠ 경고 {warn}건. 기사 하나 분석 프롬프트는 약 {tok/1000:.1f}천 토큰.",
    ]
    bars = [
        {"label": "확장 vs 훈민 (검증 30)", "acc": stats["val_h"][1], "kappa": stats["val_h"][2], "ext": True},
        {"label": "확장 vs 재민 (검증 30)", "acc": stats["val_j"][1], "kappa": stats["val_j"][2], "ext": True},
        {"label": "확장 vs 팀 라벨 (떼어 둔 사건)", "acc": stats["held"][1], "kappa": stats["held"][2], "ext": True},
        {"label": "확장 사건 비교 vs 팀 라벨", "acc": stats["clu"][1], "kappa": stats["clu"][2], "ext": True},
        {"label": "참고: 훈민 vs Claude 라벨", "acc": 23 / 30, "kappa": 0.65},
        {"label": "참고: 재민 vs Claude 라벨", "acc": 17 / 30, "kappa": 0.37},
        {"label": "참고: 훈민 vs 재민", "acc": 15 / 30, "kappa": 0.27},
    ]
    out = {
        "rows": rows, "bars": bars, "notes": notes,
        "val_h": stats["val_h"], "val_j": stats["val_j"], "held": stats["held"], "clu": stats["clu"],
    }
    (RES / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for r in rows:
        print(" | ".join(r))
    for n in notes:
        print("-", n)


if __name__ == "__main__":
    main()
