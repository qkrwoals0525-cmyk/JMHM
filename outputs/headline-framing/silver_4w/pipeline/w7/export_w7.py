"""W7 라벨 → silver_4w/ 네 CSV에 W7 행 추가 (같은 열 구성, v3 메인 프레임은 비움)"""
import collections, math, pandas as pd
from pathlib import Path
from events_w7 import EV
S = Path(__file__).resolve().parents[2]
W = 'W7'
hl = pd.read_pickle('headlines_w7.pkl'); lab = pd.read_csv('labeled_w7.csv', encoding='utf-8-sig')
d = hl.merge(lab, on='id')
bf = {n: b for _, _, n, b in EV}
ev = d.groupby('사건', sort=False).agg(headlines=('제목', 'size'), outlets=('언론사', 'nunique'), start=('일자', 'min'), end=('일자', 'max')).reset_index()
small = ev[ev.outlets < 6]; ev = ev[ev.outlets >= 6]
d = d[d['사건'].isin(ev['사건'])]
ev = ev.sort_values(['outlets', 'headlines'], ascending=False).reset_index(drop=True)
ev['event_id'] = [f'{W}-E{i:02d}' for i in range(1, len(ev) + 1)]
raw = pd.read_csv('W7_articles.csv'); N = len(raw); df = collections.Counter()
for s in raw['키워드'].fillna(''): df.update(set(s.split(',')))
def kw(sub):
    tf = collections.Counter()
    for s in sub.kw.fillna(''): tf.update(set(s.split(',')))
    sc = {k: tf[k] / len(sub) * math.log(N / df[k]) for k in tf if len(k) >= 2 and df[k] and tf[k] >= len(sub) * 0.3}
    return ' · '.join(k for k, _ in sorted(sc.items(), key=lambda x: -x[1])[:5])
ev['keywords'] = [kw(d[d['사건'] == e]) for e in ev['사건']]
eid = dict(zip(ev['사건'], ev.event_id))
d['event_id'] = d['사건'].map(eid)
L = pd.DataFrame({'hid': d.id, 'news_id': d.news_id, 'week': W, 'event_id': d.event_id, 'event': d['사건'], 'date': d['일자'],
                  'outlet': d['언론사'], 'outlet_type': d['유형'], 'headline': d['제목'], '메인 프레임': d['메인 프레임'],
                  '메인 근거': d['메인 근거'].fillna(''), '서브 프레임': d['서브 프레임'].fillna(''), '서브 근거': d['서브 근거'].fillna(''),
                  '라벨 출처': 'silver v4', '라벨 방식': d['라벨 방식'], 'v3 메인 프레임': ''})
L = L.sort_values(['event_id', 'date', 'outlet'])
E = pd.DataFrame({'event_id': ev.event_id, 'week': W, 'event': ev['사건'], '기본 사실': ev['사건'].map(bf), 'keywords': ev.keywords,
                  'headlines': ev.headlines, 'outlets': ev.outlets, 'start': ev.start, 'end': ev.end})
nt = [l.rstrip('\n').split('|', 1) for l in open('notes.txt', encoding='utf-8') if l.strip()]
nt = pd.DataFrame(nt, columns=['hid', '애매한 점']).merge(L[['hid', 'week', 'event_id', 'event', 'headline', '메인 프레임', '서브 프레임']], on='hid')
A = nt.rename(columns={'메인 프레임': '이렇게 둠(메인)', '서브 프레임': '서브'})[['hid', 'week', 'event_id', 'event', 'headline', '이렇게 둠(메인)', '서브', '애매한 점']].sort_values(['event_id', 'hid'])
X = pd.read_csv('excluded_w7.csv', encoding='utf-8-sig'); X.insert(0, 'week', W); X['제외 이유'] = '개인 피해자 중심 사건 (범죄·사망)'
for f, new in [('labels_silver_4w.csv', L), ('events_4w.csv', E), ('ambiguous_4w.csv', A), ('excluded_events_4w.csv', X)]:
    old = pd.read_csv(S / f, encoding='utf-8-sig', dtype=str, keep_default_na=False)
    assert list(new.columns) == list(old.columns), (f, list(new.columns), list(old.columns))
    old = old[old.week != W]
    pd.concat([old, new.astype(str)], ignore_index=True).to_csv(S / f, index=False, encoding='utf-8-sig')
    print(f, len(old), '+', len(new))
wk = pd.read_csv(S / 'weeks.csv', encoding='utf-8-sig', dtype=str); wk = wk[wk.week != W]
wk = pd.concat([wk, pd.DataFrame([dict(week=W, label='7주', range='11/19–11/25', collected=14536, available='True', file='NewsResult_20261119-20261125.xlsx')])])
wk.to_csv(S / 'weeks.csv', index=False, encoding='utf-8-sig')
print('작은 사건 뺌', small.values.tolist())
print(E[['event_id', 'event', 'headlines', 'outlets']].to_string())
