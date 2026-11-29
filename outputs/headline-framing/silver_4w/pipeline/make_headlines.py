import sys, pandas as pd
sys.path.insert(0, '.')
from events_cfg import EV, EXCLUDE, split
WEEKS = {'W1': '10/7–10/13', 'W2': '10/14–10/20', 'W3': '10/21–10/27', 'W4': '10/28–11/4'}
rows = []; ex = []
for w in sorted({e[0] for e in EV}):
    df = pd.read_pickle(f'{w}.pkl')
    for (ww, c), name in EXCLUDE.items():
        if ww == w: ex.append((w, name, len(df[df.c == c]), df[df.c == c]['언론사'].nunique()))
    n = 0
    for ww, c, key, name, bf in EV:
        if ww != w: continue
        sub = df[df.c.isin(c if isinstance(c, tuple) else [c])]
        if key: sub = split(key, sub)
        sub = sub.drop_duplicates(['언론사', '제목'])
        n += 1
        for r in sub.itertuples():
            rows.append(dict(news_id=r[df.columns.get_loc('뉴스 식별자') + 1], week=w, event=name, basefact=bf,
                             date=str(r.일자), outlet=r.언론사, headline=r.제목, kw=r.키워드))
out = pd.DataFrame(rows)
out['date'] = pd.to_datetime(out['date']).dt.strftime('%Y-%m-%d')
# 검증 30건 표시
pilot = pd.read_csv('/home/claude/jmhm/data/headline-framing/pilot/headlines.csv', encoding='utf-8-sig')
vid = pd.read_csv('/home/claude/jmhm/data/headline-framing/pilot/verify_ids.csv', encoding='utf-8-sig')['id']
vk = set(map(tuple, pilot[pilot.id.isin(vid)][['언론사', '제목']].values))
out['verify'] = [(o, h) in vk for o, h in zip(out.outlet, out.headline)]
out = out.sort_values(['week', 'event', 'date', 'outlet']).reset_index(drop=True)
out['_n'] = out.groupby('week').cumcount() + 1
old = {'W1': 0, 'W4': 652}
out.insert(0, 'hid', [f'{w}-{n + old.get(w, 0):04d}' if w in old else f'{w}-{n:04d}' for w, n in zip(out.week, out._n)])
out = out.drop(columns='_n')
out.to_pickle('headlines_all.pkl')
s = out.groupby(['week', 'event']).agg(n=('headline', 'size'), o=('outlet', 'nunique'))
print(s[s.o < 10])
print(out.groupby('week').agg(ev=('event', 'nunique'), n=('headline', 'size')))
print('verify matched', out.verify.sum(), 'of', len(vk))
pd.DataFrame(ex, columns=['week', 'name', 'n', 'o']).to_pickle('excluded.pkl')
