# -*- coding: utf-8 -*-
"""
단백질만 조건인 실험 입력 10개 만들기 -> tests/protein_inputs.json

문제: 상품마다 0개 또는 1개. 단백질 합 >= R, 가격 합 <= 10,000원(고정), 가격 합 최소.
  A세트: 상품 1,315개 전체 고정, 단백질 R만 바꾼다.
  B세트: 단백질 R 고정, 카테고리(웹 앱 16종류)를 단계마다 더해 상품 수를 늘린다.
         앞 단계 상품은 다음 단계에 그대로 들어 있다(누적). 순서: 고단백 식사 -> 나머지 식사 -> 단백질 간식 -> 과자·기타식품 -> 음료·아이스크림
정답은 예산 DP와 B&B+전처리(scripts/protein_only_compare.py)로 구하고 둘이 같은지 확인한다.

실행: python -I scripts/make_protein_inputs.py
"""
import json
import os
import csv
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from algorithms import load_items                                  # noqa: E402
from protein_only_compare import Prepared, BudgetTable, verify     # noqa: E402

DATA = os.path.join(ROOT, "data", "selected", "experiment_items.csv")
OUT = os.path.join(ROOT, "tests", "protein_inputs.json")
BUDGET = 10_000
A_R = [20, 40, 60, 100, 150]
B_STEPS = [["닭가슴살·육가공", "계란·두부", "참치·수산", "도시락"],
           ["김밥·삼각김밥", "샌드위치·햄버거", "샐러드", "라면·면·떡볶이", "밥·죽"],
           ["우유·두유·요거트", "단백질음료·식품", "견과·안주"],
           ["과자·빵", "기타식품"],
           ["기타음료", "아이스크림"]]
B_R = int(sys.argv[1]) if len(sys.argv) > 1 else 60


def solve(items, R):
    c1, ids1, _, _ = Prepared(items, BUDGET).solve(R)
    c2, ids2 = BudgetTable(items, BUDGET).query(R)
    assert c1 == c2, (R, len(items), c1, c2)
    verify(items, ids1, c1, R, BUDGET); verify(items, ids2, c2, R, BUDGET)
    return c1, ids1


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    items = load_items(DATA)
    by = {it.id: it for it in items}
    ftype = {r["item_id"]: r["food_type"] for r in csv.DictReader(open(DATA, encoding="utf-8-sig"))}  # 웹 앱 종류

    cases = []
    for k, R in enumerate(A_R, 1):
        c, ids = solve(items, R)
        cases.append({"id": f"A{k}", "n": len(items), "protein_min_g": R, "items": "all", "optimal_cost": c,
                      "combo": [by[i].name for i in ids]})
    cats = []
    for k, step in enumerate(B_STEPS, 1):
        cats += step
        sub = [it for it in items if ftype[it.id] in cats]
        c, ids = solve(sub, B_R)
        cases.append({"id": f"B{k}", "n": len(sub), "protein_min_g": B_R, "items": {"food_type": list(cats)}, "optimal_cost": c,
                      "combo": [by[i].name for i in ids]})
    for c in cases:
        print(c["id"], c["n"], c["protein_min_g"], c["optimal_cost"], " + ".join(c["combo"]))

    meta = {"data": "data/selected/experiment_items.csv", "budget": BUDGET,
            "rule": "단백질 합 >= protein_min_g, 가격 합 <= budget, 상품은 0개 또는 1개, 가격 합 최소 (열량 조건 없음)",
            "integer_rule": "단백질은 g 단위 내림 (algorithms/common.py load_items)",
            "category_note": "B세트 items.food_type 에 든 종류(CSV food_type 열)의 상품만 쓴다",
            "budget_note": "예산 10,000원은 웹 앱 기본값을 따른 가정값 [제안]"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "cases": cases}, f, ensure_ascii=False, indent=1)
    print("저장:", OUT)


if __name__ == "__main__":
    main()
