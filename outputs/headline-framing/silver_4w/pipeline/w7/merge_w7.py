"""lab*.txt + prefilter.csv → labeled_w7.csv (스킬 4단계)"""
import glob, unicodedata, pandas as pd
CODE = {'F':'사실 전달','C':'갈등','R':'원인·책임','N':'부정 결과·우려','A':'긍정 성과','P':'대응·조치','O':'기타','X':'제외'}
d = pd.read_pickle('headlines_w7.pkl'); p = pd.read_csv('prefilter_final.csv', encoding='utf-8-sig').set_index('id')
lab = {}
for f in sorted(glob.glob('lab*.txt')):
    for line in open(f, encoding='utf-8'):
        q = (line.rstrip('\n').split('|') + [''] * 5)[:5]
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
    pr = p.loc[r.id]
    read = pr['처리'] == 'claude' or pr['표본검사'] == 'Y'
    m, me, s, se = lab.get(r.id, ['F', '', '', ''])
    rows[r.id] = dict(id=r.id, main=m, me=fixev(me, r.제목), sub=s, se=fixev(se, r.제목), how=pr['처리'], follow=pr['따라갈 id'],
                      sample=pr['표본검사'] == 'Y', headline=r.제목, event=r.사건)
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
excl = out[out.main == 'X']
out = out[out.main != 'X'].copy()
out['라벨 방식'] = ['Claude' if (h == 'claude' or s) else ('걸러냄' if h == '걸러냄' else '유사 제목') for h, s in zip(out.how, out['sample'])]
bad = [(r.id, e) for r in out.itertuples() for e in (r.me + '/' + r.se).split('/') if e.strip() and e.strip() not in r.headline]
noev = out[(~out.main.isin(['F', 'O'])) & (out.me == '')]
print('근거 문제', bad, '| 근거 빈 프레임', noev[['id', 'main', 'how', 'headline']].values.tolist())
lk = pd.DataFrame(leak, columns=['id', 'how', 'diff'])
print('제외', len(excl), excl.groupby('event').size().to_dict())
print('표본', len(lk), '다른 것', int(lk['diff'].sum()), lk[lk['diff']].merge(out[['id','main','headline']], on='id').values.tolist())
out['메인 프레임'] = out.main.map(CODE); out['서브 프레임'] = out['sub'].map(CODE).fillna('')
print(out['메인 프레임'].value_counts().to_dict(), '서브', (out['서브 프레임'] != '').sum())
print(out['라벨 방식'].value_counts().to_dict())
out.rename(columns={'me': '메인 근거', 'se': '서브 근거'})[['id', '메인 프레임', '메인 근거', '서브 프레임', '서브 근거', '라벨 방식']].to_csv('labeled_w7.csv', index=False, encoding='utf-8-sig')
