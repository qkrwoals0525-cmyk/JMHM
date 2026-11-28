"""팀 라벨을 크롬 확장의 판단 예시(extension/prompt/examples.json)로 만든다.

확장은 분석할 제목과 글자가 비슷한 예시를 골라 프롬프트에 넣는다 (few-shot).
규칙은 여전히 docs/codebook.md 하나뿐이고(D-003), 예시는 그 규칙을 팀이 어떻게 적용했는지 보여 주는 참고 자료다.

예시로 쓰는 제목
- labels_claude_v3.csv 중 v1 라벨과 메인 프레임이 같은 제목 (compare.csv `메인 모두 일치` = O) — 판단이 갈리지 않은 것만
- 팀원에게 확인 질문(Q1~Q8)을 남긴 제목은 뺀다
- 검증용 30건(verify_ids.csv)은 뺀다 — 나중에 확장 정확도를 잴 때 쓰도록
- 기본 사실은 basefacts.csv (D-002)

훈민 4주치 silver 라벨(silver_4w/)도 기본으로 넣는다 (--no-silver 로 끔)
- `라벨 출처` = `이번 silver` 만 쓴다. `팀 v3`는 위 파일럿 라벨과 같은 제목이고, `검증 중`은 검증 30건이라 뺀다
- ambiguous_4w.csv 에 오른 애매한 제목은 뺀다
- 기본 사실은 events_4w.csv (event_id 기준)

라벨 파일이 더 생기면 --labels 로 추가한다. 추가 파일은 compare.csv 일치 필터 없이 그대로 쓴다.

    python outputs/headline-framing/scripts/build_extension_examples.py
    python outputs/headline-framing/scripts/build_extension_examples.py --labels outputs/headline-framing/labels/labels_4weeks_v3.csv
"""
from pathlib import Path
import argparse
import csv
import json
import re
import sys

HF = Path(__file__).resolve().parents[1]                  # outputs/headline-framing
REPO = HF.parents[1]
LABELS = HF / "labels" / "labels_claude_v3.csv"
COMPARE = HF / "labels" / "compare.csv"
BASEFACTS = REPO / "data" / "headline-framing" / "pilot" / "basefacts.csv"
VERIFY = REPO / "data" / "headline-framing" / "pilot" / "verify_ids.csv"
CODEBOOK = HF / "docs" / "codebook.md"
OUT = HF / "extension" / "prompt" / "examples.json"
SILVER = HF / "silver_4w" / "labels_silver_4w.csv"
SILVER_EVENTS = HF / "silver_4w" / "events_4w.csv"
SILVER_AMBIG = HF / "silver_4w" / "ambiguous_4w.csv"
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def to_example(row, facts):
    main = row["메인 프레임"].strip()
    sub = (row.get("서브 프레임") or "").strip()
    if main not in FRAMES or (sub and sub not in FRAMES):
        return None
    return {
        "t": row["제목"].strip(),
        "b": facts.get(row["사건"].strip(), ""),
        "m": main,
        "me": (row.get("메인 근거") or "").strip(),
        "s": sub,
        "se": (row.get("서브 근거") or "").strip(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-silver", action="store_true", help="4주치 silver 라벨을 넣지 않음")
    ap.add_argument("--labels", nargs="*", default=[], help="추가 라벨 CSV (열: 제목, 사건, 메인 프레임, 메인 근거, 서브 프레임, 서브 근거)")
    args = ap.parse_args()

    facts = {r["사건"].strip(): r["기본 사실"].strip() for r in read(BASEFACTS)}
    agree = {r["id"] for r in read(COMPARE) if r.get("메인 모두 일치") == "O"}
    verify = {r["id"] for r in read(VERIFY)}

    examples, skipped = [], {"불일치": 0, "확인 질문": 0, "검증 30건": 0, "형식": 0}
    for r in read(LABELS):
        if r["id"] in verify:
            skipped["검증 30건"] += 1; continue
        if r["id"] not in agree:
            skipped["불일치"] += 1; continue
        if (r.get("확인 질문") or "").strip():
            skipped["확인 질문"] += 1; continue
        ex = to_example(r, facts)
        if ex: examples.append(ex)
        else: skipped["형식"] += 1

    silver_n = 0
    if not args.no_silver and SILVER.exists():
        ev_facts = {r["event_id"].strip(): r["기본 사실"].strip() for r in read(SILVER_EVENTS)}
        ambig = {r["hid"].strip() for r in read(SILVER_AMBIG)} if SILVER_AMBIG.exists() else set()
        for r in read(SILVER):
            if r["라벨 출처"].strip() != "이번 silver":
                skipped["silver 팀 v3·검증 중"] = skipped.get("silver 팀 v3·검증 중", 0) + 1; continue
            if r["hid"].strip() in ambig:
                skipped["silver 애매"] = skipped.get("silver 애매", 0) + 1; continue
            row = {"제목": r["headline"], "사건": r["event_id"], "메인 프레임": r["메인 프레임"], "메인 근거": r["메인 근거"],
                   "서브 프레임": r["서브 프레임"], "서브 근거": r["서브 근거"]}
            ex = to_example(row, ev_facts)
            if ex and ex["b"]:
                examples.append(ex); silver_n += 1
            else:
                skipped["형식"] += 1
        print(f"4주치 silver: {silver_n}건")

    for extra in args.labels:
        n = 0
        for r in read(extra):
            ex = to_example(r, facts)
            if ex and ex["b"]:
                examples.append(ex); n += 1
        print(f"추가 라벨 {extra}: {n}건")

    seen, uniq = set(), []
    for ex in examples:
        if ex["t"] in seen: continue
        seen.add(ex["t"]); uniq.append(ex)

    m = re.search(r"^#.*\((v\d+)\)", CODEBOOK.read_text(encoding="utf-8"), re.M)
    out = {
        "codebook": m.group(1) if m else "v?",
        "source": "labels_claude_v3.csv (v1과 메인 일치, 확인 질문·검증 30건 제외)"
                  + (f" + silver_4w {silver_n}건 (이번 silver, 애매 제외)" if silver_n else "") + (" + " + ", ".join(Path(x).name for x in args.labels) if args.labels else ""),
        "count": len(uniq),
        "examples": uniq,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    by = {f: sum(1 for e in uniq if e["m"] == f) for f in FRAMES}
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"예시 {len(uniq)}건 → {OUT.relative_to(HF)} (뺀 것: {skipped})")
    print("프레임별:", ", ".join(f"{k} {v}" for k, v in by.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
