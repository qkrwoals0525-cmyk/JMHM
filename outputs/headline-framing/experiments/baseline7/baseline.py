"""7분류 기준 모델 (2026-11-29). 제목 → 메인 프레임. 정답 = Claude silver v4 라벨 중 Claude가 직접 읽은 것.
주 하나씩 빼고 시험한다 (학습 3주, 시험 1주)."""
import sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
sys.path.insert(0, 'skills/headline-frame-labeling/scripts')
from prefilter import add_rest
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import accuracy_score, f1_score, cohen_kappa_score, classification_report, confusion_matrix
FR = ['사실 전달', '갈등', '원인·책임', '부정 결과·우려', '긍정 성과', '대응·조치', '기타']
d = pd.read_csv('silver_4w/labels_silver_4w.csv', encoding='utf-8-sig')
ev = pd.read_csv('silver_4w/events_4w.csv', encoding='utf-8-sig'); bf = dict(zip(ev.event, ev['기본 사실']))
d = d.rename(columns={'event': '사건', 'headline': '제목'})
d = add_rest(d, '사건', '제목', bf)          # 사건 공통 낱말·기본 사실을 지우고 남는 말
d = d[d['라벨 방식'] == 'Claude'].reset_index(drop=True)
y = d['메인 프레임'].values

def feats(tr, te, use_rest):
    v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2, sublinear_tf=True).fit(tr['제목'])
    A, B = [v.transform(tr['제목'])], [v.transform(te['제목'])]
    if use_rest:
        r = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2, sublinear_tf=True).fit(tr.rest)
        A.append(r.transform(tr.rest)); B.append(r.transform(te.rest))
        num = lambda z: csr_matrix(np.c_[z.nrest.clip(0, 10) / 10, z.quote, z.q, z.cue])
        A.append(num(tr)); B.append(num(te))
    return hstack(A).tocsr(), hstack(B).tocsr()

MODELS = {
    '① 다 사실 전달로': None,
    '② 제목만 + 로지스틱': (False, lambda: LogisticRegression(C=4, max_iter=3000, class_weight='balanced')),
    '③ 제목+남는 말 + 로지스틱': (True, lambda: LogisticRegression(C=4, max_iter=3000, class_weight='balanced')),
    '④ 제목+남는 말 + SVM': (True, lambda: LinearSVC(C=0.5, class_weight='balanced')),
}
res, preds = [], {}
for name, spec in MODELS.items():
    P = np.empty(len(d), dtype=object)
    for w in ['W1', 'W2', 'W3', 'W4']:
        tr, te = d[d.week != w], d[d.week == w]
        if spec is None: P[te.index] = '사실 전달'; continue
        Xa, Xb = feats(tr, te, spec[0]); m = spec[1]().fit(Xa, tr['메인 프레임']); P[te.index] = m.predict(Xb)
    preds[name] = P
    res.append(dict(모델=name, 정확도=f'{accuracy_score(y, P):.1%}', 매크로F1=round(f1_score(y, P, labels=FR, average='macro'), 3), 카파=round(cohen_kappa_score(y, P), 3),
                    **{f'κ_{w}': round(cohen_kappa_score(y[d.week == w], P[d.week == w]), 2) for w in ['W1', 'W2', 'W3', 'W4']}))
out = pd.DataFrame(res); print(out.to_string(index=False))
out.to_csv('experiments/baseline7/result.csv', index=False, encoding='utf-8-sig')
best = out.iloc[out['카파'].astype(float).values.argmax()]['모델']; P = preds[best]
print('\n가장 좋은 모델:', best); print(classification_report(y, P, labels=FR, digits=2, zero_division=0))
cm = pd.DataFrame(confusion_matrix(y, P, labels=FR), index=[f'정답 {f}' for f in FR], columns=FR); print(cm.to_string())
cm.to_csv('experiments/baseline7/confusion.csv', encoding='utf-8-sig')
d.assign(예측=P)[['hid', 'week', '사건', '제목', '메인 프레임', '예측']].to_csv('experiments/baseline7/predictions.csv', index=False, encoding='utf-8-sig')
print('클래스 분포', pd.Series(y).value_counts().to_dict())
