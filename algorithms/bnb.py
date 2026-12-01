# -*- coding: utf-8 -*-
"""
B&B (분기 한정법)

1) 상품을 1g당 가격이 싼 순서로 정렬한다.
2) 깊이 우선으로 상품을 하나씩 더 담는다. 같은 상품을 다시 담을 수 있게, 다음 칸도 같은 번호부터 본다.
   (번호가 줄지 않는 순서로만 담으므로 같은 조합을 두 번 보지 않는다)
3) 하한: 부족한 단백질 d 를 남은 상품 중 1g당 가장 싼 값으로 채운다고 본 가격
     cost + d x (c_j / p_j)
   실제로는 쪼개 살 수 없으므로 어떤 조합도 이보다 쌀 수 없다.
   하한이 지금까지의 최저가 이상이거나 예산을 넘으면 버린다.
   정렬돼 있어서 j 에서 버리면 그 뒤도 모두 버릴 수 있다.

최적해를 보장한다. 최악의 시간은 지수이지만 하한이 잘 맞으면 빨리 끝난다.
"""
import time
from .common import by_ratio, make, usable


def bnb(items, R, B):
    t0 = time.perf_counter()
    order = by_ratio(usable(items, B))
    n = len(order)
    best, best_path, nodes = B + 1, None, 0            # 처음 상한 = 예산 (예산을 넘는 해는 필요 없다)
    path, used = [], set()

    def dfs(i, cost, d):
        nonlocal best, best_path, nodes
        nodes += 1
        if d <= 0:
            if cost < best:
                best, best_path = cost, path[:]
            return
        for j in range(i, n):
            it = order[j]
            if cost + d * it.price / it.protein >= best - 1e-9:
                break
            if it.promo:
                if it.group in used:                   # 행사 낱개는 한 번만
                    continue
                used.add(it.group)
            path.append(it)
            dfs(j, cost + it.price, d - it.protein)
            path.pop()
            if it.promo:
                used.discard(it.group)

    dfs(0, 0, R)
    return make("B&B", best_path or [], B, nodes, time.perf_counter() - t0)
