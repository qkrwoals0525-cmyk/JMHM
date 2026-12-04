"""Claude가 읽기 전에 '사실 전달'이 확실한 제목을 걸러낸다 (D-005).

사용법:
    python prefilter.py headlines.csv basefacts.csv [--train 라벨있는.csv ...] [--out prefilter.csv]

- headlines.csv: id, 일자, 언론사, 유형, 제목, 사건
- basefacts.csv: 사건, 기본 사실
- --train: 이미 라벨이 붙은 CSV (열: 제목, 사건 또는 event, 메인 프레임). 주면 모델 걸러내기도 씀
  `라벨 방식` 열이 있으면 'Claude'인 줄(Claude가 직접 읽은 라벨, 표본검사 포함)만 학습에 쓴다.
  걸러냄·유사 제목 줄은 모델이 붙인 답이라 다시 학습하면 틀린 게 굳는다.
걸러내는 기준 (셋 중 하나):
  1. 남는 말: 사건 제목 절반 이상에 나오는 낱말과 기본 사실 낱말을 지우고 남는 낱말이 2개 이하, 단서 표현·물음표·[사설] 없음
  2. 모델: TF-IDF + 로지스틱 회귀가 본 '사실 전달' 확률 0.97 이상, 단서 표현 없음
  3. 유사 제목: 같은 사건 안에서 앞 제목과 거의 같음(유사도 0.85 이상) → 그 제목 라벨을 따라감
출력 prefilter.csv: id, 처리(claude/걸러냄/유사), 이유, 따라갈 id, 표본검사(Y/N)
"""
import argparse, collections, re
import numpy as np, pandas as pd

PREFIX = re.compile(r'^\s*(\[[^\]]*\]\s*)+')
TOK = re.compile(r'[가-힣A-Za-z0-9%.]+')
JOSA = re.compile(r'(은|는|이|가|을|를|에|에서|의|로|으로|도|만|과|와|까지)$')
QUOTE = re.compile(r'[“"‘\'][^”"’\']{1,60}[”"’\']')
CUES = ['강행','반발','퇴장','대치','막말','초강수','맞불','항의성','무력 대응','무력 시위','충돌','격돌','공방','설전','공세','비판','규탄','저지','파행','갈라','내분','균열','발끈','맹폭','성토','직격','작심','불복','유감','사퇴하라','책임져','사과하라','파열음','신경전','진실공방','강경 대응','조롱','보복','망신','참사','폭거',
        '탓','때문','영향','여파','후폭풍','반영','틈타','직후','책임','배경','훈풍','충격에','우려에','불안에','호재에','열풍에','날개','경고성',
        '급락','폭락','뜀박질','들썩','토해','뱉어','뒤늦게','결국','절망','비상','주의보','우려','위기','차질','타격','손실','피해','파장','무산','제동','또다시','이번에도','도피','도주','아프다','서글','답답','안타깝','쓰라린','빠듯','흔들','멈추나','무더기','줄줄이','위험','부작용','졸속','못 하겠','못해','헛웃음','털렸',
        '신기록','역대 최대','사상 최대','최대 실적','최고 실적','사상 첫','껑충','회복','다행','피했','주춤','완판','잭팟','훨훨','시대 열','새 역사','신기원','꿈의','쾌거','호조','눈앞','눈 앞','둔화',
        '막는다','예방','형사고발','형사처벌','응시정지','응시 제한','사과','대책','수습','보상','역학조사','수사 의뢰','수사 착수','철퇴','촉구','지킨다']


def toks(t):
    return [JOSA.sub('', w) for w in TOK.findall(t)]


def add_rest(df, ev_col, title_col, bf=None):
    rest, nrest = {}, {}
    for ev, g in df.groupby(ev_col, sort=False):
        heads = [PREFIX.sub('', str(t)) for t in g[title_col]]
        cnt = collections.Counter(w for t in heads for w in set(toks(t)))
        common = {w for w, c in cnt.items() if c >= len(g) / 2 and len(w) >= 2}
        common |= set(toks(bf.get(ev, ''))) if bf else set()
        for i, t in zip(g.index, heads):
            rw = [w for w in TOK.findall(t) if JOSA.sub('', w) not in common]
            rest[i] = ' '.join(rw); nrest[i] = len(rw)
    df['rest'] = pd.Series(rest); df['nrest'] = pd.Series(nrest)
    df['cue'] = df['rest'].map(lambda s: int(any(c in ' ' + s + ' ' for c in CUES)))
    df['q'] = df[title_col].astype(str).str.contains(r'\?').astype(int)
    df['quote'] = df[title_col].astype(str).str.contains(QUOTE.pattern).astype(int)
    df['ed'] = df[title_col].astype(str).str.contains('사설').astype(int)
    return df


def load_train(paths):
    """라벨 있는 CSV들을 읽어 학습용으로 정리한다. Claude가 직접 읽은 줄만 남긴다."""
    tr = pd.concat([pd.read_csv(p, encoding='utf-8-sig') for p in paths], ignore_index=True)
    tr = tr.rename(columns={'event': '사건', 'headline': '제목'})
    tr = tr[tr['메인 프레임'].notna() & (tr['메인 프레임'] != '검증 중')]
    if '라벨 방식' in tr.columns:
        tr = tr[tr['라벨 방식'].fillna('Claude') == 'Claude']
    return tr.reset_index(drop=True)


def fit_model(tr):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from scipy.sparse import hstack, csr_matrix
    tr = add_rest(tr.copy(), '사건', '제목')
    v1 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2, sublinear_tf=True).fit(tr.rest)
    v2 = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3), min_df=2, sublinear_tf=True).fit(tr['제목'])
    X = lambda z: hstack([v1.transform(z.rest), v2.transform(z['제목']), csr_matrix(np.c_[z.nrest.clip(0, 10) / 10, z.quote, z.q, z.cue])]).tocsr()
    m = LogisticRegression(C=4, max_iter=2000, class_weight='balanced').fit(X(tr), (tr['메인 프레임'] == '사실 전달').astype(int))
    return lambda z: m.predict_proba(X(z))[:, 1]


def prefilter(df, bf, model=None, sample=0.1, th=0.97, sim=0.85):
    """df(id, 사건, 제목)에 처리·이유·따라갈 id·표본검사 열을 붙여 돌려준다."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    df = add_rest(df.copy(), '사건', '제목', bf)
    df['처리'], df['이유'], df['따라갈 id'] = 'claude', '', ''
    rule = (df.nrest <= 2) & (df.cue == 0) & (df.q == 0) & (df.ed == 0)
    df.loc[rule, ['처리', '이유']] = ['걸러냄', '남는 말 2개 이하']
    if model is not None:
        df['p'] = model(df)
        mod = (df['처리'] == 'claude') & (df.p >= th) & (df.cue == 0)
        df.loc[mod, ['처리', '이유']] = ['걸러냄', f'모델 확률 {th} 이상']
    # 유사 제목: 같은 사건 안에서 Claude가 읽을 앞 제목과 거의 같으면 그 라벨을 따라감
    norm = df['제목'].map(lambda t: PREFIX.sub('', str(t)))
    v = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3)).fit(norm)
    for ev, g in df.groupby('사건', sort=False):
        idx = g.index.values; S = cosine_similarity(v.transform(norm[idx]))
        for k in range(1, len(idx)):
            i = idx[k]
            if df.at[i, '처리'] != 'claude': continue
            prev = [j for j in range(k) if df.at[idx[j], '처리'] == 'claude']
            if not prev: continue
            j = max(prev, key=lambda j: S[k, j])
            if S[k, j] >= sim:
                df.loc[i, ['처리', '이유', '따라갈 id']] = ['유사', f'유사도 {S[k, j]:.2f}', df.at[idx[j], 'id']]
    # 표본 검사: 걸러낸·유사 제목의 10%(최소 10건)는 Claude가 그래도 읽음
    pool = df[df['처리'] != 'claude']
    n = min(len(pool), max(10, int(round(len(pool) * sample)))) if sample else 0
    df['표본검사'] = 'N'
    if n: df.loc[pool.sample(n, random_state=0).index, '표본검사'] = 'Y'
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('headlines'); ap.add_argument('basefacts')
    ap.add_argument('--train', nargs='*', default=[]); ap.add_argument('--out', default='prefilter.csv')
    ap.add_argument('--sample', type=float, default=0.1)
    a = ap.parse_args()
    df = pd.read_csv(a.headlines, encoding='utf-8-sig')
    bf = dict(pd.read_csv(a.basefacts, encoding='utf-8-sig')[['사건', '기본 사실']].values)
    model = None
    if a.train:
        tr = load_train(a.train)
        print(f'학습 {len(tr)}건 (Claude가 직접 읽은 라벨만)')
        model = fit_model(tr)
    df = prefilter(df, bf, model, a.sample)
    df[['id', '처리', '이유', '따라갈 id', '표본검사']].to_csv(a.out, index=False, encoding='utf-8-sig')
    c = df['처리'].value_counts(); n = (df['표본검사'] == 'Y').sum()
    print(f"전체 {len(df)}건 | Claude가 읽음 {c.get('claude', 0)} | 걸러냄 {c.get('걸러냄', 0)} | 유사 제목 {c.get('유사', 0)} | 표본검사 {n}")


if __name__ == '__main__':
    main()
