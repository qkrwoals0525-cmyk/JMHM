import pandas as pd
S = '/home/claude/jmhm/outputs/headline-framing/silver_4w/'
L = pd.read_csv(S + 'labels_silver_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False).set_index('hid')
A = [
 (19, '"막판 협상"은 처리 절차로 봐서 사실 전달 — 대응·조치와 애매'),
 (55, '"국힘 표결 불참"을 집단 퇴장처럼 갈등으로 봄 — 절차상 사실 전달과 애매'),
 (84, '"청문회 달굴 듯"(예상되는 대립)을 갈등으로 봄 — 아직 일어나지 않은 대립'),
 (86, '"청문회 쟁점될 듯"을 갈등으로 봄 — 단순 전망이면 사실 전달'),
 (94, "'성남라인' 꼬리표를 깎아내림으로 보고 부정 — 널리 쓰는 별칭이면 사실 전달 (88·109도 같게 둠)"),
 (108, "'깜짝 인사'에 술렁 → 부정. 술렁이 우려인지 단순 반응인지 애매"),
 (128, '"적격성 논란의 쟁점"(해설) → 갈등. 부정 결과·우려와 애매'),
 (166, '"공소취소 여지 남겼다" — 답변에 대한 기자 해석이지만 평가어가 없어 사실 전달 (179 "가능성 또 열어뒀다"도 같게 둠)'),
 (174, '"전임자들은 선 그어" 대비로 비판을 암시 → 부정. 사실 전달과 애매'),
 (217, "'미국발 쇼크' 따옴표 강조로 원인·책임, '폭락'(부정)은 버림"),
 (220, '폭락세(부정)와 "미 증시 하락 여파"(원인)가 대등해서 서브 붙임'),
 (224, '서킷브레이커·사이드카 해설 기사 → 기타. 사건과 관계없는 제목(제외)과 애매'),
 (311, "사설 '표퓰리즘' 비판이 섞인 당부 → 기타. 부정과 애매"),
 (325, '"투자자 눈치보기?" 해석 질문을 원인·책임으로 봄 — 깎아내림(부정)과 애매'),
 (435, '"살 빼려다 시력 잃을 수도"를 기본 사실보다 센 표현으로 보고 부정 — 사실 전달과 애매'),
 (446, '식약처의 국내 안내("의료진에 즉시 알려야")를 대응·조치로 봄 — 기본 사실의 "국내도 검토"와 겹침 (448도 같게 둠)'),
 (482, '"수사 치안 의구심 풀까" 질문 → 부정. 긍정 기대(공백 해소)로도 읽힘'),
 (511, '사건 밖 지표("여행수지는 적자늪")의 부정 표현을 부정으로 둠'),
 (529, '"종부세 \'종\' 자도 안 나왔다" → 갈등(당정 이견 암시). 사실 전달과 애매'),
 (539, '"부동산 세법 엇박자 의식했나" 해석 질문 → 갈등. 원인·책임(발언 배경)과 애매'),
]
rows = []
for i, why in A:
    h = f'W5-{i:04d}'; r = L.loc[h]
    rows.append({'hid': h, 'week': 'W5', 'event_id': r.event_id, 'event': r.event, 'headline': r.headline,
                 '이렇게 둠(메인)': r['메인 프레임'], '서브': r['서브 프레임'], '애매한 점': why})
o = pd.read_csv(S + 'ambiguous_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
o = o[o.week != 'W5']; n = pd.DataFrame(rows); assert list(o.columns) == list(n.columns)
pd.concat([o, n]).to_csv(S + 'ambiguous_4w.csv', index=False, encoding='utf-8-sig')
x = pd.read_csv(S + 'excluded_events_4w.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
x = x[x.week != 'W5']
a = pd.read_csv('/home/claude/w5/W5_articles.csv', encoding='utf-8-sig')
def cnt(c): s = a[a.c == c]; return len(s), s.언론사.nunique()
nx = [('W5', '은평 스토킹 살인·세브란스 의사 흉기 등', *cnt(11164), '개인 피해자 중심 범죄 사건'),
      ('W5', "'아들 성범죄 피해자' 10대 살해", *cnt(1703), '개인 피해자 중심 범죄 사건'),
      ('W5', '대전 전 연인 살해 피의자 신상공개 (권종필)', *cnt(5861), '개인 피해자 중심 범죄 사건')]
x = pd.concat([x, pd.DataFrame(nx, columns=x.columns).astype(str)])
x.to_csv(S + 'excluded_events_4w.csv', index=False, encoding='utf-8-sig')
w = pd.read_csv(S + 'weeks.csv', encoding='utf-8-sig', dtype=str, keep_default_na=False)
w = w[w.week != 'W5']
w = pd.concat([w, pd.DataFrame([['W5', '5주', '11/5–11/11', '13534', 'True', 'NewsResult_20261105-20261111.xlsx']], columns=w.columns)])
w.to_csv(S + 'weeks.csv', index=False, encoding='utf-8-sig')
print(len(n), len(nx))
