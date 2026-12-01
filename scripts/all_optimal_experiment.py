# -*- coding: utf-8 -*-
"""
최저가가 같은 조합을 모두 찾기 -> results/all_optimal.json
 B&B: 하한이 최저가보다 '클 때만' 버린다(같으면 본다). 전처리도 동점 상품을 남긴다.
 줄이기(동점 보존): 단백질 p 상품 중 ceil(R/p)번째로 싼 가격보다 '비싼' 것만 버린다.
 검산: 작은 입력은 완전탐색으로 조합 집합을, 실제 데이터는 DP로 센 개수를 비교한다.
"""
import json, os, random, statistics, sys, time
from bisect import bisect_left
from itertools import combinations
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from algorithms import load_items
from algorithms.hybrid import ProteinSolver
from protein_only_compare import synthetic
from run_hybrid_experiment import DATA, adversarial
sys.stdout.reconfigure(encoding="utf-8")
B, CAP, MAXN, INF = 10_000, 2_000_000, 100_000, float("inf")

def prepare(s, R):
    ub, _ = s._upper(R); cnt, kth, keep = {}, {}, []
    ub = min(ub, B)
    for it in s.by_price:
        if it.price > ub: break
        p = min(it.protein, R); k = -(-R // p)
        if cnt.get(p, 0) < k or it.price == kth[p]:
            cnt[p] = cnt.get(p, 0) + 1; kth[p] = it.price; keep.append(it)
    keep.sort(key=lambda i: i.price / i.protein)
    return keep, ub

def bnb_all(s, R):
    """(최저가, 조합 목록, 노드, 끝까지 했는지)"""
    o, best = prepare(s, R); n = len(o); P = [0]; C = [0]
    for it in o: P.append(P[-1] + it.protein); C.append(C[-1] + it.price)
    sols, nodes, st = [], 0, [(0, 0, 0, ())]
    while st:
        i, c, p, ch = st.pop(); nodes += 1
        if nodes > CAP or len(sols) > MAXN: return best, sols, nodes, False
        if p >= R:                                   # 가격이 양수라 더 담으면 비싸지기만 한다
            if c < best: best, sols = c, []
            if c == best: sols.append(ch)
            continue
        if i == n: continue
        t = P[i] + R - p; m = bisect_left(P, t, lo=i + 1)
        if m > n: continue
        l = o[m - 1]
        if c + C[m - 1] - C[i] + (t - P[m - 1]) * l.price / l.protein > best + 1e-6: continue
        st.append((i + 1, c, p, ch)); st.append((i + 1, c + o[i].price, p + o[i].protein, (o[i], ch)))
    out = []
    for ch in sols:
        x = []
        while ch: x.append(ch[0]); ch = ch[1]
        out.append(x)
    return best, out, nodes, True

def count_dp(items, R):
    """전처리 없이 (최저가, 개수) 를 세는 DP. 단백질은 R 에서 자른다."""
    d = [(0, 1)] + [(INF, 0)] * R
    for it in items:
        if it.protein <= 0 or it.price > B: continue
        for q in range(R - 1, -1, -1):
            c, k = d[q]
            if k:
                t = min(R, q + it.protein); c += it.price
                if c < d[t][0]: d[t] = (c, k)
                elif c == d[t][0]: d[t] = (c, d[t][1] + k)
    return d[R] if d[R][0] <= B else (None, 0)

items = load_items(DATA); I = items[0].__class__; rng = random.Random(4)
for _ in range(1500):
    sub = [I(**{**items[0].__dict__, "id": str(j), "protein": rng.randint(1, 10), "price": rng.randint(1, 8) * 10}) for j in range(rng.randint(1, 10))]
    R = rng.randint(1, 35)
    al = [c for r in range(1, len(sub) + 1) for c in combinations(sub, r) if sum(i.protein for i in c) >= R]
    mn = min((sum(i.price for i in c) for c in al), default=None)
    want = {frozenset(i.id for i in c) for c in al if sum(i.price for i in c) == mn}
    got = bnb_all(ProteinSolver(sub, B), R)[1]
    assert len(got) == len(want) and {frozenset(i.id for i in c) for c in got} == want and count_dp(sub, R)[1] == len(want)
print("완전탐색 1,500개 조합 집합 일치")
s = ProteinSolver(items, B); rows = []
for R in range(1, 201):
    ts = []
    for _ in range(3):
        t = time.perf_counter(); best, sols, nodes, ok = bnb_all(s, R); ts.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter(); one = s.solve(R); t1 = (time.perf_counter() - t) * 1000
    c, k = count_dp(items, R)
    assert ok and k == len(sols) and (c is None or c == best == one.cost), (R, c, k, best, len(sols))
    rows.append(dict(R=R, cost=c, count=k, ms=round(statistics.median(ts), 2), nodes=nodes, one_ms=round(t1, 2), one_nodes=one.nodes,
                     combos=[sorted(i.name for i in x) for x in sols[:20]], prot=[sum(i.protein for i in x) for x in sols[:20]],
                     raw=[round(sum(i.protein_raw for i in x), 1) for x in sols[:20]], kcal=[sum(i.kcal for i in x) for x in sols[:20]]))
f = [r for r in rows if r["cost"]]
print("해 있음", len(f), "동점 있음", sum(r["count"] > 1 for r in f), "최대", max(f, key=lambda r: r["count"])["R"], max(r["count"] for r in f),
      "최대ms", max(r["ms"] for r in rows), "최대노드", max(r["nodes"] for r in rows), "평균ms", statistics.mean(r["ms"] for r in rows), "하나만 평균", statistics.mean(r["one_ms"] for r in rows), "노드합", sum(r["nodes"] for r in rows), sum(r["one_nodes"] for r in rows))
for r in f:
    if r["R"] in (20, 40, 60, 80, 100, 150): print(r)
for r in sorted(f, key=lambda r: -r["count"])[:3]: print(r["R"], r["cost"], r["count"], r["combos"][:5], r["prot"][:5], r["raw"][:5], r["kcal"][:5])
print("분포", {k: sum(r["count"] == k for r in f) for k in sorted({r["count"] for r in f})})
other = []
for label, data, Rs in [("합성131500", synthetic(items, 100, 5), (20, 40, 60, 100, 150)), ("최악1315", adversarial(items[0], 1315), (81,))]:
    s2 = ProteinSolver(data, B)
    for R in Rs:
        t = time.perf_counter(); b, so, n, ok = bnb_all(s2, R); t = (time.perf_counter() - t) * 1000
        k = count_dp(data, R)
        if ok: assert k == (b, len(so))
        other.append(dict(label=label, R=R, ms=round(t, 1), found=len(so), done=ok, nodes=n, true_count=k[1])); print(other[-1], flush=True)
json.dump(dict(real=rows, other=other), open(os.path.join(ROOT, "results", "all_optimal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
