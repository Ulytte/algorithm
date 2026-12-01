# -*- coding: utf-8 -*-
"""
추천 알고리즘(B&B + 전처리 + DP 안전장치, algorithms/hybrid.py) 실험 -> results/hybrid_experiment.json

실험
  E1 실제 데이터: tests/protein_inputs.json 입력 10개. 기존 B&B, 단백질 DP 와 비교
  E2 상품 수가 늘 때: 합성 데이터(실제 상품을 복제하고 가격 ±20%, 실제 상품 아님) 1,315 ~ 131,500개
  E3 B&B 가 무너지는 경우: 일부러 만든 어려운 합성 데이터(가격 = 단백질 x 100 + 100, 단백질 짝수, R 홀수)
     -> B&B 만 / DP 만 / 하이브리드 비교
  E4 노드 한도 고르기: E3 의 한 입력에서 한도를 바꿔 가며 시간 측정
모든 실험에서 방법끼리 정답이 같은지 확인한다.

실행: python -I scripts/run_hybrid_experiment.py
"""
import csv
import json
import os
import platform
import random
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from algorithms import load_items                                           # noqa: E402
from algorithms.hybrid import ProteinSolver                                 # noqa: E402
from protein_only_compare import run_bnb_plain, dp_protein, synthetic, verify  # noqa: E402

DATA = os.path.join(ROOT, "data", "selected", "experiment_items.csv")
INP = os.path.join(ROOT, "tests", "protein_inputs.json")
OUT = os.path.join(ROOT, "results", "hybrid_experiment.json")
B = 10_000
LIMIT = 100_000            # 하이브리드 기본 노드 한도 (실험 4 근거)
BNB_ONLY_CAP = 30_000_000  # 'B&B 만'을 돌릴 때 끝까지 못 가면 여기서 멈추고 '못 끝냄'으로 적는다


def ms(fn, rep):
    ts, out = [], None
    for _ in range(rep):
        t0 = time.perf_counter(); out = fn(); ts.append((time.perf_counter() - t0) * 1000)
    return out, statistics.median(ts)


def check(res, pool, R):
    if res.cost is not None:
        verify(pool, [it.id for it in res.items], res.cost, R, B)


def adversarial(template, n, seed=1):
    """어려운 합성: 1g당 가격이 거의 같고(가격 = 단백질x100+100) 단백질이 짝수라 홀수 R을 딱 맞출 수 없다."""
    rng = random.Random(seed)
    out = []
    for j in range(n):
        p = rng.randrange(20, 61, 2)
        out.append(template.__class__(**{**template.__dict__, "id": f"adv{j}", "name": f"합성{j}",
                                         "protein": p, "price": p * 100 + 100}))
    return out


def e1(items):
    spec = json.load(open(INP, encoding="utf-8"))
    ftype = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}
    rows = []
    for c in spec["cases"]:
        sub = items if c["items"] == "all" else [it for it in items if ftype[it.id] in c["items"]["food_type"]]
        R = c["protein_min_g"]
        solver, t_prep = ms(lambda: ProteinSolver(sub, B), 7)
        h, t_h = ms(lambda: solver.solve(R, LIMIT), 7)
        a, t_a = ms(lambda: run_bnb_plain(sub, R, B), 7)
        d, t_d = ms(lambda: dp_protein(sub, R, B), 3)
        assert h.cost == a[0] == d[0] == c["optimal_cost"], (c["id"], h.cost, a[0], d[0])
        check(h, sub, R)
        rows.append(dict(id=c["id"], n=len(sub), R=R, cost=h.cost, combo=[it.name for it in h.items],
                         hybrid_ms=round(t_prep + t_h, 3), prep_ms=round(t_prep, 3), method=h.method, nodes=h.nodes,
                         left=h.left, bnb_ms=round(t_a, 3), bnb_nodes=a[2], dp_ms=round(t_d, 2)))
        print("E1", rows[-1]["id"], rows[-1]["cost"], rows[-1]["method"], rows[-1]["hybrid_ms"], "ms")
    return rows


def e2(items):
    rows = []
    for k in (1, 10, 30, 100):
        data = items if k == 1 else synthetic(items, k)
        rep = 5 if k <= 10 else 1
        solver, t_prep = ms(lambda: ProteinSolver(data, B), rep)
        for R in (60, 100):
            h, t_h = ms(lambda: solver.solve(R, LIMIT), rep)
            d, t_d = ms(lambda: solver.solve(R, 0), rep)       # 한도 0 = 처음부터 DP (같은 전처리 뒤)
            dfull, t_full = ms(lambda: dp_protein(data, R, B), 1)  # 전처리 없는 단백질 DP
            assert h.cost == d.cost == dfull[0], (k, R, h.cost, d.cost, dfull[0])
            check(h, data, R)
            rows.append(dict(n=len(data), R=R, cost=h.cost, prep_ms=round(t_prep, 1), hybrid_ms=round(t_prep + t_h, 1),
                             method=h.method, nodes=h.nodes, left=h.left, dp_after_prep_ms=round(t_prep + t_d, 1),
                             dp_plain_ms=round(t_full, 1)))
            print("E2", len(data), R, h.cost, h.method, rows[-1]["hybrid_ms"], "ms")
    return rows


def e3(items):
    rows = []
    R = 81
    for n in (100, 300, 1000, 3000):
        data = adversarial(items[0], n)
        solver = ProteinSolver(data, B)
        only, t_only = ms(lambda: solver.solve(R, BNB_ONLY_CAP), 1)
        h, t_h = ms(lambda: solver.solve(R, LIMIT), 1)
        d, t_d = ms(lambda: solver.solve(R, 0), 1)
        finished = only.method == "B&B"
        assert h.cost == d.cost and (not finished or only.cost == h.cost), (n, only.cost, h.cost, d.cost)
        check(h, data, R)
        rows.append(dict(n=n, R=R, cost=h.cost, bnb_only_ms=round(t_only, 1), bnb_only_nodes=only.nodes,
                         bnb_only_finished=finished, hybrid_ms=round(t_h, 1), hybrid_method=h.method,
                         hybrid_nodes=h.nodes, dp_only_ms=round(t_d, 1)))
        print("E3", n, h.cost, "B&B만", rows[-1]["bnb_only_ms"], finished, "하이브리드", rows[-1]["hybrid_ms"], h.method)
    return rows


def e4(items):
    rows = []
    data = adversarial(items[0], 1000)
    solver = ProteinSolver(data, B)
    for lim in (0, 1_000, 10_000, 100_000, 1_000_000, 3_000_000):
        h, t = ms(lambda: solver.solve(81, lim), 1)
        rows.append(dict(limit=lim, ms=round(t, 1), method=h.method, cost=h.cost))
        print("E4", lim, rows[-1]["ms"], h.method)
    # 실제 데이터에서 가장 노드가 많았던 입력(B2, 식사만) 의 노드 수를 같이 적어 한도 근거로 쓴다
    return rows


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    items = load_items(DATA)
    out = {"meta": {"budget": B, "limit": LIMIT, "bnb_only_cap": BNB_ONLY_CAP, "python": platform.python_version(),
                    "made": time.strftime("%Y-%m-%d %H:%M"),
                    "note": "시간은 i5-1340P 노트북 측정값(참고용). 노드 수는 컴퓨터와 상관없다. E2~E4 는 합성 데이터(실제 상품 아님)."},
           "e1": e1(items), "e2": e2(items), "e3": e3(items), "e4": e4(items)}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장:", OUT)


if __name__ == "__main__":
    main()
