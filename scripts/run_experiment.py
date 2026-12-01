# -*- coding: utf-8 -*-
"""
Greedy / DP / B&B 비교 실험 (웹 앱과 같은 문제·같은 데이터, 예산 10,000원)

  실험 A: 상품 전체, 단백질 목표 20 / 40 / 60 / 100 / 150 g
  실험 B: 단백질 60 g, 상품 종류를 넓혀 가며 (B1 -> B5)
  실험 C: 상품 전체, 단백질 목표 1 ~ 300 g 전부 (정확도)
시간: 정렬과 후보 거르기를 포함해 한 번 푸는 시간. 31번 돌린 중앙값 (참고용, 컴퓨터마다 다름).
      세 알고리즘을 번갈아 돌려 한쪽에만 유리한 순간이 없게 한다.
연산 수: 컴퓨터와 상관없다. Greedy 비교 수 / DP 칸 계산 수 / B&B 방문 노드 수 (서로 단위가 다르다).

실행: python -I scripts/run_experiment.py  ->  results/experiment.json, results/experiment.md, tests/test_inputs.json
"""
import json
import os
import platform
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from algorithms import bnb, check, dp, greedy, load_items  # noqa: E402

B = 10_000
REP = 31
STEPS = [["닭가슴살·육가공", "계란·두부", "참치·수산", "도시락"],
         ["김밥·삼각김밥", "샌드위치·햄버거", "샐러드", "라면·면·떡볶이", "밥·죽"],
         ["우유·두유·요거트", "단백질음료·식품", "견과·안주"],
         ["과자·빵", "기타식품"],
         ["기타음료", "아이스크림"]]
ALGOS = [("Greedy", greedy), ("DP", dp), ("B&B", bnb)]


def products(items):
    return len({it.group for it in items})


def solve(items, R):
    times = {name: [] for name, _ in ALGOS}
    last = {}
    for _ in range(REP):
        for name, fn in ALGOS:
            r = fn(items, R, B)
            times[name].append(r.time_s * 1000)
            last[name] = r
    assert last["DP"].cost == last["B&B"].cost
    out = {}
    for name, _ in ALGOS:
        r = last[name]
        check(r, R, B)
        combo = {}
        for it in r.items:
            combo[it.name] = combo.get(it.name, 0) + 1
        out[name] = dict(cost=r.cost, protein=r.protein, ops=r.ops, ms=round(statistics.median(times[name]), 3), combo=combo)
    return out


def row(cid, items, R, types):
    r = dict(id=cid, products=products(items), rows=len(items), R=R, types=types, **solve(items, R))
    print(cid, r["products"], R, {k: (r[k]["cost"], r[k]["ops"], r[k]["ms"]) for k, _ in ALGOS})
    return r


def won(c):
    return "못 찾음" if c is None else f"{c:,}원"


def table(rows):
    s = ["| 입력 | 상품 수 | R(g) | Greedy 가격 | 최저가 (DP = B&B) | 최저가 조합 | Greedy 비교 수 | DP 칸 계산 수 | B&B 노드 수 | Greedy ms | DP ms | B&B ms |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        g, d, b = r["Greedy"], r["DP"], r["B&B"]
        combo = ", ".join(n + (f" x{k}" if k > 1 else "") for n, k in b["combo"].items())
        s.append(f"| {r['id']} | {r['products']:,} | {r['R']} | {won(g['cost'])} | {won(d['cost'])} | {combo} "
                 f"| {g['ops']:,} | {d['ops']:,} | {b['ops']:,} | {g['ms']:.2f} | {d['ms']:.2f} | {b['ms']:.2f} |")
    return "\n".join(s)


def main():
    items = load_items()
    all_types = sorted({it.food_type for it in items})
    assert sorted(sum(STEPS, [])) == all_types
    a = [row(f"A{i}", items, R, "all") for i, R in enumerate((20, 40, 60, 100, 150), 1)]
    b, types = [], []
    for i, step in enumerate(STEPS, 1):
        types = types + step
        b.append(row(f"B{i}", [it for it in items if it.food_type in types], 60, list(types)))
    c, worst = dict(feasible=0, greedy_optimal=0, greedy_worse=0, greedy_fail=0, max_R=0, bnb_nodes_max=0), (0, None)
    ratios, nodes = [], []
    for R in range(1, 301):
        g, d, n = greedy(items, R, B), dp(items, R, B), bnb(items, R, B)
        assert d.cost == n.cost
        nodes.append(n.ops)
        if d.cost is None:
            continue
        c["feasible"] += 1
        c["max_R"] = R
        if g.cost is None:
            c["greedy_fail"] += 1
            continue
        c["greedy_optimal" if g.cost == d.cost else "greedy_worse"] += 1
        ratios.append(g.cost / d.cost)
        worst = max(worst, (g.cost / d.cost, R))
    c.update(greedy_mean_ratio=round(statistics.mean(ratios), 4), greedy_worst_ratio=round(worst[0], 4), greedy_worst_R=worst[1],
             bnb_nodes_median=statistics.median(nodes), bnb_nodes_max=max(nodes))
    print("C", c)
    meta = dict(budget=B, repeat=REP, python=platform.python_version(), products=products(items), rows=len(items),
                note="시간은 i5-1340P 노트북 측정값(참고용)")
    with open(os.path.join(ROOT, "results", "experiment.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(meta=meta, A=a, B=b, C=c), f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "tests", "test_inputs.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump([dict(id=r["id"], protein_min_g=r["R"], budget=B, types=r["types"], optimal_cost=r["DP"]["cost"],
                        optimal_combo=r["B&B"]["combo"]) for r in a + b], f, ensure_ascii=False, indent=1)
    md = ["# Greedy / DP / B&B 비교 실험", "",
          f"웹 앱과 같은 문제와 데이터다. 상품 {meta['products']:,}개(행사 낱개·묶음 행을 나누면 {meta['rows']:,}행), 예산 {B:,}원, 같은 상품 여러 개 허용, 칼로리 조건 없음.", "",
          f"시간은 {REP}번의 중앙값(i5-1340P 노트북, Python {meta['python']}, 참고용). 연산 수는 컴퓨터와 상관없지만 알고리즘마다 단위가 다르다.", "",
          "## 실험 A: 단백질 목표를 늘릴 때", "", table(a), "", "## 실험 B: 상품 범위를 넓힐 때 (R = 60g)", "", table(b), "",
          "B1 → B5 는 개수뿐 아니라 상품 종류 구성도 함께 바뀐다. 개수만의 영향으로 해석하지 않는다.", "",
          "## 실험 C: 단백질 1~300g 전부", "",
          f"- 예산 안에 해가 있는 목표: {c['feasible']}개 (최대 {c['max_R']}g)",
          f"- Greedy: 최적 {c['greedy_optimal']}개, 최적보다 비쌈 {c['greedy_worse']}개, 해가 있는데 못 찾음 {c['greedy_fail']}개",
          f"- Greedy 가격 / 최저가: 평균 {c['greedy_mean_ratio']}배, 최악 {c['greedy_worst_ratio']}배 (R = {c['greedy_worst_R']}g)",
          f"- B&B 방문 노드: 중앙값 {c['bnb_nodes_median']:g}, 최대 {c['bnb_nodes_max']:,}",
          "- DP 와 B&B 의 최저가는 300개 모두 같다.", ""]
    with open(os.path.join(ROOT, "results", "experiment.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md))


if __name__ == "__main__":
    main()
