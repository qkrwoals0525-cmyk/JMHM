"""언론사 유형(종합일간지·경제지·방송) × 메인 프레임 분석 (Claude silver v4, 4주 3,357건).
같은 사건 안의 제목끼리는 독립이 아니므로, 사건 안에서 유형 라벨을 섞는 순열 검정으로 p값을 낸다.
특정 언론사를 평가하지 않고 분포만 기술한다."""
import numpy as np, pandas as pd
from scipy.stats import chi2_contingency
FR = ['사실 전달', '갈등', '원인·책임', '부정 결과·우려', '긍정 성과', '대응·조치', '기타']
d = pd.read_csv('silver_4w/labels_silver_4w.csv', encoding='utf-8-sig')
def cramer(t):
    chi2 = chi2_contingency(t)[0]; n = t.values.sum(); return np.sqrt(chi2 / (n * (min(t.shape) - 1)))
def table(df): return pd.crosstab(df.outlet_type, df['메인 프레임']).reindex(columns=FR, fill_value=0)
def perm(df, B=2000, seed=0):
    rng = np.random.default_rng(seed); obs = cramer(table(df)); grp = df.groupby('event_id').indices; cnt = 0
    ot = df.outlet_type.values.copy(); fr = df['메인 프레임'].values
    for _ in range(B):
        s = ot.copy()
        for ix in grp.values(): s[ix] = rng.permutation(s[ix])
        cnt += cramer(pd.crosstab(s, fr)) >= obs
    return obs, (cnt + 1) / (B + 1)
out = []
t = table(d); chi2, p, dof, _ = chi2_contingency(t)
v, pp = perm(d)
print('전체 n', len(d), '| χ²', round(chi2, 1), 'df', dof, 'p', f'{p:.2g}', '| Cramér V', round(v, 3), '| 사건 안 순열 p', round(pp, 4))
print((pd.crosstab(d.outlet_type, d['메인 프레임'], normalize='index').reindex(columns=FR, fill_value=0) * 100).round(1).to_string())
out.append(dict(범위='전체', n=len(d), V=round(v, 3), 순열p=round(pp, 4)))
for w, g in d.groupby('week'):
    v, pp = perm(g, 1000); out.append(dict(범위=w, n=len(g), V=round(v, 3), 순열p=round(pp, 4)))
# Claude가 직접 읽은 제목만 (걸러내기 영향 확인)
c = d[d['라벨 방식'] == 'Claude']; v, pp = perm(c, 1000); out.append(dict(범위='Claude가 읽은 제목만', n=len(c), V=round(v, 3), 순열p=round(pp, 4)))
# 프레임별: 사실 전달 vs 나머지 (평가가 붙은 비율)
d['평가'] = (d['메인 프레임'] != '사실 전달').astype(int)
print('\n평가가 붙은 제목 비율(유형별):', (d.groupby('outlet_type')['평가'].mean() * 100).round(1).to_dict())
r = pd.DataFrame(out); print(r.to_string(index=False)); r.to_csv('experiments/analysis/outlet_type_result.csv', index=False, encoding='utf-8-sig')
# 사건별로 유형 사이 차이가 큰 사건 (12곳 이상 보도, 사실 전달 비율 차이)
ev = d.groupby(['event_id', 'event', 'outlet_type'])['평가'].mean().unstack()
ev['차이(최대-최소)'] = ev.max(axis=1) - ev.min(axis=1)
n = d.groupby('event_id').size().rename('n'); ev = ev.join(n, on='event_id')
top = ev[ev.n >= 25].sort_values('차이(최대-최소)', ascending=False).head(10)
print('\n유형 사이 평가 비율 차이가 큰 사건 (25건 이상):'); print((top * [100, 100, 100, 100, 1] if False else top).round(2).to_string())
top.to_csv('experiments/analysis/events_gap_top10.csv', encoding='utf-8-sig')
