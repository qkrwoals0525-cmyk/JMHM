import sys, re, collections, numpy as np, pandas as pd
sys.path.insert(0, '.')
from rule_labeler import PREFIX, TOK, JOSA, QUOTE, toks, find_cues
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from scipy.sparse import hstack, csr_matrix
from sklearn.metrics.pairwise import cosine_similarity
d = pd.read_pickle('../headlines_all.pkl'); L = pd.read_pickle('../labeled.pkl')
x = d[d.hid.isin(L.hid)].merge(L[['hid', 'main']], on='hid')
x['F'] = (x.main == '사실 전달').astype(int)
# 남는 말 (사건별 절반 이상 낱말 + 기본 사실 낱말 제거)
rest, nrest = [], []
for ev, g in x.groupby('event', sort=False):
    heads = [PREFIX.sub('', t) for t in g.headline]
    cnt = collections.Counter(w for t in heads for w in set(toks(t)))
    common = {w for w, c in cnt.items() if c >= len(g) / 2 and len(w) >= 2} | set(toks(g.basefact.iloc[0]))
    for i, t in zip(g.index, heads):
        rw = [w for w in TOK.findall(t) if JOSA.sub('', w) not in common]
        rest.append((i, ' '.join(rw))); nrest.append((i, len(rw)))
x['rest'] = pd.Series(dict(rest)); x['nrest'] = pd.Series(dict(nrest))
x['quote'] = x.headline.str.contains(QUOTE.pattern).astype(int)
x['q'] = x.headline.str.contains(r'\?').astype(int)
x['cue'] = x.rest.map(lambda s: int(bool(find_cues(' ' + s + ' '))))

def feats(tr, te):
    v1 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2, sublinear_tf=True).fit(tr.rest)
    v2 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3), min_df=2, sublinear_tf=True).fit(tr.headline)
    num = lambda z: csr_matrix(np.c_[z.nrest.clip(0, 10) / 10, z.quote, z.q, z.cue])
    return (hstack([v1.transform(tr.rest), v2.transform(tr.headline), num(tr)]).tocsr(),
            hstack([v1.transform(te.rest), v2.transform(te.headline), num(te)]).tocsr())

rows = []
for tr_w, te_w in [('W1', 'W4'), ('W4', 'W1')]:
    tr, te = x[x.week == tr_w], x[x.week == te_w].copy()
    Xtr, Xte = feats(tr, te)
    m = LogisticRegression(C=4, max_iter=2000, class_weight='balanced').fit(Xtr, tr.F)
    te['p'] = m.predict_proba(Xte)[:, 1]
    # 방법 1: 남는 낱말 수
    for k in [0, 1, 2]:
        s = te[(te.nrest <= k) & (te.cue == 0) & (te.q == 0)]
        rows.append(dict(테스트=te_w, 방법=f'남는 낱말 {k}개 이하', 자동=f'{len(s)/len(te):.0%}', 새는비율=f'{(s.F==0).mean():.1%}'))
    # 방법 3: 모델 확률 기준
    for th in [0.9, 0.95, 0.97]:
        s = te[te.p >= th]
        rows.append(dict(테스트=te_w, 방법=f'모델 확률 ≥ {th}', 자동=f'{len(s)/len(te):.0%}', 새는비율=f'{(s.F==0).mean():.1%}'))
    # 모델 + 남는 말 조합
    s = te[(te.p >= 0.9) & (te.cue == 0)]
    rows.append(dict(테스트=te_w, 방법='모델 ≥0.9 + 단서 없음', 자동=f'{len(s)/len(te):.0%}', 새는비율=f'{(s.F==0).mean():.1%}'))
    # 방법 2: 같은 사건 안 거의 같은 제목 (먼저 나온 제목 라벨을 따라감)
    v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3)).fit(te.headline.map(lambda t: PREFIX.sub('', t)))
    hit = ok = 0
    for ev, g in te.groupby('event'):
        X = v.transform(g.headline.map(lambda t: PREFIX.sub('', t))); S = cosine_similarity(X); lab = g.main.values
        for i in range(1, len(g)):
            j = S[i, :i].argmax()
            if S[i, j] >= 0.85: hit += 1; ok += lab[i] == lab[j]
    rows.append(dict(테스트=te_w, 방법='거의 같은 제목(유사도≥0.85) 라벨 복사', 자동=f'{hit/len(te):.0%}', 새는비율=f'{1-ok/max(hit,1):.1%} (틀림)'))
print(pd.DataFrame(rows).to_string(index=False))

print('\n## 조합 (남는 낱말 ≤2·단서 없음·물음표 없음) 또는 (모델 ≥0.95) 또는 (거의 같은 제목)')
for tr_w, te_w in [('W1', 'W4'), ('W4', 'W1')]:
    tr, te = x[x.week == tr_w], x[x.week == te_w].copy()
    Xtr, Xte = feats(tr, te)
    m = LogisticRegression(C=4, max_iter=2000, class_weight='balanced').fit(Xtr, tr.F)
    te['p'] = m.predict_proba(Xte)[:, 1]
    te['auto'] = ((te.nrest <= 2) & (te.cue == 0) & (te.q == 0)) | (te.p >= 0.95)
    te['pred'] = np.where(te.auto, '사실 전달', '')
    v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3)).fit(te.headline.map(lambda t: PREFIX.sub('', t)))
    dup = 0; wrong = 0
    for ev, g in te.groupby('event'):
        X = v.transform(g.headline.map(lambda t: PREFIX.sub('', t))); S = cosine_similarity(X); idx = g.index.values
        for i in range(1, len(g)):
            j = S[i, :i].argmax()
            if S[i, j] >= 0.85 and not te.at[idx[i], 'auto']:
                dup += 1; wrong += te.at[idx[i], 'main'] != te.at[idx[j], 'main']
    s = te[te.auto]
    tot = len(s) + dup; err = (s.F == 0).sum() + wrong
    print(f"{te_w}: Claude가 안 읽어도 되는 제목 {tot/len(te):.0%} ({tot}/{len(te)}) | 그중 틀리는 것 {err}건 ({err/max(tot,1):.1%}) | 전체 대비 {err/len(te):.1%}")
