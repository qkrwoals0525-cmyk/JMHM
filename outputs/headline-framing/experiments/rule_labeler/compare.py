import sys, pandas as pd
sys.path.insert(0, '.')
from rule_labeler import label
d = pd.read_pickle('../headlines_all.pkl'); lab = pd.read_pickle('../labeled.pkl')[['hid', 'main']]
x = d[d.hid.isin(lab.hid)]
for qa in [False, True]:
    r = label(x, quoted_auto=qa).merge(lab, on='hid'); a = r[r.conf == 'auto']; af = a[a.rule == '사실 전달']; ao = a[a.rule != '사실 전달']
    print(f"따옴표 제목 자동={qa}: 자동 {len(a)/len(r):.0%} | 자동 일치 {(a.rule==a.main).mean():.1%} | 자동 사실전달 {len(af)}건 중 새는 것 {(af.main!='사실 전달').mean():.1%} | 자동 프레임 {len(ao)}건 일치 {(ao.rule==ao.main).mean():.1%}")
    r.to_pickle(f'rule_out_{int(qa)}.pkl')
