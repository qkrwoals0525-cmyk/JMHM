import sys, copy, pandas as pd
sys.path.insert(0, '.')
import rule_labeler as RL
from sklearn.metrics import cohen_kappa_score
d = pd.read_pickle('../headlines_all.pkl'); L = pd.read_pickle('../labeled.pkl')
base = copy.deepcopy(RL.CUES)
def learn(train):
    cues = copy.deepcopy(base)
    for r in train.itertuples():
        for f, ev in [(r.main, r.main_ev), (r.sub, r.sub_ev)]:
            if f in cues and ev:
                for p in ev.split('/'):
                    p = p.strip().strip('“”"‘’\' ')
                    if 2 <= len(p) <= 12 and p not in cues[f]: cues[f].append(p)
    return cues
res = []
for tr, te in [('W1', 'W4'), ('W4', 'W1')]:
    for mode, cues in [('코드북 사전만', base), (f'{tr} 근거로 사전 보강', learn(L[L.week == tr]))]:
        RL.CUES = cues
        for qa in [False, True]:
            x = d[d.hid.isin(L[L.week == te].hid)]
            r = RL.label(x, quoted_auto=qa).merge(L[['hid', 'main']], on='hid')
            a = r[r.conf == 'auto']; af = a[a.rule == '사실 전달']
            res.append(dict(테스트주=te, 사전=mode, 따옴표자동=qa, 자동비율=f"{len(a)/len(r):.0%}", 자동일치=f"{(a.rule==a.main).mean():.1%}",
                            자동kappa=round(cohen_kappa_score(a.main, a.rule), 2), 사실전달새는비율=f"{(af.main!='사실 전달').mean():.1%}",
                            전체를규칙만으로=f"{(r.rule==r.main).mean():.1%}"))
RL.CUES = base
print(pd.DataFrame(res).to_string(index=False))
