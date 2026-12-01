# -*- coding: utf-8 -*-
"""
Greedy (탐욕 알고리즘)

아직 부족한 단백질이 d 일 때, '부족한 단백질 1g을 채우는 가격' = 가격 / min(단백질, d) 이
가장 싼 상품을 하나 산다. 목표를 채울 때까지 되풀이한다. 한 번 고른 것은 되돌리지 않는다.

시간: 한 번 고를 때 상품 n개를 다 보므로 O(n x 고른 횟수). 고른 횟수는 R 이하.
한계: 최적이 아닐 수 있고, 예산 안에 해가 있어도 못 찾을 수 있다.
"""
import time
from .common import make, usable


def greedy(items, R, B):
    t0 = time.perf_counter()
    cand = usable(items, B)
    chosen, used, d, ops = [], set(), R, 0
    while d > 0:
        best, key = None, None
        for it in cand:
            if it.promo and it.group in used:          # 행사 낱개는 한 번만
                continue
            ops += 1
            k = (it.price / min(it.protein, d), it.price)
            if key is None or k < key:
                best, key = it, k
        if best is None:
            return make("Greedy", [], B, ops, time.perf_counter() - t0)
        chosen.append(best)
        d -= best.protein
        if best.promo:
            used.add(best.group)
    return make("Greedy", chosen, B, ops, time.perf_counter() - t0)
