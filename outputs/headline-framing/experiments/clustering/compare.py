"""사건 묶기 방식 비교. 정답 = 4주 최종 사건(손으로 고친 것)."""
import pickle, sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
sys.path.insert(0, 'scripts')
from cluster import clean
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import pdist

def feats(df):
    t = df['제목'].map(clean); kw = df['키워드'].fillna('').map(lambda s: ' '.join(s.split(',')[:25]))
    x1 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3), min_df=2, sublinear_tf=True).fit_transform(t)
    x2 = TfidfVectorizer(token_pattern=r'[^ ]{2,}', min_df=2, max_df=0.05, sublinear_tf=True).fit_transform(kw)
    return normalize(hstack([x1 * 0.5, x2 * 0.5]).tocsr())

def uf_link(n, pairs):
    par = list(range(n))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i, j in pairs: par[f(i)] = f(j)
    return np.array([f(i) for i in range(n)])

def run(df, x, th=0.5, win=None, mutual=False, split=None, k=15):
    d, idx = NearestNeighbors(n_neighbors=k, metric='cosine').fit(x).kneighbors(x)
    day = pd.to_datetime(df['일자'].astype(str)).values.astype('datetime64[D]').astype(int)
    nb = [set(r) for r in idx]
    pairs = []
    for i in range(len(df)):
        for dist, j in zip(d[i], idx[i]):
            if j == i or 1 - dist < th: continue
            if win is not None and abs(day[i] - day[j]) > win: continue
            if mutual and i not in nb[j]: continue
            pairs.append((i, j))
    c = uf_link(len(df), pairs)
    if split:  # 큰 묶음을 평균 연결로 다시 나눔 (사슬처럼 이어진 것 끊기)
        c = c.astype(object)
        for cid, grp in pd.Series(range(len(df))).groupby(c):
            ii = grp.values
            if len(ii) < 20: continue
            Z = linkage(x[ii].toarray(), method='average', metric='cosine')
            lab = fcluster(Z, t=split, criterion='distance')
            for a, l in zip(ii, lab): c[a] = f'{cid}_{l}'
    return c

def score(df, c):
    df = df.assign(c=c); rows = []
    for e, g in df[df.gold.notna()].groupby('gold'):
        mc = g.c.value_counts().index[0]; cl = df[df.c == mc]
        rows.append(dict(e=e, n=len(g), rec=(g.c == mc).mean(), other_gold=(cl.gold.notna() & (cl.gold != e)).sum(), non_gold=cl.gold.isna().sum(), mc=mc, size=len(cl)))
    r = pd.DataFrame(rows)
    merged = r.mc.duplicated(keep=False).sum()
    clean_ = ((r.rec >= 0.8) & ((r.other_gold + r.non_gold) <= 0.15 * r.n)).mean()
    return dict(재현=round(r.rec.mean(), 3), 다른사건섞임=int(r.drop_duplicates('mc').other_gold.sum()), 정답밖섞임=int(r.drop_duplicates('mc').non_gold.sum()),
                합쳐진사건=int(merged), 바로쓸수있는사건=f'{clean_:.0%}'), r

if __name__ == '__main__':
    data = pickle.load(open('/tmp/weeks.pkl', 'rb'))
    X = {w: feats(df) for w, df in data.items()}
    pickle.dump(X, open('/tmp/X.pkl', 'wb'))
    cfgs = {'지금(0.5)': {}, '날짜창2일': dict(win=2), '날짜창1일': dict(win=1), '상호이웃': dict(mutual=True),
            '평균연결재분할0.7': dict(split=0.7), '평균연결재분할0.8': dict(split=0.8), '날짜창2일+재분할0.8': dict(win=2, split=0.8)}
    out = []
    for name, kw in cfgs.items():
        tot = {}
        for w, df in data.items():
            s, _ = score(df, run(df, X[w], **kw))
            for k_, v in s.items(): tot.setdefault(k_, []).append(v)
        out.append(dict(방식=name, 재현=np.mean(tot['재현']).round(3), 다른사건섞임=sum(tot['다른사건섞임']), 정답밖섞임=sum(tot['정답밖섞임']),
                        합쳐진사건=sum(tot['합쳐진사건']), 바로쓸수있는사건=' / '.join(tot['바로쓸수있는사건'])))
        print(out[-1], flush=True)
    pd.DataFrame(out).to_csv('experiments/clustering/compare_result.csv', index=False, encoding='utf-8-sig')
