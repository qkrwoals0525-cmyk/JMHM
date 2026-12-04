import json, sys
M = {'F':'사실 전달','G':'갈등','C':'원인·책임','N':'부정 결과·우려','P':'긍정 성과','R':'대응·조치','E':'기타','X':'제외'}
def add(txt):
    with open('/home/claude/w5s/labels.jsonl','a',encoding='utf-8') as f:
        for line in txt.strip().splitlines():
            p = [x.strip() for x in line.split('|')]
            p += [''] * (5 - len(p))
            i, m, me, s, se = p[:5]
            f.write(json.dumps({'id': int(i), '메인 프레임': M[m], '메인 근거': me, '서브 프레임': M[s] if s else '', '서브 근거': se}, ensure_ascii=False) + '\n')
if __name__ == '__main__':
    add(open(sys.argv[1], encoding='utf-8').read())
