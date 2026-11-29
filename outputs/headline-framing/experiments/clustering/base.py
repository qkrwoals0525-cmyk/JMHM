import sys, pickle, pandas as pd
sys.path.insert(0, 'scripts')
from cluster import load
RAW = '../../data/headline-framing/raw/NewsResult_'
W = {'W1': '20261007-20261013', 'W2': '20261014-20261020', 'W3': '20261021-20261027', 'W4': '20261028-20261104'}
gold = pd.read_csv('silver_4w/labels_silver_4w.csv', encoding='utf-8-sig', dtype={'news_id': str})
data = {}
for w, f in W.items():
    df = load(RAW + f + '.xlsx')
    g = gold[gold.week == w].set_index('news_id').event_id
    df['gold'] = df['뉴스 식별자'].map(g)
    print(w, len(df), 'gold', df.gold.notna().sum(), '/', (gold.week == w).sum())
    data[w] = df
pickle.dump(data, open('/tmp/weeks.pkl', 'wb'))
