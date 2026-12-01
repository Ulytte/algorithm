# -*- coding: utf-8 -*-
"""
웹 앱의 조합 목록 (web/algo.js 의 topK 와 같은 방법)

예산 안의 조합을 최저가 순으로 K개 찾는다. B&B 의 '지금까지의 최저가' 대신 'K번째로 싼 가격'으로 자른다.
  - types   : 먹을 종류 (None 이면 전체)
  - Q       : {종류: 개수} 그 종류에서 정확히 그만큼(행 수)
  - excluded: 뺄 상품 id
조합은 어느 하나를 빼도 단백질이 모자라는 것만 센다(군더더기 없음). 개수를 정한 종류의 상품은 빼 보지 않는다.
종류·가격·받는 개수가 모두 같은 조합은 하나로 묶는다 (웹에서 '바꿔 담기'로 보여준다).
"""
from .common import INF


def shape(items):
    return tuple(sorted((it.food_type, it.price, it.units) for it in items))


def list_combos(items, R, B, K=20, types=None, Q=None, excluded=()):
    Q = {t: n for t, n in (Q or {}).items() if n is not None}
    excluded = set(excluded)
    cand = [it for it in items if (types is None or it.food_type in types) and it.id not in excluded
            and 0 < it.price <= B and (it.protein > 0 or it.food_type in Q)]
    ratio = [it.price / it.protein if it.protein else INF for it in cand]
    # 개수를 정한 종류를 먼저 (그 단백질을 다른 상품으로 채우는 값과의 차이가 작은 순), 나머지는 1g당 가격 순
    rho = min((r for r, it in zip(ratio, cand) if it.food_type not in Q), default=0)
    rho = 0 if rho == INF else rho
    idx = sorted(range(len(cand)), key=lambda i: (0, cand[i].price - rho * cand[i].protein)
                 if cand[i].food_type in Q else (1, ratio[i]))
    order = [cand[i] for i in idx]
    rat = [ratio[i] for i in idx]
    n = len(order)
    best = [INF] * (n + 1)                              # 남은 상품 중 1g당 최저가
    for i in range(n - 1, -1, -1):
        best[i] = min(best[i + 1], rat[i])
    qt = list(Q)
    suf = {t: [INF] * (n + 1) for t in qt}              # 남은 그 종류 상품의 최저가
    for t in qt:
        for i in range(n - 1, -1, -1):
            suf[t][i] = min(suf[t][i + 1], order[i].price if order[i].food_type == t else INF)
    free = [INF] * (n + 1)                              # 남은 상품 중 개수를 안 정한 종류의 1g당 최저가
    for i in range(n - 1, -1, -1):
        free[i] = min(free[i + 1], rat[i] if order[i].food_type not in Q else INF)
    memo = {}

    def extra(t, j):                                    # 종류 t 하나를 담는 값 - 그 단백질을 다른 상품으로 채우는 값 (최소)
        if (t, j) not in memo:
            memo[t, j] = min((it.price - free[j] * it.protein for it in order[j:] if it.food_type == t), default=INF)
        return memo[t, j]

    cnt = {t: 0 for t in qt}
    found, seen, path, used = [], set(), [], set()

    def limit():
        return B if len(found) < K else min(B, found[K - 1][0] - 1)           # 가격은 정수

    def lower(j, cost, d):
        lb_p = d * best[j] if d > 0 else 0
        lb_q, lb_m, lack = 0, d * free[j] if d > 0 else 0, False
        for t in qt:
            if cnt[t] < Q[t]:
                lack = True
                lb_q += (Q[t] - cnt[t]) * suf[t][j]
        if lack and d > 0 and free[j] < INF:            # 개수를 채울 상품 + 나머지 단백질을 함께 본 하한
            lb_m += sum((Q[t] - cnt[t]) * extra(t, j) for t in qt if cnt[t] < Q[t])
        else:
            lb_m = 0
        return cost + max(lb_p, lb_q, lb_m)

    def record(cost, d):
        if cost > limit() or any(it.food_type not in Q and d + it.protein <= 0 for it in path):
            return
        key = shape(path)
        if key in seen:
            return
        pos = len(found)
        while pos and (found[pos - 1][0], len(found[pos - 1][1])) > (cost, len(path)):
            pos -= 1
        found.insert(pos, (cost, path[:]))
        seen.add(key)
        if len(found) > K:
            seen.discard(shape(found.pop()[1]))

    def dfs(i, cost, d):
        if d <= 0 and all(cnt[t] == Q[t] for t in qt):
            return record(cost, d)
        for j in range(i, n):
            it = order[j]
            if lower(j, cost, d) > limit() + 1e-6:      # 1e-6: 소수 오차로 딱 맞는 조합을 버리지 않게
                break
            fixed = it.food_type in Q
            if (cnt[it.food_type] >= Q[it.food_type]) if fixed else d <= 0:
                continue
            if it.promo:
                if it.group in used:
                    continue
                used.add(it.group)
            if fixed:
                cnt[it.food_type] += 1
            path.append(it)
            dfs(j, cost + it.price, d - it.protein)
            path.pop()
            if fixed:
                cnt[it.food_type] -= 1
            if it.promo:
                used.discard(it.group)

    dfs(0, 0, R)
    return found
