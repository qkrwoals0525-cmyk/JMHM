import pandas as pd
from ev8 import EV, EXCLUDE, split
df = pd.read_pickle('../W8.pkl')
lab = pd.read_csv('/home/claude/jmhm/outputs/headline-framing/silver_4w/labels_silver_4w.csv')
otype = dict(zip(lab.outlet, lab.outlet_type))
rows = []
for c, key, name, bf in EV:
    sub = df[df.c.isin(c if isinstance(c, tuple) else [c])]
    if key: sub = split(key, sub)
    sub = sub.drop_duplicates(['언론사', '제목'])
    for r in sub.itertuples():
        rows.append(dict(news_id=str(getattr(r, '_1')), event=name, basefact=bf, date=str(r.일자), outlet=r.언론사, headline=r.제목))
out = pd.DataFrame(rows).drop_duplicates(['outlet', 'headline'])
out['date'] = pd.to_datetime(out['date']).dt.strftime('%Y-%m-%d')
out = out.sort_values(['event', 'date', 'outlet']).reset_index(drop=True)
out.insert(0, 'hid', [f'W8-{i+1:04d}' for i in range(len(out))])
out['outlet_type'] = out.outlet.map(otype)
assert out.outlet_type.notna().all()
out.to_pickle('w8_all.pkl')
out.rename(columns={'hid':'id','date':'일자','outlet':'언론사','outlet_type':'유형','headline':'제목','event':'사건'})[['id','일자','언론사','유형','제목','사건']].to_csv('headlines.csv', index=False, encoding='utf-8-sig')
pd.DataFrame([(n, b) for _, _, n, b in EV], columns=['사건', '기본 사실']).to_csv('basefacts.csv', index=False, encoding='utf-8-sig')
s = out.groupby('event').agg(n=('headline','size'), o=('outlet','nunique')); print(s.sort_values('n')); print(len(out), out.event.nunique())
ex = [(n, len(df[df.c==c].drop_duplicates(['언론사','제목'])), df[df.c==c]['언론사'].nunique()) for c, n in EXCLUDE.items()]
pd.DataFrame(ex, columns=['name','n','o']).to_pickle('excluded.pkl'); print(ex)
