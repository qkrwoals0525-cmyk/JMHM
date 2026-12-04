import pandas as pd
CODE = {'F': '사실 전달', 'C': '갈등', 'R': '원인·책임', 'N': '부정 결과·우려', 'P': '긍정 성과', 'A': '대응·조치', 'O': '기타', 'X': '제외'}
lab = {}
for fn in ['lab1.txt', 'lab2.txt']:
    for line in open(fn, encoding='utf-8'):
        p = (line.rstrip('\n').split('|') + ['', '', '', ''])[:5]
        if p[0]:
            lab['W6-' + p[0]] = [CODE[p[1]], p[2].strip(), CODE.get(p[3], ''), p[4].strip()]
h = pd.read_csv('headlines_full.csv', encoding='utf-8-sig')
pf = pd.read_csv('prefilter.csv', encoding='utf-8-sig').set_index('id')
toread = set(pd.read_csv('toread.csv')['id'])
miss = toread - set(lab); assert not miss, miss
rows, leak = [], []
for r in h.itertuples():
    p = pf.loc[r.id]
    if p['처리'] == 'claude' or p['표본검사'] == 'Y':
        m, me, s, se = lab[r.id]; how = 'Claude'
        if p['처리'] != 'claude':
            leak.append((r.id, p['처리'], m))
    elif p['처리'] == '걸러냄':
        m, me, s, se = '사실 전달', '', '', ''; how = '걸러냄'
    else:
        f = p['따라갈 id']
        m, me, s, se = lab[f] if f in lab else (None, None, None, None)
        how = '유사 제목'
    rows.append([r.id, m, me, s, se, how])
o = pd.DataFrame(rows, columns=['id', '메인 프레임', '메인 근거', '서브 프레임', '서브 근거', '라벨 방식'])
# 유사 제목이 걸러냄 제목을 따라갈 때
for i, r in o.iterrows():
    if r['메인 프레임'] is None:
        f = pf.loc[r['id'], '따라갈 id']; src = o[o.id == f].iloc[0]
        o.loc[i, ['메인 프레임', '메인 근거', '서브 프레임', '서브 근거']] = src[['메인 프레임', '메인 근거', '서브 프레임', '서브 근거']].values
out = h.merge(o, on='id')
bad = [(i, e) for i, t, a, b in out[['id', '제목', '메인 근거', '서브 근거']].fillna('').values for e in (a + '/' + b).split('/') if e.strip() and e.strip() not in t]
print('근거 문제', bad)
lk = pd.DataFrame(leak, columns=['id', 'how', 'main'])
lk['diff'] = lk['main'] != '사실 전달'
lk = lk[lk['main'] != '제외']
print('표본', len(lk), '다름', lk['diff'].sum(), lk[lk['diff']].values.tolist())
ex = out[out['메인 프레임'] == '제외']
print('제외', ex.groupby('사건').size().to_dict())
out = out[out['메인 프레임'] != '제외']
print(out.groupby('사건')['언론사'].nunique().sort_values().head(4).to_dict())
out.to_csv('labeled.csv', index=False, encoding='utf-8-sig')
print(len(out), out['메인 프레임'].value_counts().to_dict(), out['라벨 방식'].value_counts().to_dict(), (out['서브 프레임'] != '').sum())
