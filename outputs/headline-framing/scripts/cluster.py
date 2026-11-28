"""빅카인즈 엑셀 한 주치를 사건 단위로 묶는다.

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/cluster.py <엑셀> <출력.pkl> [임계값=0.5] [최소 언론사=10]

방법: 제목 char 2~3gram TF-IDF + 빅카인즈 키워드 TF-IDF를 반반 섞고,
가까운 이웃 15개 중 코사인 유사도가 임계값 이상이면 같은 사건으로 잇는다 (union-find).
출력 pkl에는 기사마다 묶음 번호 `c`가 붙고, 화면에는 최소 언론사 수 이상인 묶음만 보여준다.
"""
import re
import sys

import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize

PHOTO = r'^\s*[\[【(]?\s*(포토|사진|인사|부고|게시판|오늘의 운세|운세|날씨|화보|그래픽|카드뉴스)'


def load(path):
    df = pd.read_excel(path, dtype={'뉴스 식별자': str})
    df = df[df['분석제외 여부'].isna()].copy()
    df = df[~df['제목'].fillna('').str.contains(PHOTO)]
    return df.reset_index(drop=True)


def clean(t):
    t = re.sub(r'\[[^\]]*\]|<[^>]*>|【[^】]*】', '', str(t))
    return re.sub(r'[^\w\s%.]', ' ', t)


def cluster(df, th=0.5):
    df = df.copy()
    df['t'] = df['제목'].map(clean)
    df['kw'] = df['키워드'].fillna('').map(lambda s: ' '.join(s.split(',')[:25]))
    x1 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3), min_df=2, sublinear_tf=True).fit_transform(df['t'])
    x2 = TfidfVectorizer(token_pattern=r'[^ ]{2,}', min_df=2, max_df=0.05, sublinear_tf=True).fit_transform(df['kw'])
    x = normalize(hstack([x1 * 0.5, x2 * 0.5]).tocsr())
    d, idx = NearestNeighbors(n_neighbors=15, metric='cosine').fit(x).kneighbors(x)
    par = list(range(len(df)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for i in range(len(df)):
        for dist, j in zip(d[i], idx[i]):
            if j != i and 1 - dist >= th:
                par[f(i)] = f(j)
    df['c'] = [f(i) for i in range(len(df))]
    return df


if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    th = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    mino = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    df = cluster(load(src), th)
    df.to_pickle(out)
    g = df.groupby('c').agg(n=('제목', 'size'), outlets=('언론사', 'nunique'))
    g = g[g.outlets >= mino].sort_values(['outlets', 'n'], ascending=False)
    print(f'기사 {len(df)}건, 언론사 {mino}곳 이상 묶음 {len(g)}개')
    for c, r in g.iterrows():
        sub = df[df.c == c]
        print(f'\n### c={c} n={r.n} 언론사={r.outlets} [{",".join(sorted(set(sub["일자"].astype(str).str[-4:])))}]')
        for t in sub.drop_duplicates('언론사')['제목'].head(4):
            print('  -', t)
