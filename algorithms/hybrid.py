# -*- coding: utf-8 -*-
"""
단백질만 조건인 문제의 추천 알고리즘: B&B + 전처리, 노드가 너무 많으면 DP로 바꾼다(안전장치).

문제: 상품마다 0개 또는 1개. 단백질 합 >= R, 가격 합 <= 예산 B, 가격 합 최소. (열량 조건 없음)

순서
  0) 준비(한 번만): 단백질 0g·예산 초과 상품 삭제, 1g당 가격 순과 가격 순으로 정렬
  1) 상한 UB: 1g당 싼 순으로 R을 채운 가격, 혼자 R을 채우는 가장 싼 상품 중 작은 쪽
  2) 전처리: UB 이상 가격 상품 삭제, 혼자 R을 채우는 상품 삭제(UB에 이미 반영) — 최적해를 버리지 않는다
  3) B&B: 1g당 싼 순 깊이 우선 탐색, 분수 배낭 하한(누적합 + 이진 탐색)으로 가지치기
  4) 안전장치: 방문 노드가 node_limit을 넘으면 B&B를 멈추고, 2)에서 남은 상품으로 단백질 DP를 푼다
     단백질 DP: dp[q] = 단백질 q(R에서 자름)를 만드는 최소 가격, O(남은 상품 수 x R) — 시간이 보장된다

B&B 는 보통 매우 빠르지만 최악은 지수 시간이고, DP 는 늘 O(n·R) 이다. 둘을 합쳐
'보통은 B&B 속도, 최악이어도 DP 시간'이 되게 한다.
"""
import time
from bisect import bisect_left
from dataclasses import dataclass, field
from typing import List, Optional

INF = float("inf")


@dataclass
class HybridResult:
    cost: Optional[int]            # 최저 가격 (해가 없으면 None)
    items: list = field(default_factory=list)
    method: str = ""               # "B&B" 또는 "DP(안전장치)"
    nodes: int = 0                 # B&B 방문 노드 수
    left: int = 0                  # 전처리 뒤 남은 상품 수
    time_s: float = 0.0


class ProteinSolver:
    """정렬을 한 번 해 두고 여러 R 에 재사용한다."""

    def __init__(self, items, budget):
        base = [it for it in items if it.protein > 0 and it.price <= budget]
        self.B = budget
        self.by_ratio = sorted(base, key=lambda it: it.price / it.protein)   # 1g당 가격 순
        self.by_price = sorted(base, key=lambda it: it.price)                # 가격 순
        self.prices = [it.price for it in self.by_price]

    # ---------------------------------------------------------------- 1) 상한
    def _upper(self, R):
        best, combo, p, c, chosen = INF, None, 0, 0, []
        for it in self.by_ratio:
            chosen.append(it); p += it.protein; c += it.price
            if p >= R:
                best, combo = c, chosen
                break
        for it in self.by_price:                 # 가격 순이라 처음 만나는 것이 가장 싸다
            if it.protein >= R:
                if it.price < best:
                    best, combo = it.price, [it]
                break
        if best > self.B:
            return self.B + 1, None              # 예산 넘는 해는 의미 없음
        return best, combo

    # ---------------------------------------------------------------- 전체
    def solve(self, R, node_limit=100_000):
        t0 = time.perf_counter()
        ub, combo = self._upper(R)
        cut = bisect_left(self.prices, ub)                                  # 2) UB 이상 가격 삭제
        keep = {id(it) for it in self.by_price[:cut] if it.protein < R}     #    혼자 R 채우는 상품 삭제
        order = [it for it in self.by_ratio if id(it) in keep]
        cost, chosen, nodes, ok = self._bnb(order, R, ub, combo, node_limit)
        method = "B&B"
        if not ok:                                                          # 4) 안전장치
            cost, chosen = self._dp(order, R, ub, combo)
            method = "DP(안전장치)"
        if chosen is None or cost > self.B:
            cost, chosen = None, []
        return HybridResult(cost, list(chosen), method, nodes, len(order), time.perf_counter() - t0)

    # ---------------------------------------------------------------- 3) B&B (반복문 DFS, 재귀 깊이 걱정 없음)
    def _bnb(self, order, R, ub, combo, node_limit):
        n = len(order)
        P = [0] * (n + 1); C = [0] * (n + 1)                                # 누적합
        for i, it in enumerate(order):
            P[i + 1] = P[i] + it.protein; C[i + 1] = C[i] + it.price
        best_cost, best_chain, best_combo = ub, None, combo

        def lower(i, cost, p):                                              # 분수 배낭 하한
            target = P[i] + R - p
            m = bisect_left(P, target, lo=i + 1)
            if m > n:
                return INF
            last = order[m - 1]
            return cost + (C[m - 1] - C[i]) + (target - P[m - 1]) * last.price / last.protein

        stack = [(0, 0, 0, None)]                 # (다음 상품 번호, 가격, 단백질, 고른 상품 사슬)
        nodes = 0
        while stack:
            i, cost, p, chain = stack.pop()
            nodes += 1
            if nodes > node_limit:
                return None, None, nodes - 1, False                         # 한도 초과 -> DP 로
            if p >= R:
                if cost < best_cost:
                    best_cost, best_chain, best_combo = cost, chain, None
                continue
            if i == n or lower(i, cost, p) >= best_cost:
                continue
            it = order[i]
            stack.append((i + 1, cost, p, chain))                           # 안 고름 (나중에)
            stack.append((i + 1, cost + it.price, p + it.protein, (it, chain)))  # 고름 (먼저)
        if best_chain is not None:
            best_combo = []
            while best_chain:
                best_combo.append(best_chain[0]); best_chain = best_chain[1]
        return best_cost, best_combo, nodes, True

    # ---------------------------------------------------------------- 4) 단백질 DP
    @staticmethod
    def _dp(order, R, ub, combo):
        dp = [INF] * (R + 1); dp[0] = 0
        changes = []                              # 상품별로 바뀐 칸: {칸: 이전 칸}
        for it in order:
            p, c, ch = min(it.protein, R), it.price, {}
            for q in range(R - 1, -1, -1):        # 큰 칸부터: 같은 상품 두 번 금지 (dp[R]은 출발점이 아님)
                if dp[q] == INF:
                    continue
                t = min(R, q + p)
                if dp[q] + c < dp[t]:
                    dp[t] = dp[q] + c; ch[t] = q
            changes.append(ch)
        if dp[R] >= ub:                           # DP 가 UB 를 못 이기면 UB 해가 답
            return ub, combo
        chosen, t = [], R
        for it, ch in zip(reversed(order), reversed(changes)):
            if t in ch:
                chosen.append(it); t = ch[t]
                if t == 0:
                    break
        return dp[R], chosen
