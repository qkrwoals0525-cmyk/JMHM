import csv, pandas as pd
from ev8 import EV, EXCLUDE
S = '/home/claude/jmhm/outputs/headline-framing/silver_4w/'
CODE = {'F':'사실 전달','C':'갈등','R':'원인·책임','N':'부정 결과·우려','A':'긍정 성과','P':'대응·조치','O':'기타'}
d = pd.read_pickle('w8_all.pkl'); lab = pd.read_pickle('labeled8.pkl'); notes = pd.read_pickle('notes8.pkl')
cand = pd.read_csv('../W8_candidates.csv').set_index('c')
d = d.merge(lab[['hid','main','me','sub','se','how']], on='hid')
kw = {name: cand.loc[c[0] if isinstance(c, tuple) else c, '키워드'] for c, _, name, _ in EV}
ev = d.groupby('event').agg(headlines=('hid','size'), outlets=('outlet','nunique'), start=('date','min'), end=('date','max')).reset_index()
assert (ev.outlets >= 6).all()
ev = ev.sort_values(['headlines','event'], ascending=[False, True]).reset_index(drop=True)
ev['event_id'] = [f'W8-E{i+1:02d}' for i in range(len(ev))]
bf = {n: b for _, _, n, b in EV}
ev['week'] = 'W8'; ev['기본 사실'] = ev.event.map(bf); ev['keywords'] = ev.event.map(kw)
eid = dict(zip(ev.event, ev.event_id))
how = {'claude':'Claude','걸러냄':'걸러냄','유사':'유사 제목'}
L = pd.DataFrame({'hid': d.hid, 'news_id': d.news_id, 'week': 'W8', 'event_id': d.event.map(eid), 'event': d.event,
  'date': d.date, 'outlet': d.outlet, 'outlet_type': d.outlet_type, 'headline': d.headline,
  '메인 프레임': d.main.map(CODE), '메인 근거': d.me, '서브 프레임': d['sub'].map(lambda s: CODE.get(s, '')), '서브 근거': d.se,
  '라벨 출처': 'silver v4', '라벨 방식': d.how.map(how), 'v3 메인 프레임': ''})
L = L.sort_values('hid')
old = pd.read_csv(S+'labels_silver_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
oe = pd.read_csv(S+'events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
assert not old.week.eq('W8').any() and list(L.columns) == list(old.columns)
pd.concat([old, L.astype(str)]).to_csv(S+'labels_silver_4w.csv', index=False, encoding='utf-8-sig')
pd.concat([oe, ev[list(oe.columns)].astype(str)]).to_csv(S+'events_4w.csv', index=False, encoding='utf-8-sig')
# 애매 사례 목록
amb = pd.read_csv(S+'ambiguous_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
n = notes.merge(L[['hid','week','event_id','event','headline','메인 프레임','서브 프레임']], on='hid')
A = pd.DataFrame({'hid':n.hid,'week':n.week,'event_id':n.event_id,'event':n.event,'headline':n.headline,'이렇게 둠(메인)':n['메인 프레임'],'서브':n['서브 프레임'],'애매한 점':n.memo})
pd.concat([amb, A[list(amb.columns)]]).to_csv(S+'ambiguous_4w.csv', index=False, encoding='utf-8-sig')
ex = pd.read_csv(S+'excluded_events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
xx = pd.read_pickle('excluded.pkl')
X = pd.DataFrame({'week':'W8','사건':xx.name,'기사 수':xx.n,'언론사 수':xx.o,'제외 이유':'개인 피해자 중심 범죄 사건'})
pd.concat([ex, X.astype(str)]).to_csv(S+'excluded_events_4w.csv', index=False, encoding='utf-8-sig')
print(len(L), len(ev), len(A), len(X)); print(L['라벨 방식'].value_counts().to_dict())
print(L.groupby('event')['메인 프레임'].value_counts().unstack(fill_value=0).to_string())
