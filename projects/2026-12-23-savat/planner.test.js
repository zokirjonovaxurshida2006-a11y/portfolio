"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { plan, example, receipt, money, limits } = require("./planner.js");

function cart(fees, prices, qty = []) {
  return {
    pickup: false,
    stores: fees.map((fee, i) => ({ name: "S" + i, fee })),
    items: prices.map((p, i) => ({ name: "X" + i, unit: "dona", qty: qty[i] ?? 1, prices: p }))
  };
}

// Independent oracle for small baskets: enumerate assignments, not store subsets.
function exhaustive(data) {
  let best = null;
  function visit(i, goods, shops) {
    if (i === data.items.length) {
      const total = [...shops].reduce((v, j) => v + (data.pickup ? 0 : data.stores[j].fee), goods);
      if (!best || best.total > total || (best.total === total && shops.size < best.count))
        best = { total, count: shops.size };
      return;
    }
    const item = data.items[i];
    item.prices.forEach((price, j) => {
      if (price !== null) visit(i + 1, goods + price * item.qty, new Set([...shops, j]));
    });
  }
  visit(0, 0, new Set());
  return best;
}

test("sample splits across two shops and beats all single-shop baskets", () => {
  const { best, single, savings } = plan(example());
  assert.deepEqual(single, [168900, 179300, 180000]);
  assert.deepEqual(best.choices, [0, 1, 1, 0, 0]);
  assert.deepEqual([best.goods, best.delivery, best.total, savings], [144900, 14000, 158900, 10000]);
});

test("pickup needs no fees and can change the optimal assignment", () => {
  const { best } = plan({ ...example(), pickup: true });
  assert.equal(best.total, 143500);
  assert.equal(best.orders.length, 3);
  assert.equal(best.delivery, 0);
});

test("one fee per used shop, including repeated purchases", () => {
  const { best } = plan(cart([100, 300], [[10, 20], [10, 5]], [4, 2]));
  assert.equal(best.total, 160);
  assert.deepEqual(best.choices, [0, 0]);
});

test("ties prefer fewer shops, then a reproducible ordering", () => {
  const { best } = plan(cart([5, 5], [[1, 6], [6, 1]]));
  assert.equal(best.total, 12);
  assert.deepEqual(best.choices, [0, 0]);
});

test("missing offers can require multiple stores without a savings baseline", () => {
  const result = plan(cart([5, 7], [[10, null], [null, 20]]));
  assert.equal(result.best.total, 42);
  assert.equal(result.savings, null);
  assert.equal(result.bestSingle, null);
});

test("unavailable item prevents a misleading partial total", () => {
  const x = cart([0], [[8], [null]]);
  assert.equal(plan(x).best, null);
  assert.deepEqual(plan(x).missing, ["X1"]);
  assert.throws(() => receipt(x));
});

test("zero price differs from unavailable", () => {
  const r = plan(cart([80, 10], [[null, 0]]));
  assert.equal(r.best.total, 10);
  assert.equal(r.savings, 0);
});

test("empty basket has no order", () => {
  assert.equal(plan(cart([3000], [])).best, null);
});

test("duplicate or empty names and mismatched columns rejected", () => {
  for (const name of [" ", " s0 ", "S0"]) {
    const x = cart([0, 1], [[1, 1]]);
    x.stores[1].name = name;
    assert.throws(() => plan(x));
  }
  assert.throws(() => plan(cart([1, 2], [[5]])));
  assert.throws(() => plan(cart([], [])));
  assert.throws(() => plan(cart(Array(7).fill(1), [])));
});

test("invalid numeric input never becomes a free offer", () => {
  for (const x of [NaN, Infinity, -1, "0", 1.1, undefined, limits.money + 1]) {
    assert.throws(() => plan(cart([1], [[x]])));
    assert.throws(() => plan(cart([x], [[1]])));
  }
  for (const q of [0, -1, 100, 1.5]) assert.throws(() => plan(cart([1], [[1]], [q])));
});

test("maximum basket stays within exact integers", () => {
  const x = cart(Array(6).fill(limits.money), Array(40).fill(Array(6).fill(limits.money)), Array(40).fill(99));
  const { best } = plan(x);
  assert.equal(best.total, (40 * 99 + 1) * limits.money);
  assert.ok(Number.isSafeInteger(best.total));
  x.items.push({ name: "Extra", qty: 1, prices: Array(6).fill(1), unit: "kg" });
  assert.throws(() => plan(x));
});

test("TXT contains totals, every item once, and no unused shop", () => {
  const data = example();
  const before = structuredClone(data);
  const text = receipt(data);
  assert.equal(text.match(/^\[ \]/gm).length, data.items.length);
  assert.ok(text.includes("Guruch · 3 kg × 14 500 so‘m = 43 500 so‘m"));
  assert.ok(text.includes("Jami — " + money(158900)));
  assert.ok(!text.includes("Marjon"));
  assert.deepEqual(data, before);
});

test("500 deterministic baskets match an exhaustive search", () => {
  let seed = 23;
  const rand = n => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return Math.floor(seed * n / 2 ** 32);
  };
  for (let i = 0; i < 500; i++) {
    const fees = Array.from({ length: 1 + rand(4) }, () => rand(20));
    const costs = Array.from({ length: 1 + rand(6) }, () => fees.map(() => rand(5) ? rand(15) : null));
    const data = cart(fees, costs, costs.map(() => 1 + rand(4)));
    data.pickup = rand(2) === 1;
    const { best } = plan(data);
    assert.deepEqual(best && { total: best.total, count: best.orders.length }, exhaustive(data), "case " + i);
    if (best) {
      const ordersTotal = best.orders.reduce((n, o) => n + o.subtotal + o.fee, 0);
      assert.equal(ordersTotal, best.total);
      const ids = best.orders.flatMap(o => o.lines.map(l => l.item)).sort((a, b) => a - b);
      assert.deepEqual(ids, data.items.map((_, k) => k));
    }
  }
});
