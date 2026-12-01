# -*- coding: utf-8 -*-
"""
DP (동적 계획법)

dp[q] = 단백질을 q g 이상 채우는 최소 가격
dp[0] = 0,  dp[q] = min( dp[max(0, q - p_i)] + c_i )   (모든 상품 i)

같은 상품을 여러 번 살 수 있으므로 dp[q - p_i] 에 이미 상품 i 가 들어 있어도 된다.
시간 O(nR), 공간 O(R). 최적해를 보장한다 (dp[R] > B 이면 예산 안에 해가 없다).
"""
import time
from .common import INF, make, usable


def dp(items, R, B):
    t0 = time.perf_counter()
    # 단백질이 많은 행부터 보면, 값이 같을 때 낱개 여러 번보다 묶음이 먼저 선택된다
    cand = sorted(usable(items, B), key=lambda it: -it.protein)
    val, pick = [0] + [INF] * R, [None] * (R + 1)
    for q in range(1, R + 1):
        best, who = INF, None
        for it in cand:
            v = val[q - it.protein if q > it.protein else 0] + it.price
            if v < best:
                best, who = v, it
        val[q], pick[q] = best, who
    chosen, q = [], R
    while q > 0 and pick[q] is not None:               # 고른 상품 되짚기
        chosen.append(pick[q])
        q = max(0, q - pick[q].protein)
    return make("DP", chosen, B, len(cand) * R, time.perf_counter() - t0)
