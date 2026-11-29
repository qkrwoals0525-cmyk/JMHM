"""빅카인즈 엑셀 한 주치 → 사건 후보표 (사람·Claude가 볼 것만 짧게).

사용법 (JMHM 저장소 루트에서):
    python outputs/headline-framing/scripts/make_week.py <엑셀> <주 이름 예: W5> [출력 폴더]

하는 일:
1. 엑셀에서 필요한 열(뉴스 식별자, 일자, 언론사, 제목, 키워드)만 남긴다. 분석제외·사진 캡션은 뺀다.
2. cluster.py 방식(임계값 0.5)으로 묶는다. 임계값을 올리면 섞임은 줄지만 한 사건이 너무 많이 쪼개져서
   (experiments/clustering/RESULT.md) 묶는 방식은 그대로 두고, 의심스러운 묶음에 표시만 단다.
3. 12곳 중 10곳 이상이 보도한 묶음만 후보표로 낸다. 표시:
   - 섞임 의심: 묶음 안 작은 갈래(공통 이웃 3개 이상으로 이은 것) 둘의 주요 키워드가 거의 안 겹침
   - 날짜 두 덩어리: 이틀 이상 비는 날을 사이에 두고 양쪽 모두 4곳 이상 보도 (지표 날짜 나누기, 후속 사건 확인용)
   - 범죄 의심: 개인 피해자 범죄 단어 (사건 목록에서 뺄지 확인)
출력:
   <출력 폴더>/<주>_articles.csv   기사별 묶음 번호 c (필요한 열만)
   <출력 폴더>/<주>_candidates.csv 후보 묶음 표
   <출력 폴더>/<주>.pkl            cluster.py 출력과 같은 형식 (다음 단계 make_headlines.py가 읽음)
화면에는 후보마다 4줄(요약 1줄 + 예시 제목 3개)만 보여준다. 표시가 없어도 섞임이 없다는 뜻은 아니다. 표시가 붙은 묶음만 자세히 보면 된다.
"""
import collections
import os
import sys
import warnings

import pandas as pd
from sklearn.neighbors import NearestNeighbors

sys.path.insert(0, os.path.dirname(__file__))
from cluster import load, cluster, clean  # noqa: E402

warnings.filterwarnings('ignore')
KEEP = ['뉴스 식별자', '일자', '언론사', '제목', '키워드']
CRIME = ['살해', '살인', '흉기', '방화', '납치', '성폭행', '성추행', '강도', '피살', '시신', '스토킹', '교제폭력', '영아', '숨진 채']


def subgroups(df, th=0.5, m=3, k=15):
    """공통 이웃이 m개 이상인 것끼리만 이은 작은 갈래 번호."""
    from scipy.sparse import hstack
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize
    t = df['제목'].map(clean)
    kw = df['키워드'].fillna('').map(lambda s: ' '.join(s.split(',')[:25]))
    x1 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3), min_df=2, sublinear_tf=True).fit_transform(t)
    x2 = TfidfVectorizer(token_pattern=r'[^ ]{2,}', min_df=2, max_df=0.05, sublinear_tf=True).fit_transform(kw)
    x = normalize(hstack([x1 * 0.5, x2 * 0.5]).tocsr())
    d, idx = NearestNeighbors(n_neighbors=k, metric='cosine').fit(x).kneighbors(x)
    good = [set(j for dd, j in zip(d[i], idx[i]) if 1 - dd >= th) for i in range(len(df))]
    par = list(range(len(df)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for i in range(len(df)):
        for j in good[i]:
            if j != i and len(good[i] & good[j]) >= m:
                par[f(i)] = f(j)
    return [f(i) for i in range(len(df))]


def topkw(g, n=6):
    c = collections.Counter(k for s in g['키워드'].fillna('') for k in set(s.split(',')[:15]) if len(k) >= 2)
    return [k for k, _ in c.most_common(n)]


def flags(g):
    out, ex = [], [g['제목'].iloc[0]]
    sub = g.groupby('s').agg(n=('제목', 'size'), o=('언론사', 'nunique'))
    big = list(sub[(sub.n >= 5) & (sub.o >= 3)].sort_values('n', ascending=False).index)
    kws = {s: set(topkw(g[g.s == s])) for s in big}
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            if len(kws[a] & kws[b]) <= 1 and '섞임 의심' not in out:
                out.append('섞임 의심')
                ex = [g[g.s == a]['제목'].iloc[0], g[g.s == b]['제목'].iloc[0]]
    days = sorted(g.d.unique())
    for a, b in zip(days, days[1:]):
        if (b - a).days >= 2:
            L, R = g[g.d <= a], g[g.d >= b]
            if L['언론사'].nunique() >= 4 and R['언론사'].nunique() >= 4:
                out.append(f'날짜 두 덩어리 (~{pd.Timestamp(a):%m/%d} | {pd.Timestamp(b):%m/%d}~)')
                if len(ex) < 2:
                    ex = [L['제목'].iloc[0], R['제목'].iloc[0]]
                break
    if g['제목'].str.contains('|'.join(CRIME), na=False).mean() >= 0.3:
        out.append('범죄 의심')
    return out, ex


def main():
    src, week = sys.argv[1], sys.argv[2]
    outdir = sys.argv[3] if len(sys.argv) > 3 else '.'
    os.makedirs(outdir, exist_ok=True)
    df = load(src)[KEEP]
    df = cluster(df, 0.5)
    df['s'] = subgroups(df)
    df['d'] = pd.to_datetime(df['일자'].astype(str)).dt.normalize()
    df[KEEP + ['c']].to_csv(f'{outdir}/{week}_articles.csv', index=False, encoding='utf-8-sig')
    df.drop(columns=['s', 'd']).to_pickle(f'{outdir}/{week}.pkl')
    rows = []
    for c, g in df.groupby('c'):
        if g['언론사'].nunique() < 10:
            continue
        fl, ex = flags(g)
        for t in g.drop_duplicates('언론사')['제목']:
            if len(ex) >= 3:
                break
            if t not in ex:
                ex.append(t)
        per_day = g.d.dt.strftime('%m/%d').value_counts().sort_index()
        rows.append(dict(c=c, 기사=len(g), 언론사=g['언론사'].nunique(), 날짜=' '.join(f'{k}:{v}' for k, v in per_day.items()),
                         키워드=' · '.join(topkw(g, 5)), 표시=' / '.join(fl), 예시1=ex[0], 예시2=ex[1] if len(ex) > 1 else '', 예시3=ex[2] if len(ex) > 2 else ''))
    cand = pd.DataFrame(rows).sort_values(['언론사', '기사'], ascending=False)
    cand.to_csv(f'{outdir}/{week}_candidates.csv', index=False, encoding='utf-8-sig')
    print(f'{week}: 기사 {len(df)}건 → 10곳 이상 묶음 {len(cand)}개, 표시 붙은 것 {(cand.표시 != "").sum()}개\n')
    for r in cand.itertuples():
        print(f'c={r.c} | {r.기사}건 {r.언론사}곳 | {r.날짜} | {r.키워드}' + (f' | ⚠ {r.표시}' if r.표시 else ''))
        print(f'   - {r.예시1}')
        for t in (r.예시2, r.예시3):
            if t:
                print(f'   - {t}')


if __name__ == '__main__':
    main()
