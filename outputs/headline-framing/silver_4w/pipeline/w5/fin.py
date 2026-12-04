import pandas as pd, json
FR = ['사실 전달','갈등','원인·책임','부정 결과·우려','긍정 성과','대응·조치','기타']
h = pd.read_csv('headlines.csv', encoding='utf-8-sig'); p = pd.read_csv('prefilter.csv', encoding='utf-8-sig')
lab = pd.DataFrame([json.loads(l) for l in open('labels.jsonl', encoding='utf-8')]).drop_duplicates('id', keep='last')
d = h.merge(p, on='id').merge(lab, on='id', how='left')
for c in ['메인 근거','서브 프레임','서브 근거']: d[c] = d[c].fillna('')
samp = d[d['표본검사'] == 'Y']
leak = samp[(samp['처리'] == '걸러냄') & (samp['메인 프레임'] != '사실 전달')]
print('표본', len(samp), '새는 것', len(leak), leak[['id','제목','메인 프레임']].values.tolist())
d['라벨 방식'] = 'Claude'
m = (d['처리'] == '걸러냄') & (d['표본검사'] != 'Y') & ~d['id'].isin(lab['id'])
d.loc[m, ['메인 프레임','메인 근거','서브 프레임','서브 근거']] = ['사실 전달','','','']; d.loc[m, '라벨 방식'] = '걸러냄'
idx = d.set_index('id')
for i in d.index[(d['처리'] == '유사') & (d['표본검사'] != 'Y') & ~d['id'].isin(lab['id'])]:
    src = int(d.at[i, '따라갈 id'])
    for c in ['메인 프레임','메인 근거','서브 프레임','서브 근거']: d.at[i, c] = idx.at[src, c] if c in idx else ''
    d.at[i, '라벨 방식'] = '유사 제목'
# 유사 제목 원본 라벨 다시 반영
idx = d.set_index('id')
for i in d.index[d['라벨 방식'] == '유사 제목']:
    src = int(d.at[i, '따라갈 id'])
    for c in ['메인 프레임','메인 근거','서브 프레임','서브 근거']: d.at[i, c] = idx.at[src, c]
assert d['메인 프레임'].notna().all()
ex = d[d['메인 프레임'] == '제외']; d = d[d['메인 프레임'] != '제외'].copy()
print('제외', len(ex), ex.groupby('사건').size().to_dict())
pr = []
for _, r in d.iterrows():
    m_, s = r['메인 프레임'], r['서브 프레임']
    if m_ not in FR: pr.append((r.id, 'main')); continue
    if s and (s not in FR or s == m_): pr.append((r.id, 'sub'))
    if m_ == '사실 전달' and (r['메인 근거'] or s): pr.append((r.id, 'F+ev'))
    if m_ not in ('사실 전달','기타') and not r['메인 근거']: pr.append((r.id, 'noev'))
    for x in [y.strip() for y in (r['메인 근거'] + '/' + r['서브 근거']).split('/') if y.strip()]:
        if x not in r['제목']: pr.append((r.id, x))
print('문제', pr)
print('서브 비율', f"{(d['서브 프레임'] != '').mean():.1%}")
print(d.groupby('사건').언론사.nunique().sort_values().head(3).to_dict())
d.to_csv('labeled_full.csv', index=False, encoding='utf-8-sig')
ex.to_csv('excluded.csv', index=False, encoding='utf-8-sig')
print(d['메인 프레임'].value_counts().to_dict()); print(d['라벨 방식'].value_counts().to_dict()); print(len(d))
