# -*- coding: utf-8 -*-
"""같은 상품을 여러 개 살 수 있을 때(unbounded)와 0/1 비교 -> results/unbounded.json
줄이기: 같은 단백질이면 가장 싼 1개만, 그리고 더 싸거나 같으면서 단백질이 같거나 많은 상품이 있으면 삭제."""
import csv, json, os, random, statistics, sys, time
from collections import Counter, defaultdict
from functools import lru_cache
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from algorithms import load_items
from algorithms.hybrid import ProteinSolver
from protein_only_compare import synthetic
from run_hybrid_experiment import DATA
sys.stdout.reconfigure(encoding="utf-8")
INF = float("inf")
def pareto(items):
    out, mx = [], 0
    for it in sorted((i for i in items if i.protein > 0), key=lambda i: (i.price, -i.protein)):
        if it.protein > mx: out.append(it); mx = it.protein
    return out
def udp(items, R):
    d, ch = [0] + [INF] * R, [None] * (R + 1)
    for q in range(1, R + 1):
        for it in items:
            c = d[max(0, q - it.protein)] + it.price
            if c < d[q]: d[q], ch[q] = c, it
    sel, q = [], R
    while q > 0 and ch[q]: sel.append(ch[q].name); q = max(0, q - ch[q].protein)
    return d[R], dict(Counter(sel))
def ms(f, n=5):
    t = []
    for _ in range(n):
        a = time.perf_counter(); r = f(); t.append((time.perf_counter() - a) * 1000)
    return r, round(statistics.median(t), 2)
items = load_items(DATA); I = items[0].__class__; rng = random.Random(1)
for _ in range(1500):
    sub = [I(**{**items[0].__dict__, "id": str(j), "protein": rng.randint(1, 12), "price": rng.randint(1, 30) * 10}) for j in range(rng.randint(1, 6))]
    R = rng.randint(1, 30)
    def rec(i, p):                                   # 완전탐색: 상품별 개수를 모두 시도
        if p <= 0: return 0
        if i == len(sub): return INF
        return min(k * sub[i].price + rec(i + 1, p - k * sub[i].protein) for k in range(-(-p // sub[i].protein) + 1))
    assert rec(0, R) == udp(sub, R)[0] == udp(pareto(sub), R)[0]
print("완전탐색 1,500개 일치")
rows = list(csv.DictReader(open(DATA, encoding="utf-8-sig")))
g = defaultdict(list)
for r in rows: g[r["group_id"]].append(r)
multi = [v for v in g.values() if len(v) > 1]
print("그룹", len(g), "2행 이상 그룹", len(multi), "units", Counter(r["units"] for r in rows), "event", Counter(r["event"] for r in rows))
for v in multi[:3]: print([(r["cu_name"], r["units"], r["price"]) for r in v])
p = pareto(items); print("남는 상품", len(p), "/", len(items)); s = ProteinSolver(items, 10000); out = []; print([(i.name, i.price, i.protein) for i in p if i.price <= 10000])
for R in range(1, 201):
    (c, sel) = udp(p, R); z = s.solve(R).cost
    out.append(dict(R=R, unbounded=c, zero_one=z, combo=sel)); assert z is None or c <= z
    if R in (20, 40, 60, 100, 150): print(out[-1], "DP전체", ms(lambda: udp(items_pos := [i for i in items if i.protein > 0], R), 3)[1], "줄인뒤DP", ms(lambda: udp(p, R))[1], "줄이기", ms(lambda: pareto(items))[1])
f = [o for o in out if o["zero_one"]]
print("둘다 10000 이하", len(f), "더 싸짐", sum(o["unbounded"] < o["zero_one"] for o in f), "20~40에서", sum(o["unbounded"] < o["zero_one"] for o in f if 20 <= o["R"] <= 40), "최대 절감", max(f, key=lambda o: o["zero_one"] - o["unbounded"]), "0/1 해없음인데 해있음", sum(o["zero_one"] is None and o["unbounded"] <= 10000 for o in out))
syn = synthetic(items, 100, 5); q, t = ms(lambda: pareto(syn), 3); print("합성131500 남음", len(q), "정렬포함 줄이기", t, {R: ms(lambda: udp(q, R), 3)[1] for R in (60, 150)})
json.dump(out, open(os.path.join(ROOT, "results", "unbounded.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
