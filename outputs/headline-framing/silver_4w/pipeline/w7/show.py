import sys, pandas as pd
d = pd.read_csv('headlines.csv', encoding='utf-8-sig'); p = pd.read_csv('prefilter.csv', encoding='utf-8-sig')
bf = dict(pd.read_csv('basefacts.csv', encoding='utf-8-sig').values)
d = d.merge(p, on='id'); d = d[(d['처리'] == 'claude') | (d['표본검사'] == 'Y')]
evs = list(dict.fromkeys(d['사건']))
lo, hi = int(sys.argv[1]), int(sys.argv[2])
for ev in evs[lo:hi]:
    g = d[d['사건'] == ev]; print('##', bf[ev], f'({len(g)})')
    for r in g.itertuples(): print(r.id[3:], r.제목)
