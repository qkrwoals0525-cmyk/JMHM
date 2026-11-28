"""3단계 실험: 팀 silver v4 라벨로 '제목 → 메인 프레임' 학습 모델을 만들고 정확도를 잰다.

- 데이터: silver_4w/labels_silver_4w.csv (코드북 v4). 검증 30건·애매 제목 제외 (확장 예시와 같은 기준)
- 특징: 글자 2~3개 묶음 TF-IDF (char_wb) → 로지스틱 회귀
  A) 제목 전체
  B) 남는 표현 근사: 같은 사건 제목 절반 이상에 나오는 낱말을 지운 나머지 (코드북의 "기본 사실 빼기")
     + 따옴표가 있는지 같은 간단한 표시
- 시험: 학습 때 못 본 **사건**으로만 잰다
  1) 사건 단위 5겹 교차검증 (GroupKFold)
  2) 주 바꾸기 (W1로 학습 → W4 시험, 반대도) — 훈민 규칙 라벨러(experiments/rule_labeler)와 같은 조건

    python outputs/headline-framing/experiments/frame_classifier/train_eval.py
"""
from pathlib import Path
import csv
import re
import sys
from collections import Counter

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score
from sklearn.model_selection import GroupKFold

HF = Path(__file__).resolve().parents[2]
REPO = HF.parents[1]
FRAMES = ["사실 전달", "갈등", "원인·책임", "부정 결과·우려", "긍정 성과", "대응·조치", "기타"]
QUOTE = re.compile(r"[\"'“”‘’「」『』]")


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load():
    vid = {r["id"] for r in read(REPO / "data/headline-framing/pilot/verify_ids.csv")}
    verify_titles = {r["제목"].strip() for r in read(HF / "labels/labels_claude_v3.csv") if r["id"] in vid}
    ambig = {r["hid"].strip() for r in read(HF / "silver_4w/ambiguous_4w.csv")}
    rows = [r for r in read(HF / "silver_4w/labels_silver_4w.csv")
            if r["headline"].strip() not in verify_titles and r["hid"].strip() not in ambig and r["메인 프레임"] in FRAMES]
    return rows


def words(t):
    return [w for w in re.split(r"[^\w%]+", re.sub(r"\[[^\]]*\]", " ", t)) if len(w) >= 2]


def leftover(rows):
    """사건마다 제목 절반 이상에 나오는 낱말(앞 2글자 기준, 조사 차이 무시)을 지운 나머지"""
    by_ev = {}
    for r in rows:
        by_ev.setdefault(r["event_id"], []).append(r)
    out = {}
    for ev, rs in by_ev.items():
        df = Counter()
        for r in rs:
            df.update({w[:2] for w in words(r["headline"])})
        common = {k for k, n in df.items() if n >= len(rs) / 2}
        for r in rs:
            kept = [w for w in words(r["headline"]) if w[:2] not in common]
            mark = " QQQ" if QUOTE.search(r["headline"]) else ""
            out[r["hid"]] = " ".join(kept) + mark
    return [out[r["hid"]] for r in rows]


def model():
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3), min_df=2, sublinear_tf=True)
    clf = LogisticRegression(max_iter=3000, C=4.0, class_weight="balanced")
    return vec, clf


def fit_predict(Xtr, ytr, Xte):
    vec, clf = model()
    clf.fit(vec.fit_transform(Xtr), ytr)
    P = clf.predict_proba(vec.transform(Xte))
    return clf.classes_[P.argmax(1)], P.max(1)


def report(name, y, pred, conf):
    acc = accuracy_score(y, pred)
    k = cohen_kappa_score(y, pred)
    f1 = f1_score(y, pred, average="macro", labels=FRAMES, zero_division=0)
    hi = conf >= 0.7
    rec = {f: (sum((y == f) & (pred == f)) / max(1, sum(y == f))) for f in FRAMES if sum(y == f)}
    print(f"\n### {name}  (n={len(y)})")
    print(f"일치율 {acc:.1%} · κ {k:.2f} · 프레임 평균 F1 {f1:.2f}")
    print(f"확신 0.7 이상만: {hi.mean():.0%} 처리, 일치율 {accuracy_score(y[hi], pred[hi]) if hi.any() else 0:.1%}")
    print("프레임별 재현율: " + ", ".join(f"{f} {v:.0%}({sum(y == f)})" for f, v in rec.items()))
    return acc, k, f1


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = load()
    y = np.array([r["메인 프레임"] for r in rows])
    groups = np.array([r["event_id"] for r in rows])
    weeks = np.array([r["week"] for r in rows])
    XA = np.array([r["headline"] for r in rows])
    XB = np.array(leftover(rows))
    print(f"데이터 {len(rows)}건, 사건 {len(set(groups))}개, 프레임 분포: " + ", ".join(f"{f} {n}" for f, n in Counter(y).most_common()))
    base = (y == "사실 전달").mean()
    print(f"기준선(전부 사실 전달): 일치율 {base:.1%}, κ 0.00")

    results = {}
    for name, X in [("A 제목 전체", XA), ("B 남는 표현", XB)]:
        pred = np.empty(len(y), dtype=object); conf = np.zeros(len(y))
        for tr, te in GroupKFold(n_splits=5).split(X, y, groups):
            pred[te], conf[te] = fit_predict(X[tr], y[tr], X[te])
        results[name] = report(f"{name} — 사건 단위 5겹", y, pred.astype(str), conf)
        for a, b in [("W1", "W4"), ("W4", "W1")]:
            tr, te = weeks == a, weeks == b
            p, c = fit_predict(X[tr], y[tr], X[te])
            report(f"{name} — {a}로 학습 → {b} 시험", y[te], p, c)


if __name__ == "__main__":
    main()
