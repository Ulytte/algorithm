# -*- coding: utf-8 -*-
"""정리 파일에 쓸 주장 검증 -> results/hybrid_check.json  (실행: python -I scripts/check_hybrid_claims.py)"""
import csv, json, os, statistics, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from algorithms import load_items
from algorithms.hybrid import ProteinSolver
from protein_only_compare import BudgetTable, synthetic
from run_hybrid_experiment import DATA, INP, adversarial
sys.stdout.reconfigure(encoding="utf-8")
def ms(f, rep=15):
    ts = []
    for _ in range(rep):
        t = time.perf_counter(); r = f(); ts.append((time.perf_counter() - t) * 1000)
    return r, round(statistics.median(ts), 3)
items = load_items(DATA)
ft = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}
out = {"real": [], "scale": [], "hard": []}
# 1) 실제 입력: 전처리 뒤 DP만 / 예산 DP 손익분기 (정렬은 한 번만 하므로 질문 시간끼리 비교)
for c in json.load(open(INP, encoding="utf-8"))["cases"]:
    sub = items if c["items"] == "all" else [i for i in items if ft[i.id] in c["items"]["food_type"]]
    R = c["protein_min_g"]
    s, tp = ms(lambda: ProteinSolver(sub, 10000))
    h, th = ms(lambda: s.solve(R)); d, td = ms(lambda: s.solve(R, 0))
    tab, tt = ms(lambda: BudgetTable(sub, 10000), 7); q, tq = ms(lambda: tab.query(R))
    assert h.cost == d.cost == q[0] == c["optimal_cost"]
    out["real"].append(dict(id=c["id"], sort=tp, hybrid=th, dp_prep=td, table=tt, query=tq,
                            breakeven=round((tt - tp) / (th - tq)) if th > tq else None))
# 2) 13만 개: 5회 중앙값, 합성 시드 3개
for seed in (0, 1, 2):
    data = synthetic(items, 100, seed); s, tp = ms(lambda: ProteinSolver(data, 10000), 5)
    for R in (60, 100):
        h, th = ms(lambda: s.solve(R), 5); d, td = ms(lambda: s.solve(R, 0), 1)
        assert h.cost == d.cost
        out["scale"].append(dict(seed=seed, R=R, sort=tp, hybrid=th, dp_prep=td, nodes=h.nodes, left=h.left,
                                 n=len(data), method=h.method))
# 3) 어려운 입력: 시드 5개
for n in (100, 300, 1000, 3000):
    for seed in range(1, 6):
        s = ProteinSolver(adversarial(items[0], n, seed), 10000)
        h, th = ms(lambda: s.solve(81), 3); d, td = ms(lambda: s.solve(81, 0), 3)
        assert h.cost == d.cost
        out["hard"].append(dict(n=n, seed=seed, hybrid=th, dp_prep=td, method=h.method))
json.dump(out, open(os.path.join(ROOT, "results", "hybrid_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k); [print("  ", r) for r in v]
