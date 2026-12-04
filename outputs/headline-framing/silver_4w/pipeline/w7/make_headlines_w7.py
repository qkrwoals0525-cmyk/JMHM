"""W7 후보표 → headlines.csv, basefacts.csv (라벨링 스킬 입력)"""
import pandas as pd
from events_w7 import EV, EXCLUDE
TYPE = lambda o: '방송' if o in {'KBS','MBC','SBS','YTN'} else '경제지' if o in {'매일경제','한국경제'} else '종합일간지'
a = pd.read_csv('W7_articles.csv')
a['md'] = pd.to_datetime(a['일자'].astype(str)).dt.strftime('%m%d')
rows = []
for c, rng, name, bf in EV:
    s = a[a.c == c]
    if rng:
        lo, hi = rng.split('-'); s = s[(s.md >= lo) & (s.md <= hi)]
    s = s.drop_duplicates(['언론사', '제목'])
    for r in s.itertuples():
        rows.append(dict(news_id=r[1], 일자=pd.to_datetime(str(r.일자)).strftime('%Y-%m-%d'), 언론사=r.언론사, 유형=TYPE(r.언론사), 제목=r.제목, 사건=name, kw=r.키워드))
d = pd.DataFrame(rows).sort_values(['사건', '일자', '언론사']).reset_index(drop=True)
d.insert(0, 'id', [f'W7-{i:04d}' for i in range(1, len(d) + 1)])
d.to_pickle('headlines_w7.pkl')
d[['id', '일자', '언론사', '유형', '제목', '사건']].to_csv('headlines.csv', index=False, encoding='utf-8-sig')
pd.DataFrame([(n, b) for _, _, n, b in EV], columns=['사건', '기본 사실']).to_csv('basefacts.csv', index=False, encoding='utf-8-sig')
ex = [(n, len(a[a.c == c].drop_duplicates(['언론사','제목'])), a[a.c == c]['언론사'].nunique()) for c, n in EXCLUDE.items()]
pd.DataFrame(ex, columns=['사건', '기사 수', '언론사 수']).to_csv('excluded_w7.csv', index=False, encoding='utf-8-sig')
g = d.groupby('사건').agg(n=('제목', 'size'), o=('언론사', 'nunique'))
print(len(d), len(g)); print(g.sort_values('o').head(10))
