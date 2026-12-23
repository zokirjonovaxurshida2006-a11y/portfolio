/* Pure integer arithmetic, shared by the offline page and Node tests. */
(function (root) {
  "use strict";
  const limits = { stores: 6, items: 40, qty: 99, money: 999999999, name: 36 };
  const units = ["dona", "kg", "l", "quti", "paket"];
  const integer = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;

  function checkNames(rows, what) {
    const names = new Set();
    for (const row of rows) {
      const name = row?.name;
      if (typeof name !== "string" || !name.trim() || name.length > limits.name || /[\x00-\x1f]/.test(name)) {
        throw new Error(what + " nomi 1–36 belgidan iborat bo‘lsin.");
      }
      const k = name.trim().toLowerCase().replace(/\s+/g, " ");
      if (names.has(k)) throw new Error(what + " nomi takrorlangan. Boshqa nom tanlang.");
      names.add(k);
    }
  }

  function validate(data) {
    if (!Array.isArray(data?.stores) || !integer(data.stores.length, 1, limits.stores))
      throw new Error("1–6 ta do‘kon kiriting.");
    if (!Array.isArray(data.items) || data.items.length > limits.items)
      throw new Error("40 tagacha mahsulot qo‘shish mumkin.");
    if (typeof data.pickup !== "boolean") throw new Error("Xarid usulini tanlang.");
    checkNames(data.stores, "Do‘kon");
    checkNames(data.items, "Mahsulot");
    for (const store of data.stores) {
      if (!integer(store.fee, 0, limits.money)) throw new Error("Yetkazish haqini tekshiring.");
    }
    for (const item of data.items) {
      if (!units.includes(item.unit) || !integer(item.qty, 1, limits.qty))
        throw new Error("Miqdor 1 dan 99 gacha butun son bo‘lsin.");
      if (!Array.isArray(item.prices) || item.prices.length !== data.stores.length ||
          item.prices.some(p => p !== null && !integer(p, 0, limits.money)))
        throw new Error("Narxlarni butun so‘mda kiriting.");
    }
  }

  function plan(data) {
    validate(data);
    const { stores, items, pickup } = data;
    const missing = items.filter(item => item.prices.every(p => p === null)).map(item => item.name);
    const single = stores.map((store, j) => {
      if (!items.length || items.some(item => item.prices[j] === null)) return null;
      return items.reduce((s, item) => s + item.prices[j] * item.qty, pickup ? 0 : store.fee);
    });
    const available = single.filter(x => x !== null);
    const bestSingle = available.length ? Math.min(...available) : null;
    const result = { missing, single, bestSingle, best: null, savings: null };
    if (!items.length || missing.length) return result;

    // For a fixed set of shops every item can be assigned independently.
    // Enumerating all subsets also covers every possible combination of fees.
    for (let mask = 1; mask < 1 << stores.length; mask++) {
      const orders = new Map();
      const choices = [];
      let goods = 0;
      let delivery = 0;
      for (const [i, item] of items.entries()) {
        let chosen = -1;
        for (const [j, price] of item.prices.entries()) {
          if (!(mask & (1 << j)) || price === null) continue;
          if (chosen === -1 || price < item.prices[chosen]) chosen = j;
        }
        if (chosen === -1) break;
        if (!orders.has(chosen)) {
          const fee = pickup ? 0 : stores[chosen].fee;
          orders.set(chosen, { store: chosen, lines: [], subtotal: 0, fee });
          delivery += fee;
        }
        const amount = item.qty * item.prices[chosen];
        const order = orders.get(chosen);
        order.lines.push({ item: i, amount });
        order.subtotal += amount;
        goods += amount;
        choices.push(chosen);
      }
      if (choices.length !== items.length) continue;
      const total = goods + delivery;
      const prev = result.best;
      if (!prev || total < prev.total || (total === prev.total && orders.size < prev.orders.length)) {
        result.best = {
          total, delivery, goods, choices,
          orders: [...orders.values()].sort((a, b) => a.store - b.store)
        };
      }
    }
    if (bestSingle !== null) result.savings = bestSingle - result.best.total;
    return result;
  }

  function example() {
    return {
      pickup: false,
      stores: [{ name: "Sahro", fee: 8000 }, { name: "Yaproq", fee: 6000 }, { name: "Marjon", fee: 12000 }],
      items: [
        { name: "Guruch", unit: "kg", qty: 3, prices: [14500, 20500, 18000] },
        { name: "Sut", unit: "l", qty: 2, prices: [14500, 10500, 12000] },
        { name: "Tuxum", unit: "quti", qty: 1, prices: [26000, 18000, 25000] },
        { name: "Kungaboqar yog‘i", unit: "l", qty: 2, prices: [18200, 19900, 17500] },
        { name: "Olma", unit: "kg", qty: 2, prices: [13000, 16500, 15000] }
      ]
    };
  }

  const money = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " so‘m";

  function receipt(data) {
    const { best, savings } = plan(data);
    if (!best) throw new Error("Xarid rejasini tuzish uchun narxlar yetarli emas.");
    const lines = ["Savat — xarid rejasi", data.pickup ? "Olib ketish" : "Yetkazib berish"];
    for (const order of best.orders) {
      lines.push("", data.stores[order.store].name);
      for (const line of order.lines) {
        const item = data.items[line.item];
        lines.push("[ ] " + item.name + " · " + item.qty + " " + item.unit + " × " +
          money(item.prices[order.store]) + " = " + money(line.amount));
      }
      lines.push("Yetkazish — " + money(order.fee), "Do‘kon jami — " + money(order.subtotal + order.fee));
    }
    lines.push("", "Mahsulotlar — " + money(best.goods), "Yetkazish — " + money(best.delivery),
      "Jami — " + money(best.total));
    if (savings !== null) lines.push("Bitta do‘konga nisbatan tejash — " + money(savings));
    return lines.join("\n") + "\n";
  }

  const api = { plan, validate, example, money, receipt, limits, units };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Savat = api;
})(globalThis);
