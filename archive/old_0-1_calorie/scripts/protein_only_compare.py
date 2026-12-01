# -*- coding: utf-8 -*-
"""
단백질만 조건인 문제에서 B&B보다 나은 방법 찾기 (예산 고정)

문제: 상품마다 0개 또는 1개. 단백질 합 >= R, 가격 합 <= 예산 B(고정), 가격 합 최소.
      (열량 조건 없음. 단백질은 g 내림 정수 — algorithms/common.py 와 같은 규칙)

비교하는 방법
  1) B&B (기존 bnb.py, 열량 조건을 끈 것)
  2) B&B + 전처리   : 쓸모없는 상품을 먼저 지우고(아래), 정렬은 한 번만 해 두고 여러 질문에 재사용
  3) 단백질 DP      : dp[p] = 단백질 p(R에서 자름)를 만드는 최소 가격. 질문마다 O(n·R)
  4) 예산 DP (추천) : best[c] = 가격 c 이하로 얻는 최대 단백질. 예산이 고정이라 표를 한 번만 만들면
                     어떤 R이든 표를 한 번 훑어서 답한다. 만들기 O(n·B/g), 질문 O(B/g)  (g = 가격 최대공약수 10원)

전처리 (2번에서 사용, 모두 최적해를 버리지 않는 안전한 규칙)
  a) 단백질 0g 상품 삭제        : 가격만 늘린다
  b) 예산보다 비싼 상품 삭제     : 어떤 해에도 못 들어간다
  c) 상한 UB 보다 비싼 상품 삭제 : UB = 이미 찾은 해의 가격. 그보다 비싼 상품이 든 조합은 UB를 못 이긴다
  d) 혼자 R을 채우는 상품은 가장 싼 하나만 : 그런 상품이 든 최적해는 그 상품 하나뿐이다(가격이 양수)

실행: python -I scripts/protein_only_compare.py
"""
import os
import random
import statistics
import sys
import time
from bisect import bisect_left, bisect_right

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from algorithms import load_items, bnb  # noqa: E402

DATA = os.path.join(ROOT, "data", "selected", "experiment_items.csv")
BUDGET = 10_000
QUERIES = [20, 40, 60, 100, 150]          # 팀 테스트 입력 (단백질 g)
INF = float("inf")


# ---------------------------------------------------------------- 1) 기존 B&B
def run_bnb_plain(items, R, B):
    r = bnb(items, R, 0, 10 ** 9, time_limit=120)    # 열량 조건 끔 (0 ~ 아주 큰 값)
    if r.cost is None or r.cost > B:
        return None, [], r.nodes
    return r.cost, [it.id for it in r.items], r.nodes


# ---------------------------------------------------------------- 2) B&B + 전처리
class Prepared:
    """정렬을 한 번만 해 두고 여러 R 질문에 재사용한다."""

    def __init__(self, items, B):
        base = [it for it in items if it.protein > 0 and it.price <= B]          # a), b)
        self.B = B
        self.by_ratio = sorted(base, key=lambda it: it.price / it.protein)      # 1g당 가격 순 (탐색·하한용)
        self.by_price = sorted(base, key=lambda it: it.price)                   # 가격 순 (UB로 자르기용)
        self.prices = [it.price for it in self.by_price]

    def greedy_ub(self, R):
        """빠른 상한: 1g당 싼 순으로 R을 채운 가격, 그리고 혼자 R을 채우는 가장 싼 상품 중 작은 쪽"""
        best, combo = INF, None
        p = c = 0
        chosen = []
        for it in self.by_ratio:
            chosen.append(it); p += it.protein; c += it.price
            if p >= R:
                break
        if p >= R:
            best, combo = c, chosen
        for it in self.by_price:                       # 가격 순이라 처음 만나는 것이 가장 싼 것
            if it.protein >= R:
                if it.price < best:
                    best, combo = it.price, [it]
                break
        return best, combo

    def solve(self, R):
        ub, combo = self.greedy_ub(R)
        if ub > self.B:
            ub, combo = self.B + 1, None                # 예산을 넘는 해는 의미 없음
        # c) UB 이상 가격 상품 삭제 (같은 가격 해는 이미 갖고 있음), d) 혼자 R 채우는 상품 삭제(UB에 반영됨)
        cut = bisect_left(self.prices, ub)
        keep = {id(it) for it in self.by_price[:cut] if it.protein < R}
        order = [it for it in self.by_ratio if id(it) in keep]
        n = len(order)
        P = [0] * (n + 1); C = [0] * (n + 1)
        for i, it in enumerate(order):
            P[i + 1] = P[i] + it.protein; C[i + 1] = C[i] + it.price
        best = [ub, combo]
        path = []
        nodes = [0]

        def lb(i, cost, p):                             # 분수 배낭 하한
            d = R - p
            m = bisect_left(P, P[i] + d, lo=i + 1)
            if m > n:
                return INF
            last = order[m - 1]
            return cost + (C[m - 1] - C[i]) + (P[i] + d - P[m - 1]) * last.price / last.protein

        def dfs(i, cost, p):
            nodes[0] += 1
            if p >= R:
                if cost < best[0]:
                    best[0], best[1] = cost, list(path)
                return
            if i == n or lb(i, cost, p) >= best[0]:
                return
            it = order[i]
            path.append(it); dfs(i + 1, cost + it.price, p + it.protein); path.pop()
            dfs(i + 1, cost, p)

        sys.setrecursionlimit(max(sys.getrecursionlimit(), n + 1000))
        dfs(0, 0, 0)
        if best[1] is None or best[0] > self.B:
            return None, [], nodes[0], n
        return best[0], [it.id for it in best[1]], nodes[0], n


# ---------------------------------------------------------------- 3) 단백질 DP (질문마다)
def dp_protein(items, R, B):
    its = [it for it in items if it.protein > 0 and it.price <= B]
    dp = [INF] * (R + 1); dp[0] = 0
    take = []                                        # 상품별로 좋아진 칸과 이전 칸
    for it in its:
        p, c = min(it.protein, R), it.price
        ch = {}
        for q in range(R, -1, -1):                   # 큰 칸부터: 같은 상품을 두 번 쓰지 않게
            if dp[q] + c < dp[min(R, q + p)] and dp[q] < INF:
                t = min(R, q + p)
                # q 가 t 보다 작으므로 이번 상품 처리 중 dp[q] 는 아직 안 바뀐 값이다 (t > q 일 때)
                ch[t] = (q, dp[t]); dp[t] = dp[q] + c
        take.append(ch)
    if dp[R] > B:
        return None, []
    chosen, t = [], R
    for it, ch in zip(reversed(its), reversed(take)):
        if t in ch and t != 0:
            q, _ = ch[t]; chosen.append(it.id); t = q
    return dp[R], chosen


# ---------------------------------------------------------------- 4) 예산 DP (표 한 번, 질문은 훑기만)
class BudgetTable:
    def __init__(self, items, B, unit=10):
        its = [it for it in items if it.protein > 0 and it.price <= B]
        self.items, self.unit = its, unit
        W = B // unit
        best = [0] * (W + 1)                         # best[w] = 가격 w*unit 이하로 얻는 최대 단백질
        self.took = []                               # 상품별로 좋아진 w 목록 (역추적용)
        for it in its:
            w0, p = it.price // unit, it.protein
            ch = []
            for w in range(W, w0 - 1, -1):           # 큰 w 부터: 0/1 (같은 상품 두 번 금지)
                v = best[w - w0] + p
                if v > best[w]:
                    best[w] = v; ch.append(w)
            self.took.append(set(ch))
        self.best = best

    def query(self, R):
        w = bisect_left_monotone(self.best, R)
        if w is None:
            return None, []
        cost, chosen = w * self.unit, []
        for it, ch in zip(reversed(self.items), reversed(self.took)):
            if w in ch:
                chosen.append(it.id); w -= it.price // self.unit
        return cost, chosen


def bisect_left_monotone(best, R):
    """best 는 w 가 커질수록 줄지 않는다(가격 '이하' 정의). R 이상이 처음 되는 w 를 이진 탐색."""
    lo, hi = 0, len(best)
    while lo < hi:
        mid = (lo + hi) // 2
        if best[mid] >= R:
            hi = mid
        else:
            lo = mid + 1
    return lo if lo < len(best) else None


# ---------------------------------------------------------------- 검산·측정
def verify(items, ids, cost, R, B):
    if cost is None:
        return
    by = {it.id: it for it in items}
    assert len(ids) == len(set(ids))
    assert sum(by[i].price for i in ids) == cost, ("가격 합", cost)
    assert sum(by[i].protein for i in ids) >= R and cost <= B


def timed(fn, rep=5):
    ts, out = [], None
    for _ in range(rep):
        t0 = time.perf_counter(); out = fn(); ts.append(time.perf_counter() - t0)
    return out, statistics.median(ts) * 1000


def synthetic(items, k, seed=0):
    """합성 데이터: 실제 상품을 k배로 복제하고 가격을 ±20% 흔든다(10원 단위). 상품 수가 늘었을 때 시험용. 실제 상품 아님."""
    rng = random.Random(seed)
    out = []
    for j in range(k):
        for it in items:
            price = max(10, int(round(it.price * rng.uniform(0.8, 1.2) / 10)) * 10)
            out.append(it.__class__(**{**it.__dict__, "id": f"{it.id}#{j}", "price": price}))
    return out


def run(items, label, rep=5, plain=True):
    print(f"\n== {label}: 상품 {len(items):,}개, 예산 {BUDGET:,}원")
    prep, t_prep = timed(lambda: Prepared(items, BUDGET), rep)
    table, t_table = timed(lambda: BudgetTable(items, BUDGET), max(1, rep // 2))
    print(f"   준비: 정렬 {t_prep:.1f}ms (한 번) · 예산 DP 표 {t_table:.1f}ms (한 번, {len(table.best):,}칸)")
    print("   R    | 정답    | B&B(기존)          | B&B+전처리 (남은 상품)    | 단백질DP  | 예산DP 질문")
    for R in QUERIES:
        a, ta = (timed(lambda: run_bnb_plain(items, R, BUDGET), rep) if plain else ((None, [], 0), float("nan")))
        b, tb = timed(lambda: prep.solve(R), rep)
        c, tc = timed(lambda: dp_protein(items, R, BUDGET), max(1, rep // 2))
        d, td = timed(lambda: table.query(R), rep)
        costs = {b[0], c[0], d[0]} | ({a[0]} if plain else set())
        assert len(costs) == 1, (R, a[0], b[0], c[0], d[0])
        for cost, ids in ((b[0], b[1]), (c[0], c[1]), (d[0], d[1])) + (((a[0], a[1]),) if plain else ()):
            verify(items, ids, cost, R, BUDGET)
        ans = "해 없음" if b[0] is None else f"{b[0]:,}원"
        pa = f"{ta:8.2f}ms {a[2]:>7,}노드" if plain else "      (생략)       "
        print(f"   {R:>4} | {ans:>7} | {pa} | {tb:7.2f}ms {b[2]:>6,}노드 ({b[3]:>5,}) | {tc:7.1f}ms | {td:6.3f}ms")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    items = load_items(DATA)
    run(items, "실제 데이터")
    run(synthetic(items, 10), "합성 x10 (실제 상품 아님)", rep=3)
    run(synthetic(items, 100), "합성 x100 (실제 상품 아님)", rep=1, plain=False)


if __name__ == "__main__":
    main()
