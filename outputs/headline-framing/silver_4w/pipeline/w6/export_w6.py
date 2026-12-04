"""W6 결과를 silver_4w 파일들에 행으로 더한다 (같은 열 구성)."""
import pandas as pd

S = '/home/claude/jmhm/outputs/headline-framing/silver_4w/'
W = '/home/claude/w6/'
lab = pd.read_csv(W + 'labeled.csv', encoding='utf-8-sig', dtype=str).fillna('')
bf = dict(pd.read_csv(W + 'basefacts.csv', encoding='utf-8-sig').values)

# 1) 라벨
old = pd.read_csv(S + 'labels_silver_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
assert not (old['week'] == 'W6').any(), '이미 W6 행이 있음'
new = pd.DataFrame({
    'hid': lab['id'], 'news_id': lab['news_id'], 'week': 'W6', 'event_id': lab['event_id'], 'event': lab['사건'],
    'date': lab['일자'], 'outlet': lab['언론사'], 'outlet_type': lab['유형'], 'headline': lab['제목'],
    '메인 프레임': lab['메인 프레임'], '메인 근거': lab['메인 근거'], '서브 프레임': lab['서브 프레임'],
    '서브 근거': lab['서브 근거'], '라벨 출처': 'silver v4', '라벨 방식': lab['라벨 방식'], 'v3 메인 프레임': ''})
assert list(new.columns) == list(old.columns)
pd.concat([old, new]).to_csv(S + 'labels_silver_4w.csv', index=False, encoding='utf-8-sig')

# 2) 사건
cand = pd.read_csv(W + 'W6_candidates.csv', encoding='utf-8-sig', dtype=str)
full = pd.read_csv(W + 'headlines_full.csv', encoding='utf-8-sig', dtype=str)
cmap = dict(zip(full['사건'], full['id']))  # 사건 → 아무 제목 (묶음 번호 찾기용)
art = pd.read_csv(W + 'W6_articles.csv', encoding='utf-8-sig', dtype=str, usecols=['뉴스 식별자', 'c'])
cid = dict(zip(art['뉴스 식별자'], art['c']))
kw = dict(zip(cand['c'], cand['키워드']))
ev = []
for (eid, name), g in lab.groupby(['event_id', '사건']):
    c = cid.get(full.loc[full['사건'] == name, 'news_id'].iloc[0])
    ev.append(dict(event_id=eid, week='W6', event=name, **{'기본 사실': bf[name]}, keywords=kw.get(c, ''),
                   headlines=len(g), outlets=g['언론사'].nunique(), start=g['일자'].min(), end=g['일자'].max()))
eo = pd.read_csv(S + 'events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
en = pd.DataFrame(ev)[list(eo.columns)]
pd.concat([eo, en]).to_csv(S + 'events_4w.csv', index=False, encoding='utf-8-sig')

# 3) 뺀 사건
xo = pd.read_csv(S + 'excluded_events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
xn = pd.read_csv(W + 'excluded.csv', encoding='utf-8-sig', dtype=str)
pd.concat([xo, xn[list(xo.columns)]]).to_csv(S + 'excluded_events_4w.csv', index=False, encoding='utf-8-sig')

# 4) 애매 사례 (코드북은 고치지 않음, D-008)
AMB = [
    ('W6-0021', '"충격"을 평가어로 봐 부정으로 둠. 자극적 수식이라 사실 전달과 애매'),
    ('W6-0029', '피의자가 출석하며 한 사과를 당사자 발언(추가 규칙 7)으로 봐 사실 전달. 같은 꼴 제목 20여 건. 대응·조치(사과)와 애매'),
    ('W6-0093', '"외교전"을 갈등으로 둠. 다자회의 일반 표현이라 사실 전달과 애매'),
    ('W6-0092', 'APEC 개막·미중러 회담만 다룬 제목은 대통령 순방과 다른 사건으로 보고 제외 (6건)'),
    ('W6-0143', '청와대 유감 표명 "40분 만에" 감찰 지시 → 배경으로 보고 원인·책임. 걸린 시간만 말하는 표현(사실 전달)과 애매'),
    ('W6-0139', '"이번엔"(또 다른 발언)을 깎아내림으로 보고 부정. 약한 단서라 사실 전달과 애매 (0149도 같음)'),
    ('W6-0156', '감찰 대상의 해명("잘못 말해")을 수습으로 보고 대응·조치. 대상의 반응이라 부정과도 애매'),
    ('W6-0193', '"무죄 가른 \'윤석열 통화\'"는 판결 이유라 기본 사실로 봐 사실 전달. "가른"을 원인 연결어로 보면 원인·책임'),
    ('W6-0236', '"\'석방 논란\' 한덕수"는 사람을 꾸미는 말인데 남는 표현이라 부정. 원인 연결어가 있는 0248·0270은 원인·책임'),
    ('W6-0328', '"후폭풍"은 코드북 표에서 원인·책임 단서라 그대로 둠. 뜻은 결과(부정)에 가까움 (W6-0527 고경표 "방송가에도 후폭풍"도 같음)'),
    ('W6-0331', '여당의 지지 반응("진실 밝히는 출발점")을 긍정 성과로 둠. 제3자 반응이지만 갈등은 아님 (0332, 개헌 0492·0510 "환영"도 같음)'),
    ('W6-0396', '"\'40억 로또\' 반포 아파트 몰수되나"는 답 없는 질문으로 사실 전달. "날아가나/날리나"(손실 평가어)는 부정으로 둠'),
    ('W6-0294', '트럼프 "\'깜짝 회동\' 띄우기"는 사실 전달, 0305 "또 깜짝카드 띄웠다"는 "또"가 있어 부정. 경계가 애매'),
    ('W6-0437', '"궁지 몰린 트럼프 \'마지막 승부수\'"를 동기 해석(배경)으로 보고 원인·책임. 부정과 애매'),
    ('W6-0573', 'IMF "대폭 상향"의 "대폭"을 평가어로 봐 긍정 성과. 수치 설명이라 사실 전달과 애매'),
    ('W6-0620', '흑색 연필 규정 변경에 따른 주가 폭등은 후속 반응으로 보고 원인·책임(변경되자). 다른 사건(종목 기사)으로 제외할 수도 있음'),
    ('W6-0594', '"\'이자 장사\' 의혹"은 혐의 이름으로 보고 사실 전달. 깎아내림(부정)과 애매'),
    ('W6-0520', '"사고 내자 환경미화원 뒤쫓았다"는 누가 쫓았는지 제목만으로 불분명해 사실 전달'),
]
L = lab.set_index('id')
H = full.set_index('id')
rows = []
for hid, why in AMB:
    if hid in L.index:
        r = L.loc[hid]; m, s = r['메인 프레임'], r['서브 프레임']
    else:
        r = H.loc[hid]; m, s = '제외', ''
    rows.append(dict(hid=hid, week='W6', event_id=r['event_id'], event=r['사건'], headline=r['제목'],
                     **{'이렇게 둠(메인)': m, '서브': s, '애매한 점': why}))
ao = pd.read_csv(S + 'ambiguous_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
pd.concat([ao, pd.DataFrame(rows)[list(ao.columns)]]).to_csv(S + 'ambiguous_4w.csv', index=False, encoding='utf-8-sig')

# 5) 주 목록
wo = pd.read_csv(S + 'weeks.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
nraw = len(pd.read_excel('/home/claude/jmhm/data/headline-framing/raw/NewsResult_20261112-20261118.xlsx', usecols=[0]))
wn = pd.DataFrame([dict(week='W6', label='6주', range='11/12–11/18', collected=nraw, available='True',
                        file='NewsResult_20261112-20261118.xlsx')])
pd.concat([wo, wn[list(wo.columns)]]).to_csv(S + 'weeks.csv', index=False, encoding='utf-8-sig')
print('라벨', len(new), '사건', len(en), '애매', len(rows), '수집', nraw)
print(en[['event_id', 'event', 'keywords', 'headlines', 'outlets']].to_string())
