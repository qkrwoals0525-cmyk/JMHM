import glob, pandas as pd
CODE = {'F':'사실 전달','C':'갈등','R':'원인·책임','N':'부정 결과·우려','A':'긍정 성과','P':'대응·조치','O':'기타'}
FR = list(CODE.values())
d = pd.read_pickle('headlines_all.pkl')
d['n'] = d.hid.str[3:].astype(int)
# 1) 팀 공식 v3 라벨 (파일럿 주, 검증 30건 제외)
l = pd.read_csv('/home/claude/jmhm/outputs/headline-framing/labels/labels_claude_v3.csv', encoding='utf-8-sig')
v = set(pd.read_csv('/home/claude/jmhm/data/headline-framing/pilot/verify_ids.csv', encoding='utf-8-sig').id)
l = l.fillna('')  # 검증 30건도 포함 (훈민 요청, 2026-11-28)
v3 = {(r['언론사'], r['제목']): r for _, r in l.iterrows()}
# 2) 이번에 붙인 라벨
mine = {}; notes = []
for f in sorted(glob.glob('lab_*.txt')):
    for line in open(f, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip(): continue
        p = (line.split('|') + [''] * 6)[:6]
        n, m, me, s, se, memo = int(p[0]), p[1], p[2], p[3], p[4], p[5]
        mine[n] = (m, me, s, se)
        if memo: notes.append((n, memo))
import unicodedata
def fixev(ev, h):
    out = []
    for e in [x.strip() for x in ev.split('/') if x.strip()]:
        if e not in h:
            nh = unicodedata.normalize('NFKC', h); ne = unicodedata.normalize('NFKC', e)
            if len(nh) == len(h) and ne in nh:
                i = nh.index(ne); e = h[i:i + len(ne)]
        out.append(e)
    return ' / '.join(out)
rows = []
for r in d.itertuples():
    base = dict(hid=r.hid, news_id=r.news_id, week=r.week, event=r.event, basefact=r.basefact, date=r.date, outlet=r.outlet, headline=r.headline)
    k = (r.outlet, r.headline)
    if r.week == 'W4' and k in v3:
        x = v3[k]
        rows.append(base | dict(main=x['메인 프레임'], main_ev=x['메인 근거'], sub=x['서브 프레임'], sub_ev=x['서브 근거'], source='팀 v3')); continue
    m, me, s, se = mine.get(r.n, ('F', '', '', ''))
    if m == 'X': continue
    rows.append(base | dict(main=CODE[m], main_ev=fixev(me, r.headline), sub=CODE.get(s, ''), sub_ev=fixev(se, r.headline), source='이번 silver'))
out = pd.DataFrame(rows)
out['v3_main'] = out['main']
ov = {}
for line in open('v4_overrides.txt', encoding='utf-8'):
    p = (line.rstrip('\n').split('|') + [''] * 6)[:6]
    if p[0]: ov[p[0]] = p[1:5]
for i, r in out.iterrows():
    if r.source == '검증 중': continue
    if r.hid in ov:
        m, me, s_, se = ov[r.hid]
        out.at[i, 'main'] = CODE[m]; out.at[i, 'main_ev'] = fixev(me, r.headline)
        out.at[i, 'sub'] = CODE.get(s_, ''); out.at[i, 'sub_ev'] = fixev(se, r.headline)
    out.at[i, 'source'] = 'silver v4' + (' (팀 v3에서)' if r.source == '팀 v3' else '')
# 검사
bad = []
for r in out.itertuples():
    if r.source == '검증 중': continue
    if r.main not in FR: bad.append((r.hid, '프레임 이름'))
    if r.main not in ('사실 전달', '기타') and not r.main_ev: bad.append((r.hid, '근거 없음'))
    for e in [x.strip() for x in (r.main_ev + '/' + r.sub_ev).split('/') if x.strip()]:
        if e not in r.headline: bad.append((r.hid, f'근거 "{e}" 제목에 없음'))
    if r.sub and r.sub == r.main: bad.append((r.hid, '서브=메인'))
print('문제', bad)
nv = out[out.source != '검증 중']
print('서브 비율', f"{(nv['sub'] != '').mean():.1%}")
print(nv['main'].value_counts().to_dict())
# 2·3주: 걸러내기 + Claude 라벨 (w23/)
CODE_ = CODE
w23 = pd.read_pickle('w23/labeled23.pkl')
HOW = {'claude': 'Claude', '걸러냄': '걸러냄', '유사': '유사 제목'}
base23 = d[d.week.isin(['W2', 'W3'])].set_index('hid')
add = []
for r in w23.itertuples():
    b = base23.loc[r.hid]
    add.append(dict(hid=r.hid, news_id=b.news_id, week=b.week, event=b.event, basefact=b.basefact, date=b.date, outlet=b.outlet, headline=b.headline,
                    main=CODE_[r.main], main_ev=r.me, sub=CODE_.get(r.sub, ''), sub_ev=r.se, source='silver v4', v3_main='', how='Claude' if r.read else HOW[r.how]))
out = out[~out.week.isin(['W2', 'W3'])].copy(); out['how'] = 'Claude'
out = pd.concat([out, pd.DataFrame(add)], ignore_index=True)
out.to_pickle('labeled.pkl')
nt = pd.DataFrame([l.rstrip('\n').split('|', 1) for f in ['v4_notes.txt', 'w23/notes.txt'] for l in open(f, encoding='utf-8') if l.strip()], columns=['hid', 'memo'])
nt.to_pickle('notes.pkl')
# 사건별 10곳 미만 확인
g = out.groupby(['week', 'event']).outlet.nunique()
print(g[g < 10])
