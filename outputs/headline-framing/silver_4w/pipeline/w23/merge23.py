import glob, unicodedata, pandas as pd
CODE = {'F':'사실 전달','C':'갈등','R':'원인·책임','N':'부정 결과·우려','A':'긍정 성과','P':'대응·조치','O':'기타'}
d = pd.read_pickle('../headlines_all.pkl'); d = d[d.week.isin(['W2','W3'])]
p = pd.read_csv('prefilter.csv', encoding='utf-8-sig').set_index('id')
lab = {}
for f in sorted(glob.glob('lab*.txt')):
    for line in open(f, encoding='utf-8'):
        q = (line.rstrip('\n').split('|') + [''] * 6)[:6]
        if q[0]: lab[q[0]] = q[1:5]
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
    read = pr['처리'] == 'claude' or pr['표본검사'] == 'Y'
    m, me, s, se = lab.get(r.hid, ['F', '', '', ''])
    rows[r.hid] = dict(hid=r.hid, main=m, me=fixev(me, r.headline), sub=s, se=fixev(se, r.headline), read=read, how=pr['처리'], follow=pr['따라갈 id'], sample=pr['표본검사'] == 'Y', headline=r.headline)
# 걸러낸 제목: 표본이 아니면 사실 전달 / 유사는 따라갈 id 라벨 복사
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
            x['me'] = fixev(src['me'], x['headline']) if all(e.strip() in x['headline'] for e in src['me'].split('/') if e.strip()) else ''
            x['se'] = fixev(src['se'], x['headline']) if all(e.strip() in x['headline'] for e in src['se'].split('/') if e.strip()) else ''
for line in open('lab7.txt', encoding='utf-8'):
    q = (line.rstrip('\n').split('|') + [''] * 6)[:6]
    if q[0] in rows: rows[q[0]].update(main=q[1], me=fixev(q[2], rows[q[0]]['headline']), sub=q[3], se=q[4])
out = pd.DataFrame(rows.values())
out = out[out.main != 'X']
bad = [(r.hid, e) for r in out.itertuples() for e in (r.me + '/' + r.se).split('/') if e.strip() and e.strip() not in r.headline]
noev = out[(~out.main.isin(['F', 'O'])) & (out.me == '')]
print('근거 문제', bad[:10], '| 근거 빈 프레임', len(noev), noev[['hid', 'main', 'how']].head().values.tolist())
lk = pd.DataFrame(leak, columns=['hid', 'how', 'diff'])
lk = lk[lk.hid.map(lambda h: rows[h]['main'] != 'X')]
print('표본', len(lk), '| 다른 것', int(lk['diff'].sum()), lk.groupby('how')['diff'].agg(['sum', 'size']).to_dict())
print(out.main.map(CODE).value_counts().to_dict(), '| 서브', (out['sub'] != '').mean().round(3))
out.to_pickle('labeled23.pkl'); lk.to_pickle('leak23.pkl')
print(lk[lk['diff']].merge(out[['hid','main','headline']], on='hid').values.tolist())
