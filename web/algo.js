/* 편의점 단백질 조합: 분기 한정법(B&B). algorithms/combos.py 와 같은 방법이다.
   문제: 단백질 합 >= R, 가격 합 <= cap 인 조합을 최저가 순으로 K개. 같은 상품을 여러 개 담을 수 있다.
   상품: { id, price, p(단백질 g, 내림), type, g(같은 상품의 행끼리 같은 값), promo(행사 낱개 행이면 행사 이름), u(받는 개수) } */
(function (root) {
  "use strict";
  const INF = Infinity;
  const now = () => (typeof performance !== "undefined" ? performance.now() : Date.now());
  const shapeKey = (its) => its.map((it) => it.type + "|" + it.price + "|" + (it.u || 1)).sort().join("/");
  const qTypes = (Q) => Object.keys(Q || {}).filter((t) => Q[t] != null);

  // 상위 K개. 상품을 1g당 가격 순으로 정렬하고, 번호가 줄지 않는 순서로만 담는다(같은 번호를 다시 담으면 여러 개).
  // 하한: 부족한 단백질 d 를 남은 상품 중 1g당 가장 싼 값으로 채운 가격
  //       (개수를 정한 종류는 '모자란 개수 x 남은 그 종류의 최저가'와 비교해 큰 쪽)
  // 하한이 예산이나 K번째 가격을 넘으면 그 뒤 상품도 모두 버린다(정렬돼 있어서 하한이 줄지 않는다).
  // 행사 낱개 행은 상품마다 한 번만: 낱개를 여러 번 사도 묶음보다 싸질 수 없다.
  function topK(items, R, cap, K, Q, timeLimitMs) {
    const t0 = now();
    const qt = qTypes(Q), inQ = new Set(qt);
    const ratio = (it) => (it.p > 0 ? it.price / it.p : INF);
    const order = items.filter((it) => it.price > 0 && it.price <= cap && (it.p > 0 || inQ.has(it.type)));
    // 개수를 정한 종류를 먼저 (그 단백질을 다른 상품으로 채우는 값과의 차이가 작은 순), 나머지는 1g당 가격 순
    let rho = order.reduce((m, it) => (inQ.has(it.type) ? m : Math.min(m, ratio(it))), INF);
    if (rho === INF) rho = 0;
    const sortKey = (it) => (inQ.has(it.type) ? it.price - rho * it.p : ratio(it));
    order.sort((a, b) => {
      const x = inQ.has(a.type) ? 0 : 1, y = inQ.has(b.type) ? 0 : 1;
      if (x !== y) return x - y;
      const u = sortKey(a), v = sortKey(b);
      return u === v ? 0 : u < v ? -1 : 1;
    });
    const bestRatio = new Array(order.length + 1).fill(INF); // 남은 상품 중 1g당 최저가
    for (let i = order.length - 1; i >= 0; i--) bestRatio[i] = Math.min(bestRatio[i + 1], ratio(order[i]));
    const n = order.length;
    const suf = {}, cnt = {};
    qt.forEach((t) => {
      cnt[t] = 0; suf[t] = new Array(n + 1).fill(INF);
      for (let i = n - 1; i >= 0; i--) suf[t][i] = Math.min(suf[t][i + 1], order[i].type === t ? order[i].price : INF);
    });
    // 남은 상품 중 개수를 안 정한 종류의 1g당 최저가
    const free = new Array(n + 1).fill(INF), memo = new Map();
    for (let i = n - 1; i >= 0; i--) free[i] = Math.min(free[i + 1], inQ.has(order[i].type) ? INF : ratio(order[i]));
    // 종류 t 하나를 담는 값 - 그 단백질을 다른 상품으로 채우는 값 (최소)
    function extra(t, j) {
      const key = t + "|" + j;
      if (!memo.has(key)) {
        let m = INF;
        for (let i = j; i < n; i++) if (order[i].type === t) m = Math.min(m, order[i].price - free[j] * order[i].p);
        memo.set(key, m);
      }
      return memo.get(key);
    }
    const found = [], seen = new Set(), path = [], used = new Set(), STOP = {};
    let nodes = 0, stopped = false;
    const limit = () => (found.length < K ? cap : Math.min(cap, found[K - 1].cost - 1)); // 가격은 정수
    function lower(j, cost, d) {
      const lb = d > 0 ? d * bestRatio[j] : 0;
      let lq = 0, lm = 0, lack = false;
      for (const t of qt) if (cnt[t] < Q[t]) { lack = true; lq += (Q[t] - cnt[t]) * suf[t][j]; }
      if (lack && d > 0 && free[j] < INF) { // 개수를 채울 상품 + 나머지 단백질을 함께 본 하한
        lm = d * free[j];
        for (const t of qt) if (cnt[t] < Q[t]) lm += (Q[t] - cnt[t]) * extra(t, j);
      }
      return cost + Math.max(lb, lq, lm);
    }
    function record(cost, d) {
      if (cost > limit()) return;
      // 군더더기 없는 조합만: 하나를 빼도 목표를 채우면 세지 않는다 (개수를 정한 종류는 뺄 수 없으니 제외)
      if (path.some((it) => !inQ.has(it.type) && d + it.p <= 0)) return;
      const key = shapeKey(path);
      if (seen.has(key)) return;
      let i = found.length;
      while (i > 0 && (found[i - 1].cost > cost || (found[i - 1].cost === cost && found[i - 1].items.length > path.length))) i--;
      found.splice(i, 0, { cost, items: path.slice(), protein: R - d, key });
      seen.add(key);
      if (found.length > K) seen.delete(found.pop().key);
    }
    function dfs(i, cost, d) {
      nodes++;
      if (nodes % 5000 === 0 && now() - t0 > timeLimitMs) throw STOP;
      if (d <= 0 && qt.every((t) => cnt[t] === Q[t])) return record(cost, d);
      for (let j = i; j < n; j++) {
        const it = order[j], fixed = inQ.has(it.type), lb = lower(j, cost, d);
        if (lb === INF || lb > limit() + 1e-6) break; // 1e-6: 소수 오차로 딱 맞는 조합을 버리지 않게
        if (fixed ? cnt[it.type] >= Q[it.type] : d <= 0) continue;
        if (it.promo) {
          if (used.has(it.g)) continue;
          used.add(it.g);
        }
        if (fixed) cnt[it.type]++;
        path.push(it);
        dfs(j, cost + it.price, d - it.p);
        path.pop();
        if (fixed) cnt[it.type]--;
        if (it.promo) used.delete(it.g);
      }
    }
    try { dfs(0, 0, R); } catch (e) { if (e === STOP) stopped = true; else throw e; }
    return { combos: found, nodes, stopped, time: now() - t0,
      note: stopped ? "계산 시간 제한에 걸려 순위가 정확하지 않을 수 있어요" : "" };
  }

  // 조합의 상품 하나를 '같은 종류·같은 가격·같은 개수'의 다른 상품으로 바꿔도 조건을 지키는 후보
  function addAlternatives(combo, cand, R, Q) {
    const inQ = new Set(qTypes(Q));
    const ok = (its) => {
      const p = its.reduce((s, it) => s + it.p, 0);
      return p >= R && its.every((it) => inQ.has(it.type) || p - it.p < R);
    };
    combo.alts = combo.items.map((it, idx) => cand.filter((c) =>
      c.type === it.type && c.price === it.price && (c.u || 1) === (it.u || 1) && c.id !== it.id &&
      !(c.promo && combo.items.some((x, j) => j !== idx && x.promo && x.g === c.g)) &&
      ok(combo.items.map((x, j) => (j === idx ? c : x)))));
    return combo;
  }

  // 종류·뺀 상품·개수를 반영한 상위 K개 + 없을 때 이유
  function listCombos(items, types, R, cap, K, Q, opts) {
    opts = opts || {};
    const T = new Set(types), ex = new Set(opts.excluded || []), ms = opts.timeLimitMs || 4000;
    const pool = items.filter((it) => T.has(it.type) && !ex.has(it.id));
    const res = topK(pool, R, cap, K, Q, ms);
    res.reasons = [];
    const cand = pool.filter((it) => it.price > 0 && it.price <= cap);
    res.combos.forEach((c) => addAlternatives(c, cand, R, Q));
    if (res.combos.length) return res;
    if (res.stopped) { res.reasons.push("조건이 복잡해 시간 안에 찾지 못했어요. 종류나 개수를 줄여 보세요."); return res; }
    const won = (v) => v.toLocaleString("ko-KR");
    for (const t of qTypes(Q)) if (!cand.some((it) => it.type === t)) res.reasons.push(`${t}에서 예산 안에 쓸 수 있는 상품이 없어요.`);
    if (res.reasons.length) return res;
    if (qTypes(Q).length) {
      const free = topK(pool, R, cap, 1, {}, ms);
      if (free.combos.length) {
        res.reasons.push(`개수 조건을 빼면 ${won(free.combos[0].cost)}원 조합이 있어요. 정한 개수로는 나머지 조건을 함께 맞출 수 없어요.`);
        return res;
      }
    }
    const best = topK(pool, R, INF, 1, Q, ms);
    if (best.combos.length) {
      res.cheapest = best.combos[0].cost;
      res.reasons.push(`예산을 빼면 가장 싼 조합이 ${won(res.cheapest)}원이라, ${won(cap)}원 안에는 조합이 없어요.`);
    } else if (best.stopped) res.reasons.push("조건이 복잡해 시간 안에 확인하지 못했어요. 종류나 개수를 줄여 보세요.");
    else res.reasons.push("고른 종류에는 단백질이 있는 상품이 없어요.");
    return res;
  }

  root.Algo = { topK, addAlternatives, listCombos };
})(typeof self !== "undefined" ? self : globalThis);
