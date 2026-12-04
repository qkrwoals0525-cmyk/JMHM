"""팀 언론사 분석(experiments/analysis/outlet_result.csv)을 크롬 확장(extension/prompt/outlets.json)으로 복사한다.

확장은 이 값을 **화면에 보여 주기만** 한다 (LLM에는 언론사 정보를 보내지 않음, 코드북 추가 규칙 4).
분석을 다시 돌린 뒤(outlet.py) 이 스크립트를 한 번 돌리면 확장이 따라간다 (D-003·D-013처럼 복사해서만 씀).

    python outputs/headline-framing/scripts/build_extension_outlets.py
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # outputs/headline-framing
SRC = ROOT / "experiments" / "analysis" / "outlet_result.csv"
RESULT = ROOT / "experiments" / "analysis" / "RESULT.md"
CODEBOOK = ROOT / "docs" / "codebook.md"
DST = ROOT / "extension" / "prompt" / "outlets.json"
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]


def main() -> int:
    rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig")))
    outlets = {}
    for r in rows:
        lo, hi = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", r["95% 구간"])[:2]]
        adj = float(r["사건 대비 평가(%p)"])
        outlets[r["outlet"]] = {
            "type": r["유형"],
            "n": int(r["n"]),
            "dist": {f: float(r[f]) for f in FRAMES},   # 메인 프레임 비율 (%)
            "adj": adj,                                 # 같은 사건 다른 언론사 평균 대비 평가(사실 전달 아님) 비율 차 (%p)
            "ci": [lo, hi],                             # 사건 단위 부트스트랩 95% 구간
            # 구간이 0을 넘지 않을 때만 "더/덜 붙이는 편"
            "tendency": "more" if lo > 0 else "less" if hi < 0 else "none",
        }

    result = RESULT.read_text(encoding="utf-8")
    m = re.search(r"12곳 × 메인 프레임: Cramér's V (\d+(?:\.\d+)?), 사건 안 순열 p (\d+(?:\.\d+)?)", result)
    head = re.search(r"데이터: Claude silver \*\*코드북 (v[\d.]+)\*\*, (\d+)주\(([^)]*)\) ([\d,]+)건, 사건 (\d+)개", result)
    cb = re.search(r"^#.*\((v\d+(?:\.\d+)?)\)", CODEBOOK.read_text(encoding="utf-8"), re.M)
    if not head:
        print("RESULT.md 첫 절에서 데이터 설명(코드북 버전·기간·건수)을 찾지 못했습니다:", RESULT)
        return 1
    meta = {
        "codebook": head.group(1),
        "weeks": int(head.group(2)),
        "period": head.group(3),
        "headlines": int(head.group(4).replace(",", "")),
        "events": int(head.group(5)),
        "cramerV": float(m.group(1)) if m else None,
        "permP": float(m.group(2)) if m else None,
        "source": "experiments/analysis/outlet_result.csv (훈민, outlet.py)",
    }
    if cb and cb.group(1) != meta["codebook"]:
        print(f"주의: 분석은 코드북 {meta['codebook']}, 지금 코드북은 {cb.group(1)} — 분석을 다시 돌려야 할 수 있습니다")

    DST.write_text(json.dumps({"meta": meta, "outlets": outlets}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"언론사 {len(outlets)}곳 ({meta['codebook']}, {meta['weeks']}주 {meta['headlines']:,}건) → {DST.relative_to(ROOT)}")
    for name, o in outlets.items():
        print(f"  {name:6} {o['adj']:+5.1f}%p [{o['ci'][0]:+.1f} ~ {o['ci'][1]:+.1f}] {o['tendency']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
