import glob, unicodedata, pandas as pd
CODE = {'F':'사실 전달','C':'갈등','R':'원인·책임','N':'부정 결과·우려','A':'긍정 성과','P':'대응·조치','O':'기타'}
d = pd.read_pickle('w8_all.pkl')
p = pd.read_csv('prefilter.csv', encoding='utf-8-sig').set_index('id')
lab, notes = {}, []
for f in sorted(glob.glob('lab*.txt')):
    for line in open(f, encoding='utf-8'):
        q = (line.rstrip('\n').split('|') + [''] * 6)[:6]
        if q[0]:
            lab[q[0]] = q[1:5]
            if q[5]: notes.append((q[0], q[5]))
def fixev(ev, h):
    out = []
    for e in [x.strip() for x in ev.split('/') if x.strip()]:
        if e not in h:
            nh = unicodedata.normalize('NFKC', h); ne = unicodedata.normalize('NFKC', e)
            if len(nh) == len(h) and ne in nh: i = nh.index(ne); e = h[i:i + len(ne)]
        out.append(e)
    return ' / '.join(out)
rows = {}
for r in d.itertuples():
    pr = p.loc[r.hid]
    m, me, s, se = lab.get(r.hid, ['F', '', '', ''])
    rows[r.hid] = dict(hid=r.hid, main=m, me=fixev(me, r.headline), sub=s, se=fixev(se, r.headline),
                       how=pr['처리'], follow=pr['따라갈 id'], sample=pr['표본검사'] == 'Y', headline=r.headline)
leak = []
for h, x in rows.items():
    if x['how'] == '걸러냄':
        if x['sample']: leak.append((h, '걸러냄', x['main'] != 'F'))
        else: x.update(main='F', me='', sub='', se='')
    elif x['how'] == '유사':
        src = rows[x['follow']]
        if x['sample']: leak.append((h, '유사', x['main'] != src['main']))
        else:
            x.update(main=src['main'], sub=src['sub'])
            ok = lambda ev: all(e.strip() in x['headline'] for e in ev.split('/') if e.strip())
            x['me'] = fixev(src['me'], x['headline']) if ok(src['me']) else ''
            x['se'] = fixev(src['se'], x['headline']) if ok(src['se']) else ''
out = pd.DataFrame(rows.values())
excl = out[out.main == 'X']; out = out[out.main != 'X']
bad = [(r.hid, e) for r in out.itertuples() for e in (r.me + '/' + r.se).split('/') if e.strip() and e.strip() not in r.headline]
noev = out[(~out.main.isin(['F', 'O'])) & (out.me == '')]
print('뺀 제목', len(excl), '| 근거 문제', bad, '| 근거 빈 프레임', noev[['hid','main','how','headline']].values.tolist())
lk = pd.DataFrame(leak, columns=['hid', 'how', 'diff']); lk = lk[lk.hid.isin(out.hid)]
print('표본', len(lk), '| 다른 것', int(lk['diff'].sum()), lk[lk['diff']].merge(out[['hid','main','headline']], on='hid').values.tolist())
print(out.main.map(CODE).value_counts().to_dict(), '| 서브', int((out['sub'] != '').sum()))
out.to_pickle('labeled8.pkl'); pd.DataFrame(notes, columns=['hid','memo']).to_pickle('notes8.pkl')
