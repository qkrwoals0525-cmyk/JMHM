"""팀 라벨을 크롬 확장의 판단 예시(extension/prompt/examples.json)로 만든다.

확장은 분석할 제목과 글자가 비슷한 예시를 골라 프롬프트에 넣는다 (few-shot).
규칙은 여전히 docs/codebook.md 하나뿐이고(D-003), 예시는 그 규칙을 팀이 어떻게 적용했는지 보여 주는 참고 자료다.
그래서 예시는 확장이 쓰는 코드북과 **같은 버전**으로 붙인 라벨이어야 한다.

예시로 쓰는 제목 (코드북 v5.1, D-012)
- 훈민 8주치 silver 라벨 (silver_4w/labels_silver_4w.csv, W1~W8 6,549건, 코드북 v5.1)
- 검증용 30건(verify_ids.csv)은 뺀다 — 나중에 확장 정확도를 잴 때 쓰도록 (제목으로 맞춘다)
- ambiguous_4w.csv 에 오른 애매한 제목은 뺀다
- 기본 사실은 events_4w.csv (event_id 기준)

옛 v3 파일럿 라벨(labels_claude_v3.csv)은 지금 규칙과 다를 수 있어 기본으로 넣지 않는다.
라벨 파일이 더 생기면 --labels 로 추가한다 (열: 제목, 사건, 메인 프레임, 메인 근거, 서브 프레임, 서브 근거 — 기본 사실은 basefacts.csv).

    python outputs/headline-framing/scripts/build_extension_examples.py
"""
from pathlib import Path
import argparse
import csv
import json
import re
import sys

HF = Path(__file__).resolve().parents[1]                  # outputs/headline-framing
REPO = HF.parents[1]
PILOT_LABELS = HF / "labels" / "labels_claude_v3.csv"
BASEFACTS = REPO / "data" / "headline-framing" / "pilot" / "basefacts.csv"
VERIFY = REPO / "data" / "headline-framing" / "pilot" / "verify_ids.csv"
SILVER = HF / "silver_4w" / "labels_silver_4w.csv"
SILVER_EVENTS = HF / "silver_4w" / "events_4w.csv"
SILVER_AMBIG = HF / "silver_4w" / "ambiguous_4w.csv"
CODEBOOK = HF / "docs" / "codebook.md"
OUT = HF / "extension" / "prompt" / "examples.json"
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_example(title, fact, main, me, sub, se):
    main, sub = main.strip(), (sub or "").strip()
    if main not in FRAMES or (sub and sub not in FRAMES) or not fact:
        return None
    return {"t": title.strip(), "b": fact, "m": main, "me": (me or "").strip(), "s": sub, "se": (se or "").strip()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", nargs="*", default=[], help="추가 라벨 CSV")
    args = ap.parse_args()

    # 검증 30건 제목 (silver에도 라벨이 있어서 제목으로 뺀다)
    vid = {r["id"] for r in read(VERIFY)}
    verify_titles = {r["제목"].strip() for r in read(PILOT_LABELS) if r["id"] in vid}

    ev_facts = {r["event_id"].strip(): r["기본 사실"].strip() for r in read(SILVER_EVENTS)}
    ambig = {r["hid"].strip() for r in read(SILVER_AMBIG)}
    examples, skipped = [], {"검증 30건": 0, "애매": 0, "형식": 0}
    for r in read(SILVER):
        if r["headline"].strip() in verify_titles:
            skipped["검증 30건"] += 1; continue
        if r["hid"].strip() in ambig:
            skipped["애매"] += 1; continue
        ex = to_example(r["headline"], ev_facts.get(r["event_id"].strip(), ""), r["메인 프레임"], r["메인 근거"], r["서브 프레임"], r["서브 근거"])
        if ex: examples.append(ex)
        else: skipped["형식"] += 1

    if args.labels:
        facts = {r["사건"].strip(): r["기본 사실"].strip() for r in read(BASEFACTS)}
        for extra in args.labels:
            n = 0
            for r in read(extra):
                if r["제목"].strip() in verify_titles: continue
                ex = to_example(r["제목"], facts.get(r["사건"].strip(), ""), r["메인 프레임"], r.get("메인 근거"), r.get("서브 프레임"), r.get("서브 근거"))
                if ex: examples.append(ex); n += 1
            print(f"추가 라벨 {extra}: {n}건")

    seen, uniq = set(), []
    for ex in examples:
        if ex["t"] in seen: continue
        seen.add(ex["t"]); uniq.append(ex)

    m = re.search(r"^#.*\((v\d+(?:\.\d+)?)\)", CODEBOOK.read_text(encoding="utf-8"), re.M)
    out = {
        "codebook": m.group(1) if m else "v?",
        "source": "silver_4w/labels_silver_4w.csv (코드북 " + (m.group(1) if m else "v?") + ", 8주 W1~W8, 검증 30건·애매 제외)" + (" + " + ", ".join(Path(x).name for x in args.labels) if args.labels else ""),
        "count": len(uniq),
        "examples": uniq,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    by = {f: sum(1 for e in uniq if e["m"] == f) for f in FRAMES}
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"예시 {len(uniq)}건 (코드북 {out['codebook']}) → {OUT.relative_to(HF)} (뺀 것: {skipped})")
    print("프레임별:", ", ".join(f"{k} {v}" for k, v in by.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
