# -*- coding: utf-8 -*-
"""
정확성 검증

1) 작은 무작위 입력 1,000건: DP, B&B, 조합 목록(list_combos)을 완전탐색과 비교
2) 실제 데이터 R = 1~300, 예산 10,000원 / 30,000원: DP 와 B&B 와 list_combos 의 최저가가 같은지
   Greedy 는 해를 냈다면 조건을 지키고 최적보다 싸지 않아야 한다.

실행: python -I tests/test_algorithms.py
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from algorithms import Item, bnb, check, dp, greedy, list_combos, load_items  # noqa: E402
from algorithms.combos import shape                                          # noqa: E402


def random_items(rnd):
    """행사 없음 / 1+1 / 2+1 상품을 섞은 작은 입력 (상품 1~4개)"""
    out = []
    for g in range(rnd.randint(1, 4)):
        c, p, t = rnd.randint(2, 9) * 100, rnd.randint(0, 11), f"T{rnd.randint(0, 1)}"
        kind = rnd.choice(["", "1+1", "2+1"])
        rows = {"": [(1, c, "")], "1+1": [(2, c, ""), (1, c, "1+1")],
                "2+1": [(3, 2 * c, ""), (1, c, "2+1"), (2, 2 * c, "2+1")]}[kind]
        for u, price, promo in rows:
            out.append(Item(f"{g}-{u}", f"상품{g}x{u}", price, p * u, t, f"g{g}", promo, u))
    return out


def brute(items, R, B, q):
    """예산 안의 모든 다중집합. 돌려주는 것: 최저가, 군더더기 없는 조합의 모양 -> 가격"""
    best, shapes, path = None, {}, []

    def go(i, cost, p):
        nonlocal best
        if p >= R and q is None and (best is None or cost < best):
            best = cost
        if p >= R and (q is None or sum(x.food_type == "T0" for x in path) == q) \
                and all((q is not None and x.food_type == "T0") or p - x.protein < R for x in path):
            shapes[shape(path)] = cost
        for j in range(i, len(items)):
            x = items[j]
            is_q = q is not None and x.food_type == "T0"
            if cost + x.price > B or (x.protein == 0 and not is_q):
                continue
            if x.promo and any(y.promo and y.group == x.group for y in path):
                continue
            if is_q and sum(y.food_type == "T0" for y in path) >= q:
                continue
            path.append(x)
            go(j, cost + x.price, p + x.protein)
            path.pop()

    go(0, 0, 0)
    return best, shapes


def small(cases=1000, seed=2026):
    rnd = random.Random(seed)
    feas = g_opt = g_worse = g_fail = 0
    for t in range(cases):
        items, R, B = random_items(rnd), rnd.randint(1, 25), rnd.randint(5, 20) * 100
        best, shapes = brute(items, R, B, None)
        g, d, b = greedy(items, R, B), dp(items, R, B), bnb(items, R, B)
        for r in (g, d, b):
            check(r, R, B)
        assert d.cost == best and b.cost == best, f"{t}: 완전탐색 {best} DP {d.cost} B&B {b.cost}"
        q = rnd.choice([None, 1, 2, 3])
        ref = shapes if q is None else brute(items, R, B, q)[1]
        mine = list_combos(items, R, B, 10 ** 6, Q={} if q is None else {"T0": q})
        assert {shape(x): c for c, x in mine} == ref, f"{t}: 조합 목록 불일치"
        if best is not None:
            feas += 1
            if g.cost is None:
                g_fail += 1
            elif g.cost == best:
                g_opt += 1
            else:
                assert g.cost > best
                g_worse += 1
    print(f"작은 입력 {cases}건: DP·B&B·조합 목록이 완전탐색과 모두 같음 (해가 있는 경우 {feas}건)")
    print(f"  Greedy: 최적 {g_opt}, 최적보다 비쌈 {g_worse}, 해가 있는데 못 찾음 {g_fail}")


def real():
    items = load_items()
    n = 0
    for B in (10_000, 30_000):
        for R in range(1, 301):
            g, d, b = greedy(items, R, B), dp(items, R, B), bnb(items, R, B)
            for r in (g, d, b):
                check(r, R, B)
            top = list_combos(items, R, B, 1)
            assert d.cost == b.cost == (top[0][0] if top else None), (R, B, d.cost, b.cost)
            assert g.cost is None or g.cost >= d.cost
            n += 1
    print(f"실제 데이터 {n}건: DP = B&B = 조합 목록 최저가")


if __name__ == "__main__":
    small()
    real()
    print("모두 통과")
