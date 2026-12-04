"""W6(11/12~11/18) 사건 정의 → headlines.csv, basefacts.csv, excluded.csv"""
import pandas as pd

OT = {'MBC': '방송', 'SBS': '방송', 'YTN': '방송', 'KBS': '방송', '경향신문': '종합일간지', '동아일보': '종합일간지',
      '조선일보': '종합일간지', '중앙일보': '종합일간지', '한겨레': '종합일간지', '한국일보': '종합일간지',
      '매일경제': '경제지', '한국경제': '경제지'}


def trip_part(t):
    if any(k in t for k in ['시진핑', '한중', '한 중']):
        return 'CN'
    if any(k in t for k in ['다카이치', '한일', '한 일']):
        return 'JP'
    return 'TRIP'


has = lambda *ks: (lambda g: g['제목'].map(lambda t: any(k in t for k in ks)))
nothas = lambda *ks: (lambda g: ~g['제목'].map(lambda t: any(k in t for k in ks)))
# (묶음, 고르기 함수 또는 None, 사건 이름, 기본 사실)
EV = [
    (12165, lambda g: g['제목'].map(trip_part) == 'TRIP', '이 대통령 아세안·APEC 순방',
     '이 대통령이 16~19일 아세안·APEC 정상회의 참석차 필리핀·중국 순방 (출국, 한-아세안 정상회의 참석)'),
    (12165, lambda g: g['제목'].map(trip_part) == 'CN', '한중 정상회담 (11.18)',
     '이 대통령과 시진핑 주석이 APEC 계기 중국 선전에서 34분간 정상회담, "한반도 평화·안정은 양국 공동이익"'),
    (7916, nothas('리트', 'LEET'), '세무사 수석 AI 부정행위 자수',
     '세무사시험 수석 합격자가 초소형 카메라·AI를 이용한 부정행위를 경찰에 자수, 서울청 광역수사단 수사'),
    (10578, None, '최민희 감찰', '김민석이 최민희 의원의 "대통령도 윤 탄핵 반대" 발언 등 언행 논란에 감찰 지시·착수'),
    (2313, None, '추경호 계엄해제 방해 1심 무죄', "추경호 의원 '계엄 해제 표결 방해' 혐의 1심 무죄 (특검 징역 20년 구형)"),
    (6611, None, '한덕수 내란 대법 선고 지정', '대법원이 한덕수 전 총리 내란 혐의 상고심을 구속만료 하루 전인 19일 선고하기로 지정'),
    (4946, None, '트럼프 "중국서 김정은 만날 수도"', '트럼프가 "중국에서 김정은을 만날 수도 있다, 시진핑에 달려" 발언'),
    (4876, None, '조작기소 특검법 국무회의 의결', '조작기소 특검법 공포안이 국무회의(한 총리 주재)에서 의결'),
    (9598, None, '이혜훈 부정청약 송치', '경찰이 이혜훈 전 의원을 반포 원펜타스 부정청약(사기) 혐의로 공소청 송치, 아파트 몰수보전 신청'),
    (8288, None, '미중러 3자 정상회담 발표', '미·중·러가 19일 중국 선전 APEC 계기 사상 첫 3자 정상회담 개최 발표'),
    (8317, None, '고경표 만취 운전 사고', '배우 고경표가 만취 상태로 운전하다 청소차를 들이받아 경찰 수사, 소속사 사과'),
    (6747, None, '수능 AI 부정행위 범정부 대응',
     '정부가 수능 AI 부정행위에 대비해 범정부 긴급대응팀 구성, 시험장 공공 와이파이 차단·스마트기기 반납 추진 (대책 발표 사건)'),
    (1302, None, '선관위 직원 8명 구속영장', '선관위 특검이 지방선거 투표록 위·변조 등 혐의로 선관위 직원 8명 구속영장 청구 (첫 구속영장)'),
    (11056, None, '조태용 징역형 확정', '대법원이 조태용 전 국정원장의 위증 등 혐의 징역 2년 6개월 확정'),
    (6593, None, '중수청 명륜당 압수수색', "서울중수청이 '대부업체 부당지원' 의혹 명륜당(명륜진사갈비 운영사) 본사 등 압수수색 (첫 기업범죄 강제수사)"),
    (12387, lambda g: g['일자'].astype(str) >= '20261116', '미 민주당 알래스카 상원 승리',
     '미 민주당이 알래스카 상원 선거에서도 승리해 상원 100석 중 56석 확보'),
    (3883, has('IMF'), 'IMF 한국 성장률 3.9% 상향', 'IMF가 올해 한국 경제성장률 전망을 3.9%로 상향 (한 달 만에 0.6%p)'),
    (6509, None, '조정식 개헌 로드맵', '조정식 국회의장이 개헌 로드맵(3원칙) 발표, 헌법개정자문위원장에 김형오·정세균 위촉'),
    (9508, None, '구본현 8년 도피 끝 구속', "'주가조작' 혐의 범LG가 3세 구본현이 8년 해외도피 끝에 캄보디아에서 검거·송환돼 구속"),
    (1930, None, '수능 필기구 흑색 연필만 허용',
     '교육부가 수능 하루 전 시험장 필기구 반입을 흑색 연필만 허용하도록 기준 변경 (대책 발표 사건)'),
    (11392, None, '이수정 허위글 2심 벌금형', '이수정이 "이재명 아들 군 면제" 허위 글로 2심도 벌금 300만원(피선거권 박탈형) 선고'),
]
EXCLUDE = {11908: '성북구 15세 소녀 살해', 12378: '광주 아파트 방화 경비원 사망', 10027: '김포 스쿨존 초등생 사망 사고'}
DROPPED = [  # 10곳 미만이라 사건에서 뺀 갈래 (기록용)
    ('12165 한일 정상회담 갈래', '16건 8곳'), ('7916 LEET 만점자 의혹 갈래', '10건 7곳'),
    ('2014 김종철 경찰청장 청문회 / 경찰 수능 경계강화 (섞임)', '각 8곳·9곳'), ('12387 미시시피 상원·알래스카 주지사 갈래(11/12~15)', '7곳'),
    ('3883 KDI 성장률 전망 갈래', '8곳'),
]

df = pd.read_pickle('/home/claude/w6/W6.pkl').drop_duplicates(['언론사', '제목'])
rows = []
for c, f, name, bf in EV:
    g = df[df.c == c]
    if f is not None:
        g = g[f(g)]
    for r in g.itertuples():
        rows.append(dict(news_id=r[1], 일자=pd.to_datetime(str(r.일자)).strftime('%Y-%m-%d'), 언론사=r.언론사,
                         유형=OT[r.언론사], 제목=r.제목, 사건=name))
h = pd.DataFrame(rows)
order = h.groupby('사건').size().sort_values(ascending=False).index.tolist()
h['_o'] = h['사건'].map({e: i for i, e in enumerate(order)})
h = h.sort_values(['_o', '일자', '언론사']).reset_index(drop=True)
h.insert(0, 'id', [f'W6-{i + 1:04d}' for i in range(len(h))])
h['event_id'] = h['_o'].map(lambda i: f'W6-E{i + 1:02d}')
h.drop(columns='_o').to_csv('/home/claude/w6/headlines_full.csv', index=False, encoding='utf-8-sig')
h[['id', '일자', '언론사', '유형', '제목', '사건']].to_csv('/home/claude/w6/headlines.csv', index=False, encoding='utf-8-sig')
pd.DataFrame([(e[2], e[3]) for e in EV], columns=['사건', '기본 사실']).to_csv('/home/claude/w6/basefacts.csv', index=False, encoding='utf-8-sig')
ex = [('W6', n, len(df[df.c == c]), df[df.c == c]['언론사'].nunique(), '개인 피해자 중심 범죄 사건') for c, n in EXCLUDE.items()]
pd.DataFrame(ex, columns=['week', '사건', '기사 수', '언론사 수', '제외 이유']).to_csv('/home/claude/w6/excluded.csv', index=False, encoding='utf-8-sig')
s = h.groupby(['event_id', '사건']).agg(n=('제목', 'size'), o=('언론사', 'nunique'))
print(s.to_string()); print(len(h))
