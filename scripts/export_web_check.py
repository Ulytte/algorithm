# -*- coding: utf-8 -*-
"""
웹 앱(web/algo.js)이 Python 과 같은 답을 내는지 확인하기 위한 기대값 만들기 -> web/check_data.json
web/check.html 을 열면(서버 필요) 브라우저에서 같은 조건으로 풀어 한 건씩 비교한다.

조건: 단백질 1~300g x 예산 10,000/30,000원, 종류·개수·뺀 상품을 바꾼 무작위 300건. 각각 상위 20개의 가격과 상품 id.
실행: python -I scripts/export_web_check.py
"""
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from algorithms import list_combos, load_items  # noqa: E402


def main():
    items = load_items()
    types = sorted({it.food_type for it in items})
    rnd, cases = random.Random(7), []

    slow = (0, None)

    def add(R, B, ts=None, Q=None, ex=()):
        nonlocal slow
        t = time.perf_counter()
        res = list_combos(items, R, B, 20, ts, Q, ex)
        slow = max(slow, (time.perf_counter() - t, str((R, B, Q))))
        cases.append([R, B, ts or types, Q or {}, list(ex), [[c, [it.id for it in x]] for c, x in res]])

    for B in (10_000, 30_000):
        for R in range(1, 301):
            add(R, B)
    for _ in range(300):
        ts = rnd.sample(types, rnd.randint(2, len(types)))
        Q = {t: rnd.randint(1, 2) for t in rnd.sample(ts, rnd.randint(0, 2))}
        add(rnd.randint(5, 100), rnd.choice([5000, 10_000, 15_000]), ts, Q, [it.id for it in rnd.sample(items, 100)])
    with open(os.path.join(ROOT, "web", "check_data.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(cases, f, ensure_ascii=False, separators=(",", ":"))
    print(len(cases), "건, 가장 오래 걸린 계산", round(slow[0], 1), "초", slow[1])


if __name__ == "__main__":
    main()
