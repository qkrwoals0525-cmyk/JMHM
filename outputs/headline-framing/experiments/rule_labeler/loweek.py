"""주 하나씩 빼고 걸러내기 검증 (2026-11-29).
예전: 1·4주 Claude 라벨만 학습 / 새: 시험 주를 뺀 나머지 3주의 Claude 라벨 전부.
정답은 Claude가 직접 읽은 라벨(라벨 방식 == Claude). 2·3주는 예전 걸러냄 줄의 정답이 없어서
틀린 비율은 Claude가 읽은 줄에서만 센다."""
import sys, pandas as pd
sys.path.insert(0, 'skills/headline-frame-labeling/scripts')
from prefilter import load_train, fit_model, prefilter
d = pd.read_csv('silver_4w/labels_silver_4w.csv', encoding='utf-8-sig')
ev = pd.read_csv('silver_4w/events_4w.csv', encoding='utf-8-sig')
bf = dict(zip(ev.event, ev['기본 사실']))
d.to_csv('/tmp/all.csv', index=False, encoding='utf-8-sig')
full = load_train(['/tmp/all.csv'])
rows = []
for H in ['W1', 'W2', 'W3', 'W4']:
    te = d[d.week == H].rename(columns={'hid': 'id', 'event': '사건', 'headline': '제목'}).reset_index(drop=True)
    for name, weeks in [('예전(1·4주)', [w for w in ['W1', 'W4'] if w != H]), ('새(나머지 3주)', [w for w in ['W1', 'W2', 'W3', 'W4'] if w != H])]:
        tr = full[full.week.isin(weeks)]
        r = prefilter(te, bf, fit_model(tr), sample=0)
        truth = dict(zip(te.id, te['메인 프레임'])); claude = set(te.id[te['라벨 방식'] == 'Claude'])
        f = r[r['처리'] != 'claude']
        pred = ['사실 전달' if h == '걸러냄' else truth.get(fo) for h, fo in zip(f['처리'], f['따라갈 id'])]
        chk = [(i, p) for i, p in zip(f.id, pred) if i in claude]
        wrong = sum(truth[i] != p for i, p in chk)
        rows.append(dict(시험주=H, 학습=name, 학습건수=len(tr), 전체=len(te), 걸러냄=len(f), 걸러낸비율=f'{len(f)/len(te):.0%}',
                         채점건수=len(chk), 틀림=wrong, 틀린비율_걸러낸것중=f'{wrong/max(len(chk),1):.1%}', 틀린비율_전체=f'{wrong/len(te):.1%}'))
out = pd.DataFrame(rows); print(out.to_string(index=False))
out.to_csv('experiments/rule_labeler/loweek_result.csv', index=False, encoding='utf-8-sig')
