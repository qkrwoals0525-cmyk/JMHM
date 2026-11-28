"""코드북 v4를 코드 규칙으로 옮긴 1차 라벨러.
- 사건별로 제목 절반 이상에 나오는 낱말은 기본 사실로 지운다 (H-02)
- 비난 사건(H-01)은 따옴표 안을 기본 사실로 본다
- 남은 부분에서 단서 표현 사전으로 프레임을 찾는다
- 확실한 것만 auto, 나머지는 claude(사람이 볼 것)로 넘긴다
"""
import re, collections, pandas as pd

FR = ['사실 전달','갈등','원인·책임','부정 결과·우려','긍정 성과','대응·조치','기타']
CUES = {  # 코드북 v4 단서 + 흔한 뉴스 표현 (silver 라벨을 보지 않고 미리 적은 사전)
 '갈등': ['강행','반발','퇴장','대치','막말','초강수','맞불','항의성','무력 대응','무력 시위','충돌','격돌','공방','설전','공세','비판','규탄','저지','파행','갈라','내분','균열','발끈','맹폭','성토','직격','작심','정면 돌파','불복','유감','사퇴하라','책임져','사과하라','파열음','신경전','진실공방','강경 대응','강경 조치','강경대응','조롱','보복','정치보복','망신','참사','폭거','처음 듣','이해할 수 없'],
 '원인·책임': ['탓','때문','영향','여파','후폭풍','반영','틈타','직후','책임 규명','책임','배경','훈풍','충격에','우려에','불안에','호재에','열풍에','날개','경고성'],
 '부정 결과·우려': ['급락','폭락','뜀박질','들썩','토해','뱉어','뒤늦게','결국','절망','비상','주의보','우려','위기','차질','타격','손실','적자','피해','파장','무산','제동','또다시','이번에도','도피','도주','야반도주','아프다','서글','답답','안타깝','쓰라린','빠듯','흔들','멈추나','무더기','줄줄이','위험','부작용','졸속','못 하겠','못해','헛웃음','털렸'],
 '긍정 성과': ['신기록','역대 최대','사상 최대','분기 최대','최대 실적','최고 실적','최고기록','사상 첫','사상 최초','첫 100조','최초 100조','첫 9','돌파','껑충','회복','다행','대란 피했','주춤','완판','잭팟','훨훨','눈앞','눈 앞','둔화','시대 열','새 역사','신기원','전인미답','꿈의','쾌거','호조','흑자','날았다','감사'],
 '대응·조치': ['막는다','막기','예방','형사고발','형사처벌','응시정지','응시 제한','응시제한','사과','긴밀 협의','대책','수습','보상','역학조사','수사 의뢰','수사 착수','철퇴','촉구','지킨다','떼일 걱정','체불 못','못 떼'],
}
IGNORE = ['상고','항소']                      # H-08 절차
EDITORIAL_ASK = re.compile(r'(해야|돼야|되길|없도록|하길|해달라|지켜나가길|안 돼|안돼|말아야)')
PREFIX = re.compile(r'^\s*(\[[^\]]*\]\s*)+')
QUOTE = re.compile(r'[“"‘\'][^”"’\']{1,60}[”"’\']')
TOK = re.compile(r'[가-힣A-Za-z0-9%.]+')
JOSA = re.compile(r'(은|는|이|가|을|를|에|에서|의|로|으로|도|만|과|와|까지)$')


def toks(t):
    return [JOSA.sub('', w) for w in TOK.findall(t)]


def find_cues(text):
    hit = collections.OrderedDict()
    for f, ws in CUES.items():
        for w in ws:
            i = text.find(w)
            if i >= 0:
                hit.setdefault(f, []).append((i, w))
    return hit


def label(df, quoted_auto=False, share=0.5):
    out = []
    for ev, g in df.groupby('event', sort=False):
        n = len(g)
        heads = [PREFIX.sub('', t) for t in g.headline]
        cnt = collections.Counter(w for t in heads for w in set(toks(t)))
        common = {w for w, c in cnt.items() if c >= n * share and len(w) >= 2}
        bf = set(toks(g.basefact.iloc[0]))
        # H-01·H-02 근사: 그 사건 제목 절반 이상에 나오는 단서 표현은 그 사건에선 기본 사실
        ccount = collections.Counter(w for t in heads for f, v in find_cues(' ' + t + ' ').items() for _, w in v)
        bf_cues = {w for w, c in ccount.items() if c >= n * share}
        for r, t in zip(g.itertuples(), heads):
            raw = r.headline
            editorial = '사설]' in raw
            rest = ' '.join(w for w in TOK.findall(t) if JOSA.sub('', w) not in common | bf)
            rest_full = ' ' + rest + ' '
            for w in IGNORE: rest_full = rest_full.replace(w, ' ')
            hits = {}
            for f, v in find_cues(rest_full).items():
                v = [(i, w) for i, w in v if w not in bf_cues]
                if v: hits[f] = v
            for f in list(hits):
                for i, w in hits[f]:
                    if rest_full[i + len(w):i + len(w) + 1] == '에' and f != '원인·책임':
                        hits.setdefault('원인·책임', []).append((i, w + '에'))
            quotes = ''.join(QUOTE.findall(t))
            quoted = bool(quotes)
            if not hits:
                if editorial and EDITORIAL_ASK.search(t):
                    lab, conf = '기타', 'auto'
                else:
                    lab, conf = '사실 전달', 'auto' if (quoted_auto or not quoted) else 'claude'
            else:
                frames = list(hits)
                first = min(frames, key=lambda f: min(i for i, _ in hits[f]))
                lab = first
                in_quote = all(w.rstrip('에') in quotes for _, w in hits[first])
                conf = 'auto' if len(frames) == 1 and not in_quote else 'claude'
            out.append(dict(hid=r.hid, rule=lab, conf=conf, bf_cues=','.join(sorted(bf_cues)),
                            cues='; '.join(f"{f}:{','.join(w for _, w in v)}" for f, v in hits.items())))
    return pd.DataFrame(out)
