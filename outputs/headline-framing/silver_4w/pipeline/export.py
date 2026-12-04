import collections, math, pandas as pd
from pathlib import Path
OUT = Path('/home/claude/jmhm/outputs/headline-framing/silver_4w'); OUT.mkdir(exist_ok=True)
TYPE = lambda o: '방송' if o in {'KBS','MBC','SBS','YTN'} else '경제지' if o in {'매일경제','한국경제'} else '종합일간지'
WEEKS = [('W1','1주','10/7–10/13','20261007-20261013'),('W2','2주','10/14–10/20','20261014-20261020'),
         ('W3','3주','10/21–10/27','20261021-20261027'),('W4','4주 (파일럿)','10/28–11/4','20261028-20261104')]
lab = pd.read_pickle('labeled.pkl'); hl = pd.read_pickle('headlines_all.pkl')
avail = sorted(lab.week.unique())
# 사건 id
ev = lab.groupby(['week','event'],sort=False).agg(basefact=('basefact','first'),headlines=('headline','size'),outlets=('outlet','nunique'),
      start=('date','min'),end=('date','max')).reset_index()
small = ev[ev.outlets < 6]
ev = ev[ev.outlets >= 6]
lab = lab[lab.set_index(['week','event']).index.isin(ev.set_index(['week','event']).index)]
ev = ev.sort_values(['week','outlets','headlines'],ascending=[True,False,False])
ev['event_id'] = ev.groupby('week').cumcount().add(1).map(lambda i:f'{i:02d}')
ev['event_id'] = ev.week+'-E'+ev.event_id
# 키워드 (빅카인즈 키워드 중 그 사건에 특징적인 것)
kws = {}
for w in avail:
    raw = pd.read_pickle(f'{w}.pkl'); N=len(raw); dfreq=collections.Counter()
    for s in raw['키워드'].fillna(''): dfreq.update(set(s.split(',')))
    for (ww,e),sub in hl[hl.week==w].groupby(['week','event']):
        tf=collections.Counter()
        for s in sub.kw.fillna(''): tf.update(set(s.split(',')))
        sc={k:tf[k]/len(sub)*math.log(N/dfreq[k]) for k in tf if len(k)>=2 and dfreq[k] and tf[k]>=len(sub)*0.3}
        kws[(ww,e)]=' · '.join([k for k,_ in sorted(sc.items(),key=lambda x:-x[1])[:5]])
ev['keywords']=[kws.get((w,e),'') for w,e in zip(ev.week,ev.event)]
eid = dict(zip(zip(ev.week,ev.event),ev.event_id))
lab['event_id']=[eid[(w,e)] for w,e in zip(lab.week,lab.event)]
lab['outlet_type']=lab.outlet.map(TYPE)
cols=['hid','news_id','week','event_id','event','date','outlet','outlet_type','headline','main','main_ev','sub','sub_ev','source','how','v3_main']
lab=lab.sort_values(['week','event_id','date','outlet'])
lab[cols].rename(columns={'main':'메인 프레임','main_ev':'메인 근거','sub':'서브 프레임','sub_ev':'서브 근거','source':'라벨 출처','how':'라벨 방식','v3_main':'v3 메인 프레임'}).to_csv(OUT/'labels_silver_4w.csv',index=False,encoding='utf-8-sig')
ev[['event_id','week','event','basefact','keywords','headlines','outlets','start','end']].rename(columns={'basefact':'기본 사실'}).to_csv(OUT/'events_4w.csv',index=False,encoding='utf-8-sig')
nt = pd.read_pickle('notes.pkl').merge(lab[['hid','week','event_id','event','headline','main','sub']],on='hid')
nt = nt.sort_values(['week','event_id','hid'])
nt[['hid','week','event_id','event','headline','main','sub','memo']].rename(columns={'main':'이렇게 둠(메인)','sub':'서브','memo':'애매한 점'}).to_csv(OUT/'ambiguous_4w.csv',index=False,encoding='utf-8-sig')
ex = pd.read_pickle('excluded.pkl'); ex.columns=['week','사건','기사 수','언론사 수']; ex['제외 이유']='개인 피해자 중심 범죄 사건'
ex = pd.concat([ex, pd.DataFrame([dict(week=r.week, 사건=r.event, **{'기사 수': r.headlines, '언론사 수': r.outlets, '제외 이유': '섞인 다른 주제 제목을 빼고 나니 다룬 언론사가 6곳 미만'}) for r in small.itertuples()])], ignore_index=True)
ex.to_csv(OUT/'excluded_events_4w.csv',index=False,encoding='utf-8-sig')
raw_n = {'W1':12231,'W2':13498,'W3':14177,'W4':16058}  # 빅카인즈 다운로드 건수 (로그 기준)
pd.DataFrame([dict(week=w,label=l,range=r,collected=raw_n[w],available=w in avail,file=f'NewsResult_{f}.xlsx') for w,l,r,f in WEEKS]).to_csv(OUT/'weeks.csv',index=False,encoding='utf-8-sig')
print(ev.groupby('week').size().to_dict(), len(lab), len(nt))
