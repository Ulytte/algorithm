# -*- coding: utf-8 -*-
"""
가격이 '양의 정수(10원 단위)'라는 성질을 이용한 개선 실험 -> results/integer_positive.json
 줄이기: 단백질이 p 인 상품은 가장 싼 ceil(R/p) 개만 남긴다.
   근거: 남긴 것을 모두 담았으면 이미 R 이상이라 이 상품은 빼도 된다(가격 양수 -> 더 싸짐).
         안 담은 것이 있으면 그것으로 바꿔도 단백질은 같고 가격은 같거나 싸다.
   p >= R 이면 R 로 보고 1개만 남긴다. 남는 상품은 합 ceil(R/p) (p=1..R) 이하 -> n 과 무관.
 올림: 하한을 10원 단위로 올림해서 가지치기.
방법: 원래 B&B / 올림만 / 줄이기만 / 둘 다 / 원래 DP / 줄이기+DP. B&B 노드는 CAP 에서 중단.
시간에는 상품을 거르는 O(n) 을 포함, 처음 한 번 하는 정렬은 모두 제외.
"""
import csv, json, math, os, random, statistics, sys, time
from bisect import bisect_left
from itertools import combinations
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from algorithms import load_items
from algorithms.hybrid import ProteinSolver
from protein_only_compare import BudgetTable, synthetic
from run_hybrid_experiment import DATA, adversarial
sys.stdout.reconfigure(encoding="utf-8")
B, CAP, INF = 10_000, 2_000_000, float("inf")

def prepare(s, R, reduce):
    ub, _ = s._upper(R)
    if not reduce:
        return [i for i in s.by_ratio if i.price < ub and i.protein < R], ub
    cnt, keep = {}, []
    for it in s.by_price:                                  # 싼 순이라 앞에서부터 남기면 된다
        if it.price >= ub: break
        p = it.protein
        if p < R and cnt.get(p, 0) < -(-R // p):
            cnt[p] = cnt.get(p, 0) + 1; keep.append(it)
    keep.sort(key=lambda i: i.price / i.protein)
    return keep, ub

def bnb(order, R, ub, ceil10):
    n = len(order); P = [0]; C = [0]
    for it in order: P.append(P[-1] + it.protein); C.append(C[-1] + it.price)
    best, nodes, st = ub, 0, [(0, 0, 0)]
    while st:
        i, c, p = st.pop(); nodes += 1
        if nodes > CAP: return None, nodes
        if p >= R:
            best = min(best, c); continue
        if i == n: continue
        t = P[i] + R - p; m = bisect_left(P, t, lo=i + 1)
        if m > n: continue
        l = order[m - 1]; lb = c + C[m - 1] - C[i] + (t - P[m - 1]) * l.price / l.protein
        if ceil10: lb = math.ceil(lb / 10 - 1e-9) * 10
        if lb >= best: continue
        st.append((i + 1, c, p)); st.append((i + 1, c + order[i].price, p + order[i].protein))
    return best, nodes

def dp(order, R, ub):
    d = [0] + [INF] * R
    for it in order:
        for q in range(R - 1, -1, -1):
            t = min(R, q + it.protein)
            if d[q] + it.price < d[t]: d[t] = d[q] + it.price
    return min(ub, d[R])

METHODS = {"B&B": (0, 0), "B&B+올림": (0, 1), "B&B+줄이기": (1, 0), "B&B+둘다": (1, 1), "DP": (0, None), "DP+줄이기": (1, None)}
def run(s, R, rep=3):
    res = {}
    for name, (red, c10) in METHODS.items():
        ts = []
        for _ in range(rep):
            t = time.perf_counter(); o, ub = prepare(s, R, red)
            v, nodes = (dp(o, R, ub), None) if c10 is None else bnb(o, R, ub, c10)
            ts.append((time.perf_counter() - t) * 1000)
            if v is None or ts[0] > 3000: break
        res[name] = dict(ms=round(statistics.median(ts), 2), cost=v, nodes=nodes, left=len(o))
    done = {r["cost"] for r in res.values() if r["cost"] is not None}
    assert len(done) == 1, res
    return res

# 0) 완전탐색 검산: 작은 무작위 입력
items = load_items(DATA); rng = random.Random(9); Item = items[0].__class__
for k in range(1500):
    sub = [Item(**{**items[0].__dict__, "id": str(j), "protein": rng.randint(1, 12), "price": rng.randint(1, 30) * 10}) for j in range(rng.randint(1, 11))]
    R = rng.randint(1, 40); s = ProteinSolver(sub, B)
    bf = min((sum(i.price for i in c) for r in range(1, len(sub) + 1) for c in combinations(sub, r) if sum(i.protein for i in c) >= R), default=B + 1)
    assert {r["cost"] for r in run(s, R, 1).values()} == {bf}
print("완전탐색 1,500개 일치")
out = {"table": [], "real": {}}
# 1) 실제 데이터 전수: 77묶음 x 40
ft = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}
rng = random.Random(777)
groups = [items] + [[i for i in items if ft[i.id] == t] for t in sorted(set(ft.values()))] + [rng.sample(items, rng.choice([50, 100, 200, 400, 800])) for _ in range(60)]
mx = {m: 0 for m in METHODS}; tot = {m: 0.0 for m in METHODS}; nsum = {m: 0 for m in METHODS}; cnt = 0
for sub in groups:
    s, tab = ProteinSolver(sub, B), BudgetTable(sub, B)
    for R in range(5, 201, 5):
        r = run(s, R, 1); q = tab.query(R)[0]; cnt += 1
        for m, v in r.items():
            assert v["cost"] == (q if q is not None else B + 1), (m, R, v, q)
            mx[m] = max(mx[m], v["nodes"] or 0); nsum[m] += v["nodes"] or 0; tot[m] += v["ms"]
out["real"] = dict(runs=cnt, max_nodes=mx, sum_nodes=nsum, mean_ms={m: round(t / cnt, 3) for m, t in tot.items()})
print(out["real"], flush=True)
# 2) 크기별 / 최악
jobs = [("실제", items, (20, 40, 60, 100, 150))]
for k in (10, 100): jobs.append((f"합성x{k}", synthetic(items, k, 5), (20, 40, 60, 100, 150)))
for n in (1315, 131500): jobs.append((f"최악{n}", adversarial(items[0], n), (81,)))
# 줄이기에 불리하게: 가격도 흔든 최악 비슷한 입력
rng = random.Random(3)
for n in (1315, 131500):
    jobs.append((f"최악변형{n}", [Item(**{**items[0].__dict__, "id": f"v{j}", "protein": (p := rng.randrange(2, 61, 2)), "price": p * 100 + rng.choice([100, 110, 120])}) for j in range(n)], (81, 99)))
for label, data, Rs in jobs:
    s = ProteinSolver(data, B)
    for R in Rs:
        r = run(s, R); out["table"].append(dict(label=label, n=len(data), R=R, res=r))
        print(label, R, {m: (v["ms"], v["nodes"], v["left"], "중단" if v["cost"] is None else v["cost"]) for m, v in r.items()}, flush=True)
json.dump(out, open(os.path.join(ROOT, "results", "integer_positive.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
