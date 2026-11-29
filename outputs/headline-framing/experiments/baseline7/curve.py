"""학습 데이터가 늘면 7분류 모델이 얼마나 좋아지나 (학습 곡선). 주 하나씩 빼고, 학습 3주에서 일부만 뽑아 학습."""
import warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score
src = open('experiments/baseline7/baseline.py', encoding='utf-8').read().split("MODELS = {")[0]
ns = {}; exec(src, ns); d, feats = ns['d'], ns['feats']
for frac in [0.25, 0.5, 0.75, 1.0]:
    ks = []
    for seed in range(3):
        P = np.empty(len(d), dtype=object)
        for w in ['W1', 'W2', 'W3', 'W4']:
            tr = d[d.week != w].sample(frac=frac, random_state=seed); te = d[d.week == w]
            Xa, Xb = feats(tr, te, True)
            P[te.index] = LogisticRegression(C=4, max_iter=3000, class_weight='balanced').fit(Xa, tr['메인 프레임']).predict(Xb)
        ks.append(cohen_kappa_score(d['메인 프레임'], P))
        if frac == 1.0: break
    print(f'학습 약 {int(2100 * frac)}건: κ {np.mean(ks):.3f}', flush=True)
