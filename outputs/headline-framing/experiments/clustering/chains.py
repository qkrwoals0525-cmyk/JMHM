"""손으로 찾았던 '섞인 사건' 사례를 방식별로 확인한다: 두 주제가 같은 묶음에 들어가면 섞임."""
import pickle, sys, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, 'experiments/clustering')
from compare import run
CASES = [('W2', '최길수', '김지용'), ('W3', '최길수', '김지용'), ('W2', '알래스카', '그린란드'), ('W3', '서한', '자주포'), ('W2', '자작극', '자주포'), ('W3', '자작극', '자주포')]
def check(data, X, kw):
    res = []
    for w, a, b in CASES:
        df = data[w]; c = run(df, X[w], **kw)
        A = set(c[df['제목'].str.contains(a, na=False).values]); B = set(c[df['제목'].str.contains(b, na=False).values])
        res.append('섞임' if A & B else 'OK')
    return res
if __name__ == '__main__':
    data = pickle.load(open('/tmp/weeks.pkl', 'rb')); X = pickle.load(open('/tmp/X.pkl', 'rb'))
    for name, kw in {'지금': {}, '날짜창2일': dict(win=2), '재분할0.8': dict(split=0.8), '재분할0.7': dict(split=0.7), '임계0.55': dict(th=0.55), '임계0.6': dict(th=0.6)}.items():
        print(name, check(data, X, kw), flush=True)
