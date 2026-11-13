"""라벨러별 프레임 라벨을 한 표로 모아 비교한다.

모으는 라벨 (있는 것만):
  - v1 (Claude, 훈민)  : data/headline-framing/pilot/headlines_week_v1.csv 의 frame 열 (메인만)
  - labels/labels_*.csv : 열 id, 메인 프레임, 서브 프레임 (예: labels_claude_v3.csv, labels_훈민.csv)
  - labeling/검증_*.xlsx: 팀원이 채운 검증용 엑셀 (메인 프레임이 하나라도 채워진 파일만)

출력:
  - outputs/headline-framing/labels/compare.csv       제목별로 라벨러 답을 나란히 + 일치 여부
  - outputs/headline-framing/labels/compare_summary.md 라벨러 쌍별 메인 일치율, Cohen's κ, 사건별 차이

실행 (저장소 루트에서): python outputs/headline-framing/scripts/compare_labels.py
"""
import csv
import itertools
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HL = ROOT / "data/headline-framing/pilot/headlines.csv"
V1 = ROOT / "data/headline-framing/pilot/headlines_week_v1.csv"
LABELS = ROOT / "outputs/headline-framing/labels"
SHEETS = ROOT / "outputs/headline-framing/labeling"


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_sources():
    src = OrderedDict()  # 이름 -> {id: (메인, 서브)}
    if V1.exists():
        src["v1"] = {r["id"]: (r["frame"], "") for r in read_csv(V1)}
    for p in sorted(LABELS.glob("labels_*.csv")):
        name = p.stem[len("labels_"):]
        src[name] = {r["id"]: (r["메인 프레임"].strip(), r.get("서브 프레임", "").strip())
                     for r in read_csv(p) if r.get("메인 프레임", "").strip()}
    try:
        from openpyxl import load_workbook
    except ImportError:
        load_workbook = None
    for p in sorted(SHEETS.glob("검증_*.xlsx")) if load_workbook else []:
        ws = load_workbook(p, read_only=True)["라벨링"]
        got = {}
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[1] is None or not row[5]:
                continue
            got[str(row[1])] = (str(row[5]).strip(), str(row[7] or "").strip())
        if got:
            src["사람_" + p.stem[len("검증_"):]] = got
    return src


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


TRIAGE = ["규칙 보완", "예시 추가", "오류", "보류"]


def write_disagreements(hl, src, names):
    """메인이 갈린 제목만 뽑아 disagreements.csv로. 사람이 채운 처리·제안·메모 열은 다시 돌려도 유지한다."""
    path = LABELS / "disagreements.csv"
    kept = {}
    if path.exists():
        for r in read_csv(path):
            kept[r["id"]] = (r.get("처리", ""), r.get("제안", ""), r.get("메모", ""))
    head = ["id", "사건", "제목"] + [f"{n} 메인" for n in names] + ["처리", "제안", "메모"]
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for r in hl:
            mains = [src[n].get(r["id"], ("", ""))[0] for n in names]
            got = [m for m in mains if m]
            if len(got) < 2 or len(set(got)) == 1:
                continue
            w.writerow([r["id"], r["사건"], r["제목"]] + mains + list(kept.get(r["id"], ("", "", ""))))
    bad = [(i, t[0]) for i, t in kept.items() if t[0] and t[0] not in TRIAGE]
    if bad:
        print("처리 열 값이 정해진 4개(" + ", ".join(TRIAGE) + ")가 아닌 행:", bad)


def main():
    hl = read_csv(HL)
    src = load_sources()
    names = list(src)

    with open(LABELS / "compare.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        head = ["id", "사건", "제목"]
        for n in names:
            head += [f"{n} 메인", f"{n} 서브"]
        head += ["라벨 수", "메인 모두 일치"]
        w.writerow(head)
        for r in hl:
            row = [r["id"], r["사건"], r["제목"]]
            mains = []
            for n in names:
                m, s = src[n].get(r["id"], ("", ""))
                row += [m, s]
                if m:
                    mains.append(m)
            row += [len(mains), ("O" if len(set(mains)) == 1 else "X") if len(mains) >= 2 else ""]
            w.writerow(row)

    write_disagreements(hl, src, names)

    lines = ["# 라벨 비교 요약", "",
             "`python outputs/headline-framing/scripts/compare_labels.py`로 다시 만듭니다. 메인 프레임 기준입니다.", "",
             "## 라벨러", "", "| 라벨러 | 제목 수 | 출처 |", "| --- | --- | --- |"]
    origin = {"v1": "Claude v1 (훈민, headlines_week_v1.csv)"}
    for n in names:
        o = origin.get(n) or (f"검증 엑셀 검증_{n[3:]}.xlsx" if n.startswith("사람_") else f"labels/labels_{n}.csv")
        lines.append(f"| {n} | {len(src[n])} | {o} |")
    lines += ["", "## 라벨러 쌍별 일치", "", "| 비교 | 겹치는 제목 | 메인 일치 | 일치율 | Cohen's κ |", "| --- | --- | --- | --- | --- |"]
    ev_of = {r["id"]: r["사건"] for r in hl}
    per_event = {}
    for a, b in itertools.combinations(names, 2):
        ids = [i for i in (r["id"] for r in hl) if i in src[a] and i in src[b]]
        if not ids:
            continue
        xa = [src[a][i][0] for i in ids]
        xb = [src[b][i][0] for i in ids]
        same = sum(x == y for x, y in zip(xa, xb))
        k = kappa(xa, xb)
        lines.append(f"| {a} vs {b} | {len(ids)} | {same} | {same / len(ids):.0%} | {'' if k is None else f'{k:.2f}'} |")
        diff = Counter(ev_of[i] for i, x, y in zip(ids, xa, xb) if x != y)
        tot = Counter(ev_of[i] for i in ids)
        per_event[(a, b)] = (diff, tot)
    for (a, b), (diff, tot) in per_event.items():
        lines += ["", f"## 사건별 차이: {a} vs {b}", "", "| 사건 | 다름 / 전체 |", "| --- | --- |"]
        for ev in tot:
            lines.append(f"| {ev} | {diff[ev]} / {tot[ev]} |")
    lines += ["", "κ는 우연히 맞을 확률을 뺀 일치도입니다 (0.6 이상이면 보통 '상당한 일치'로 봅니다). 겹치는 제목이 30건처럼 적으면 값이 크게 흔들릴 수 있습니다."]
    (LABELS / "compare_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
