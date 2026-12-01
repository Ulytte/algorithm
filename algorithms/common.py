# -*- coding: utf-8 -*-
"""
세 알고리즘이 같이 쓰는 부분: 상품 데이터 읽기, 결과 형식, 해 검증.

문제 (웹 앱과 같다)
  상품 i 의 가격 c_i, 단백질 p_i, 사는 횟수 x_i (0, 1, 2, ...)
  단백질 합 >= R, 가격 합 <= B 를 만족하면서 가격 합을 최소화한다. (최소 비용 무한 배낭)

상품 데이터의 한 행 = 한 번에 사는 단위
  - 행사 없는 상품: 1행
  - 1+1 상품: 묶음 행(2개를 1개 값) + 낱개 행(1개)
  - 2+1 상품: 묶음 행(3개를 2개 값) + 낱개 행(1개, 2개)
  같은 상품의 낱개 행(promo 값이 있는 행)은 합쳐서 한 번만 쓴다.
  낱개를 여러 번 사면 묶음을 사는 것보다 싸질 수 없어서, 막아도 최저가는 변하지 않는다.

정수화: 단백질은 g 단위로 내린다 (9.9g -> 9g). 실제 단백질은 항상 계산값 이상이다.
"""
import csv
import math
import os
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "selected", "web_items.csv")   # 웹 앱의 items.json 과 같은 데이터
INF = float("inf")


@dataclass(frozen=True)
class Item:
    id: str            # item_id (행사 묶음 행은 '상품번호-개수')
    name: str
    price: int         # 이 행을 한 번 살 때 내는 돈
    protein: int       # g, 내림
    food_type: str = ""
    group: str = ""    # 같은 상품의 행끼리 같은 값
    promo: str = ""    # 낱개 행이면 그 행사("1+1"/"2+1"), 아니면 ""
    units: int = 1     # 받는 개수
    event: str = ""
    category: str = ""
    kcal: int = 0      # 화면 표시용 (조건에는 쓰지 않음)
    protein_raw: float = 0.0
    kcal_raw: float = 0.0
    carb: float = 0.0
    fat: float = 0.0
    sugar: float = 0.0
    sodium: float = 0.0


@dataclass
class Result:
    algo: str
    cost: Optional[int]                 # 예산 안에서 해를 못 찾으면 None
    items: List[Item] = field(default_factory=list)   # 같은 상품을 여러 번 사면 여러 번 들어간다
    protein: int = 0
    ops: int = 0                        # 연산 수: Greedy 비교 수 / DP 칸 계산 수 / B&B 방문 노드 수
    time_s: float = 0.0


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def load_items(path=DATA):
    items = []
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            p, k = float(r["protein_g"]), float(r["kcal"])
            items.append(Item(
                id=r["item_id"], name=r["cu_name"], price=int(float(r["price"])),
                protein=int(math.floor(p + 1e-9)), food_type=r.get("food_type", ""),
                group=r.get("group_id") or r["item_id"], promo=r.get("promo") or "",
                units=int(r.get("units") or 1), event=r.get("event", ""), category=r.get("category", ""),
                kcal=int(round(k)), protein_raw=p, kcal_raw=k,
                carb=_f(r.get("carb_g")), fat=_f(r.get("fat_g")),
                sugar=_f(r.get("sugar_g")), sodium=_f(r.get("sodium_mg"))))
    return items


def usable(items, B):
    """단백질이 0g 이거나 하나만 사도 예산을 넘는 행은 최적해에 들어갈 수 없어서 미리 뺀다."""
    return [it for it in items if it.protein > 0 and 0 < it.price <= B]


def by_ratio(items):
    """1g당 가격이 싼 순서. 같으면 원래 순서 (나눗셈 오차 없이 비교해도 결과가 같은 안정 정렬)."""
    return sorted(items, key=lambda it: it.price / it.protein)


def make(algo, chosen, B, ops, time_s):
    cost = sum(it.price for it in chosen) if chosen else None
    if cost is None or cost > B:
        return Result(algo, None, ops=ops, time_s=time_s)
    return Result(algo, cost, list(chosen), sum(it.protein for it in chosen), ops, time_s)


def check(res, R, B):
    """결과가 조건을 지키는지 처음부터 다시 계산한다."""
    if res.cost is None:
        return
    assert sum(it.price for it in res.items) == res.cost <= B, f"{res.algo}: 가격 오류"
    assert sum(it.protein for it in res.items) >= R, f"{res.algo}: 단백질 부족"
    partial = Counter(it.group for it in res.items if it.promo)
    assert all(n == 1 for n in partial.values()), f"{res.algo}: 행사 낱개를 두 번 삼"
