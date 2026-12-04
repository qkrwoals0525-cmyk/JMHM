import pandas as pd, collections
S = '/home/claude/jmhm/outputs/headline-framing/silver_4w/'
d = pd.read_csv('labeled_full.csv', encoding='utf-8-sig')
full = pd.read_csv('full.csv', encoding='utf-8-sig')[['id','news_id','event_id','kw']]
d = d.merge(full, on='id')
ev = pd.read_csv('events.csv', encoding='utf-8-sig')
ev.loc[ev.event_id == 'W5-E02', '기본사실'] = '이 대통령이 이용철 방위사업청장을 법무부 장관 후보자로 지명 (같은 날 국세청장·정무수석 등 다른 인사도 발표)'
lab = pd.DataFrame({
    'hid': [f'W5-{i:04d}' for i in d.id], 'news_id': d.news_id, 'week': 'W5', 'event_id': d.event_id, 'event': d.사건,
    'date': d.일자, 'outlet': d.언론사, 'outlet_type': d.유형, 'headline': d.제목,
    '메인 프레임': d['메인 프레임'], '메인 근거': d['메인 근거'], '서브 프레임': d['서브 프레임'], '서브 근거': d['서브 근거'],
    '라벨 출처': 'silver v4', '라벨 방식': d['라벨 방식'], 'v3 메인 프레임': ''})
old = pd.read_csv(S + 'labels_silver_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
assert list(old.columns) == list(lab.columns)
old = old[old.week != 'W5']
pd.concat([old, lab.astype(str)]).to_csv(S + 'labels_silver_4w.csv', index=False, encoding='utf-8-sig')
rows = []
for e in ev.itertuples():
    g = d[d.event_id == e.event_id]
    cnt = collections.Counter(k for s in g.kw.fillna('') for k in dict.fromkeys(s.split(',')[:10]) if k)
    rows.append(dict(event_id=e.event_id, week='W5', event=e.사건, **{'기본 사실': e.기본사실},
                     keywords=' · '.join(k for k, _ in cnt.most_common(5)), headlines=len(g), outlets=g.언론사.nunique(),
                     start=g.일자.min(), end=g.일자.max()))
oe = pd.read_csv(S + 'events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
oe = oe[oe.week != 'W5']
ne = pd.DataFrame(rows); assert list(oe.columns) == list(ne.columns)
pd.concat([oe, ne.astype(str)]).to_csv(S + 'events_4w.csv', index=False, encoding='utf-8-sig')
print(ne[['event_id','event','keywords','headlines','outlets']].to_string())
