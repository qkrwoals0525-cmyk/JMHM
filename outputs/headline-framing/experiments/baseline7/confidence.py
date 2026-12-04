"""7분류 모델이 확신하는 제목만 자동으로 라벨링하면 얼마나 맡길 수 있고 얼마나 틀리나 (주 하나씩 빼고).
시험 대상은 Claude가 직접 읽은 제목(걸러내기를 통과한 어려운 제목)이다."""
import sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
sys.path.insert(0, 'experiments/baseline7'); sys.path.insert(0, 'skills/headline-frame-labeling/scripts')
from prefilter import add_rest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score
import importlib.util
spec = importlib.util.spec_from_file_location('b', 'experiments/baseline7/baseline.py')
src = open('experiments/baseline7/baseline.py', encoding='utf-8').read().split("MODELS = {")[0]
ns = {}; exec(src, ns); d, feats, FR = ns['d'], ns['feats'], ns['FR']
y = d['메인 프레임'].values; P = np.empty(len(d), dtype=object); C = np.zeros(len(d))
for w in ['W1', 'W2', 'W3', 'W4']:
    tr, te = d[d.week != w], d[d.week == w]
    Xa, Xb = feats(tr, te, True)
    m = LogisticRegression(C=4, max_iter=3000).fit(Xa, tr['메인 프레임'])  # 확률을 쓰려고 균형 가중 없이
    pr = m.predict_proba(Xb); P[te.index] = m.classes_[pr.argmax(1)]; C[te.index] = pr.max(1)
rows = []
for th in [0.5, 0.7, 0.8, 0.9, 0.95]:
    a = C >= th; nf = a & (P != '사실 전달')
    rows.append(dict(기준=th, 맡긴비율=f'{a.mean():.0%}', 맡긴것정확도=f'{(P[a] == y[a]).mean():.1%}',
                     사실전달아닌것맡긴수=int(nf.sum()), 그중정확도=f'{(P[nf] == y[nf]).mean():.0%}' if nf.sum() else '-'))
print(pd.DataFrame(rows).to_string(index=False))
for f in FR[1:]:
    s = (P == f) & (C >= 0.8)
    print(f, '확률 0.8 이상으로 예측', int(s.sum()), '맞음', int((y[s] == f).sum()))
