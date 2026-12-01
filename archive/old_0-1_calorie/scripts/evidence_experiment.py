# -*- coding: utf-8 -*-
"""
근거 자료용 추가 실험 -> results/evidence.json   (실행: python -I scripts/evidence_experiment.py)
 1) 실제 데이터: 한도를 정할 때 쓰지 않은 입력으로 노드 수 분포를 잰다.
    R = 5~200 (5 간격) x 상품 묶음 (전체, 종류 16개 각각, 무작위 부분집합 60개). 정답은 예산 DP 표와 비교.
 2) 최악을 노린 합성 입력을 상품 131,500개까지: 하이브리드 / 처음부터 DP / B&B만(2천만 노드에서 중단)
 3) 같은 크기의 일반 합성 입력(실제 상품 복제, 가격 ±20%)
시간은 3회 중앙값(B&B만 은 1회). 합성은 실제 상품이 아니다.
"""
import csv, json, os, random, statistics, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from algorithms import load_items
from algorithms.hybrid import ProteinSolver
from protein_only_compare import BudgetTable, synthetic, verify
from run_hybrid_experiment import DATA, adversarial
sys.stdout.reconfigure(encoding="utf-8")
B, LIM, CAP = 10_000, 100_000, 20_000_000

def ms(f, rep=3):
    ts = []
    for _ in range(rep):
        t = time.perf_counter(); r = f(); ts.append((time.perf_counter() - t) * 1000)
    return r, round(statistics.median(ts), 1)

items = load_items(DATA)
ft = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}
groups = [("전체", items)] + [(t, [i for i in items if ft[i.id] == t]) for t in sorted(set(ft.values()))]
rng = random.Random(777)
for k in range(60):
    n = rng.choice([50, 100, 200, 400, 800]); groups.append((f"무작위{k}({n})", rng.sample(items, n)))
runs = []
for name, sub in groups:
    s, tab = ProteinSolver(sub, B), BudgetTable(sub, B)
    for R in range(5, 201, 5):
        h = s.solve(R, LIM); q, _ = tab.query(R)
        assert h.cost == q, (name, R, h.cost, q)
        verify(sub, [i.id for i in h.items], h.cost, R, B)
        runs.append((h.nodes, name, R, h.method, h.cost, h.time_s * 1000))
ns = sorted(r[0] for r in runs); top = max(runs, key=lambda r: r[0])
out = {"real": dict(runs=len(runs), feasible=sum(r[4] is not None for r in runs), groups=len(groups),
                    switched=sum(r[3] != "B&B" for r in runs), median=ns[len(ns) // 2], p99=ns[int(len(ns) * .99)],
                    max=ns[-1], max_at=top[1:3], max_ms=round(max(r[5] for r in runs), 2))}
print(out["real"], flush=True)
out["worst"] = []
for n in (1315, 13150, 39450, 131500):
    s, tp = ms(lambda: ProteinSolver(adversarial(items[0], n), B), 1)
    h, th = ms(lambda: s.solve(81, LIM)); d, td = ms(lambda: s.solve(81, 0))
    b, t_b = ms(lambda: s._bnb(*([i for i in s.by_ratio if i.protein < 81], 81, *s._upper(81)), CAP), 1)
    assert h.cost == d.cost
    out["worst"].append(dict(n=n, sort=tp, hybrid=th, dp=td, bnb=t_b, bnb_done=b[3], method=h.method, cost=h.cost, left=h.left))
    print(out["worst"][-1], flush=True)
out["normal"] = []
for k in (1, 10, 30, 100):
    data = synthetic(items, k, 5) if k > 1 else items
    s, tp = ms(lambda: ProteinSolver(data, B), 3)
    for R in (40, 60, 80, 100, 120, 150):
        h, th = ms(lambda: s.solve(R, LIM)); d, td = ms(lambda: s.solve(R, 0), 1)
        assert h.cost == d.cost
        out["normal"].append(dict(n=len(data), R=R, sort=tp, hybrid=th, dp=td, nodes=h.nodes, method=h.method, left=h.left))
        print(out["normal"][-1], flush=True)
json.dump(out, open(os.path.join(ROOT, "results", "evidence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
