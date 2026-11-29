"""언론사 12곳 × 메인 프레임 (분포 기술). 사건 안에서 언론사 라벨을 섞는 순열 검정.
언론사마다 다룬 사건 구성이 달라서, 사건 효과를 뺀 '사건 대비 평가 비율'도 낸다:
같은 사건 다른 언론사들의 평균보다 평가(사실 전달 아님)를 얼마나 더/덜 붙였나."""
import numpy as np, pandas as pd
from scipy.stats import chi2_contingency
FR = ['사실 전달', '갈등', '원인·책임', '부정 결과·우려', '긍정 성과', '대응·조치', '기타']
d = pd.read_csv('silver_4w/labels_silver_4w.csv', encoding='utf-8-sig')
def cramer(a, b):
    t = pd.crosstab(a, b); chi2 = chi2_contingency(t)[0]; return np.sqrt(chi2 / (t.values.sum() * (min(t.shape) - 1)))
obs = cramer(d.outlet, d['메인 프레임']); rng = np.random.default_rng(0); grp = list(d.groupby('event_id').indices.values()); o = d.outlet.values; f = d['메인 프레임'].values; cnt = 0; B = 2000
for _ in range(B):
    s = o.copy()
    for ix in grp: s[ix] = rng.permutation(s[ix])
    cnt += cramer(s, f) >= obs
print(f'언론사 12곳 × 프레임: Cramér V {obs:.3f}, 사건 안 순열 p {(cnt+1)/(B+1):.4f}')
tab = (pd.crosstab(d.outlet, d['메인 프레임'], normalize='index').reindex(columns=FR, fill_value=0) * 100).round(1)
tab.insert(0, 'n', d.outlet.value_counts()); tab.insert(1, '유형', d.groupby('outlet').outlet_type.first())
d['평가'] = (d['메인 프레임'] != '사실 전달').astype(float)
d['사건평균'] = d.groupby('event_id')['평가'].transform('mean')
adj = (d['평가'] - d['사건평균']).groupby(d.outlet).mean() * 100
# 언론사별 부트스트랩(사건 단위) 95% 구간
ev = d.event_id.unique(); bs = []
for b in range(1000):
    pick = rng.choice(ev, len(ev)); dd = pd.concat([d[d.event_id == e] for e in pick[:0]]) if False else None
    w = pd.Series(pick).value_counts()
    m = d[d.event_id.isin(w.index)].copy(); m['w'] = m.event_id.map(w)
    bs.append(((m['평가'] - m['사건평균']) * m['w']).groupby(m.outlet).sum() / m['w'].groupby(m.outlet).sum() * 100)
bs = pd.DataFrame(bs)
tab['사건 대비 평가(%p)'] = adj.round(1); tab['95% 구간'] = [f'{bs[c].quantile(.025):.1f} ~ {bs[c].quantile(.975):.1f}' for c in tab.index]
tab = tab.sort_values('사건 대비 평가(%p)')
print(tab.to_string()); tab.to_csv('experiments/analysis/outlet_result.csv', encoding='utf-8-sig')
