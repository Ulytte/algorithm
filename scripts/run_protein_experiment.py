# -*- coding: utf-8 -*-
"""
tests/protein_inputs.json 의 입력 10개로 알고리즘 비교 -> results/protein_experiment.md

비교: 1) B&B(기존)  2) B&B+전처리  3) 단백질 DP  4) 예산 DP (표 만들기 + 질문)
      (구현은 scripts/protein_only_compare.py)
시간은 같은 입력을 여러 번 돌린 중앙값(ms). 노드 수·칸 수는 컴퓨터와 상관없는 횟수.

실행: python -I scripts/run_protein_experiment.py
"""
import csv
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from algorithms import load_items                                                        # noqa: E402
from protein_only_compare import (Prepared, BudgetTable, dp_protein, run_bnb_plain,      # noqa: E402
                                  verify, timed)

DATA = os.path.join(ROOT, "data", "selected", "experiment_items.csv")
INP = os.path.join(ROOT, "tests", "protein_inputs.json")
OUT = os.path.join(ROOT, "results", "protein_experiment.md")
REP = 7


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    spec = json.load(open(INP, encoding="utf-8"))
    B = spec["meta"]["budget"]
    items = load_items(DATA)
    ftype = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}
    rows = []
    for c in spec["cases"]:
        sub = items if c["items"] == "all" else [it for it in items if ftype[it.id] in c["items"]["food_type"]]
        R = c["protein_min_g"]
        a, ta = timed(lambda: run_bnb_plain(sub, R, B), REP)
        (prep, tp) = timed(lambda: Prepared(sub, B), REP)
        b, tb = timed(lambda: prep.solve(R), REP)
        d, td = timed(lambda: dp_protein(sub, R, B), 3)
        tab, tt = timed(lambda: BudgetTable(sub, B), 3)
        e, tq = timed(lambda: tab.query(R), REP)
        for cost, ids in ((a[0], a[1]), (b[0], b[1]), (d[0], d[1]), (e[0], e[1])):
            assert cost == c["optimal_cost"], (c["id"], cost, c["optimal_cost"])
            verify(sub, ids, cost, R, B)
        n_pos = sum(1 for it in sub if it.protein > 0 and it.price <= B)
        rows.append(dict(id=c["id"], n=len(sub), R=R, ans=c["optimal_cost"],
                         bnb_ms=ta, bnb_nodes=a[2], prep_ms=tp, pre_ms=tb, pre_nodes=b[2], pre_left=b[3],
                         dpp_ms=td, dpp_cells=n_pos * (R + 1),
                         tab_ms=tt, q_ms=tq, tab_cells=n_pos * (B // 10 + 1)))
        r = rows[-1]
        print(f"{r['id']} n={r['n']:>5} R={R:>3} 정답 {r['ans']:>6,} | B&B {ta:7.2f}ms {a[2]:>6,}노드 | "
              f"B&B+전처리 {tp:5.2f}+{tb:6.2f}ms {b[2]:>5,}노드 (남은 {b[3]:>4}) | 단백질DP {td:7.1f}ms | "
              f"예산DP 표 {tt:7.1f}ms + 질문 {tq:.3f}ms")
    write_md(rows, B)
    print("저장:", OUT)


def write_md(rows, B):
    L = ["# 단백질만 조건 실험 결과", "",
         f"입력: `tests/protein_inputs.json` 10개. 예산 {B:,}원 고정 [제안: 웹 앱 기본값]. "
         "네 알고리즘 모두 정답이 같았고 조합을 다시 더해 검산했다.", "",
         f"시간은 i5-1340P 노트북에서 {REP}번(DP는 3번) 돌린 중앙값이라 참고용이다. 노드·칸 수는 컴퓨터와 상관없다.", "",
         "| 입력 | n | R | 정답 | B&B(기존) | B&B 노드 | B&B+전처리 (정렬+탐색) | 노드 | 남은 상품 | 단백질 DP | 예산 DP 표 | 예산 DP 질문 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['n']:,} | {r['R']} | {r['ans']:,}원 | {r['bnb_ms']:.2f}ms | {r['bnb_nodes']:,} | "
                 f"{r['prep_ms']:.2f}+{r['pre_ms']:.2f}ms | {r['pre_nodes']:,} | {r['pre_left']:,} | {r['dpp_ms']:.1f}ms | "
                 f"{r['tab_ms']:.1f}ms | {r['q_ms']:.3f}ms |")
    L.append("")
    open(OUT, "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    main()
