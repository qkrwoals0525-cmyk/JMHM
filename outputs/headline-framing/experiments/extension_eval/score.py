"""run_eval.cjs 결과 채점: 일치율, Cohen κ, 프레임별 정밀도·재현율, 혼동표, 속도·토큰.

실행: python experiments/extension_eval/score.py  (results/*.jsonl 전부)
"""
import collections
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]


def kappa(a, b):
    n = len(a)
    if not n:
        return float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def compare(pairs, title):
    pairs = [(g, p) for g, p in pairs if g and g != "모름"]
    g = [x for x, _ in pairs]
    p = [y or "분석 안 됨" for _, y in pairs]
    acc = sum(x == y for x, y in zip(g, p)) / len(g)
    fact_g = [x == "사실 전달" for x in g]
    fact_p = [y == "사실 전달" for y in p]
    lines = [f"**{title}** — {len(g)}건, 일치 {acc:.1%}, κ {kappa(g, p):.2f}, "
             f"사실 전달 vs 나머지 2분류 κ {kappa(fact_g, fact_p):.2f}"]
    return acc, kappa(g, p), lines


def per_frame(pairs):
    pairs = [(g, p or "분석 안 됨") for g, p in pairs if g and g != "모름"]
    rows = ["| 프레임 | 정답 수 | 확장 수 | 정밀도 | 재현율 |", "|---|---|---|---|---|"]
    for f in FRAMES:
        tp = sum(g == f and p == f for g, p in pairs)
        ng = sum(g == f for g, _ in pairs)
        np_ = sum(p == f for _, p in pairs)
        if not ng and not np_:
            continue
        rows.append(f"| {f} | {ng} | {np_} | {tp / np_:.0%} | {tp / ng:.0%} |" if np_ and ng else
                    f"| {f} | {ng} | {np_} | {'-' if not np_ else f'{tp / np_:.0%}'} | {'-' if not ng else f'{tp / ng:.0%}'} |")
    return rows


def confusion(pairs):
    pairs = [(g, p or "분석 안 됨") for g, p in pairs if g and g != "모름"]
    cols = [f for f in FRAMES + ["분석 안 됨"] if any(p == f for _, p in pairs)]
    rows_ = [f for f in FRAMES if any(g == f for g, _ in pairs)]
    c = collections.Counter(pairs)
    out = ["| 정답 \\ 확장 | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for r in rows_:
        out.append(f"| {r} | " + " | ".join(str(c[(r, k)] or "") for k in cols) + " |")
    return out


def speed(recs):
    ok = [r for r in recs if not r.get("error") and r.get("llmMs")]
    if not ok:
        return []
    ms = sorted(r["llmMs"] for r in ok)
    p90 = ms[int(0.9 * (len(ms) - 1))]
    pin = [r["usage"].get("prompt_tokens") for r in ok if r.get("usage")]
    pout = [r["usage"].get("completion_tokens") for r in ok if r.get("usage")]
    retries = sum(len(r.get("attempts") or []) > 1 for r in ok)
    errs = [r for r in recs if r.get("error")]
    lines = [f"- LLM 응답 시간: 중앙값 {statistics.median(ms) / 1000:.1f}초, 90% {p90 / 1000:.1f}초, 최대 {ms[-1] / 1000:.1f}초 ({len(ok)}번 호출)",
             f"- 프롬프트 길이: 중앙값 {statistics.median(r['promptChars'] for r in ok):,.0f}자"]
    if pin:
        lines.append(f"- 토큰: 입력 중앙값 {statistics.median(pin):,.0f}, 출력 중앙값 {statistics.median([x for x in pout if x is not None] or [0]):,.0f}")
    lines.append(f"- 다시 요청한 호출 {retries}번, 실패 {len(errs)}번" + (f" ({'; '.join(sorted({e['error'][:60] for e in errs}))})" if errs else ""))
    return lines


def main():
    out = []
    files = sorted(HERE.glob("results/*.jsonl"))
    files = [f for f in files if "mock" not in f.name]
    if not files:
        print("results/*.jsonl 이 없습니다")
        return
    for f in files:
        recs = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        # 같은 id가 여러 번 있으면(오류 뒤 재실행) 마지막 성공 결과
        last = {}
        for r in recs:
            if r["id"] not in last or not r.get("error"):
                last[r["id"]] = r
        recs = list(last.values())
        out += [f"## {f.stem}", ""]
        if f.name.startswith("single"):
            val = [r for r in recs if r.get("set") == "검증30" and not r.get("error")]
            sil = [r for r in recs if r.get("set") == "silver" and not r.get("error")]
            if val:
                for who in ["훈민", "재민", "silver"]:
                    out += compare([(r["gold"].get(who), r.get("pred")) for r in val], f"검증 30건 vs {who}" + (" (Claude v5.1)" if who == "silver" else ""))[2]
                    out.append("")
            if sil:
                pairs = [(r["gold"]["silver"], r.get("pred")) for r in sil]
                out += compare(pairs, "silver 100건 (떼어 둔 사건 10개)")[2] + [""] + per_frame(pairs) + [""]
            allp = [(r["gold"]["silver"], r.get("pred")) for r in val + sil]
            if allp:
                out += ["혼동표 (검증 30 + silver, 정답 = silver v5.1)", ""] + confusion(allp) + [""]
            warn = sum(bool(r.get("warnings")) for r in val + sil)
            out.append(f"- 근거가 제목에 글자 그대로 없다는 ⚠ 경고: {warn}건")
        else:
            labs = [l for r in recs if not r.get("error") for l in r["labels"]]
            if labs:
                pairs = [(l["gold"]["silver"], l.get("pred")) for l in labs]
                out += compare(pairs, f"사건 비교 {len([r for r in recs if not r.get('error')])}개 사건")[2] + [""] + per_frame(pairs) + [""]
                out += ["혼동표", ""] + confusion(pairs) + [""]
                miss = sum(l.get("pred") is None for l in labs)
                out.append(f"- 응답에서 빠진 제목(분석 안 됨): {miss}건 / {len(labs)}건")
                out.append(f"- 응답 형식이 깨져 살려 읽은 호출: {sum(any('깨져' in p for p in r.get('problems', [])) for r in recs if not r.get('error'))}번")
        out += speed(recs) + [""]
    text = "\n".join(out)
    (HERE / "score.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
