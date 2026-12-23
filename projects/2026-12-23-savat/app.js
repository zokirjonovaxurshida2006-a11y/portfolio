"use strict";

const { example, money, receipt, plan, validate, limits, units } = Savat;
const $ = id => document.getElementById(id);
const key = "savat:v1";
const labels = ["#167b62", "#dd9236", "#8071c9", "#cb6675", "#397cc8", "#647e39"];
const pictures = new Map([
  ["guruch", "🍚"], ["sut", "🥛"], ["tuxum", "🥚"], ["kungaboqar yog‘i", "🌻"],
  ["olma", "🍎"], ["non", "🍞"], ["banan", "🍌"], ["sabzi", "🥕"], ["kartoshka", "🥔"],
  ["pomidor", "🍅"], ["choy", "🍵"], ["uzum", "🍇"], ["pishloq", "🧀"]
]);

function node(tag, cls = "", text = "") {
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = text;
  return el;
}

function icon(id) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", "#" + id);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}

function button(cls, label, action, symbol) {
  const el = node("button", cls);
  el.type = "button";
  el.setAttribute("aria-label", label);
  if (symbol) el.append(icon(symbol));
  el.onclick = action;
  return el;
}

function line(left, right, cls = "") {
  const row = node("div", "line " + cls);
  row.append(node("span", "", left), node("span", "", right));
  return row;
}

function storeName(i, name = state.stores[i].name) {
  const tag = node("span", "store", name);
  tag.style.setProperty("--dot", labels[i]);
  return tag;
}

let saved = true;
function load() {
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const data = JSON.parse(raw);
      validate(data);
      return data;
    }
  } catch {
    saved = false;
  }
  return example();
}

let state = load();
function commit(next, focusId) {
  validate(next);
  state = next;
  try {
    localStorage.setItem(key, JSON.stringify(next));
    saved = true;
  } catch {
    saved = false;
  }
  render();
  if (focusId) $(focusId)?.focus({ preventScroll: true });
}

function rowFor(item, i, best) {
  const box = node("div", "product grid");
  const title = button("product-name", item.name + " — tahrirlash", () => editItem(i));
  title.id = "item-" + i;
  const picture = node("span", "pic", pictures.get(item.name.toLowerCase()) || "");
  if (!picture.textContent) picture.append(icon("bag"));
  const details = node("span");
  details.append(node("b", "", item.name), node("small", "", "1 " + item.unit));
  title.append(picture, details, icon("edit"));

  const stepper = node("div", "stepper");
  function step(delta) {
    const id = (delta < 0 ? "minus-" : "plus-") + i;
    const btn = button("icon", item.name + (delta < 0 ? " kamaytirish" : " ko‘paytirish"), () => {
      const next = structuredClone(state);
      const qty = next.items[i].qty += delta;
      commit(next, qty === 1 ? "plus-" + i : qty === limits.qty ? "minus-" + i : id);
    }, delta < 0 ? "minus" : "plus");
    btn.id = id;
    btn.disabled = delta < 0 ? item.qty === 1 : item.qty === limits.qty;
    return btn;
  }
  stepper.append(step(-1), node("b", "", item.qty), step(1));
  box.append(title, stepper);
  item.prices.forEach((price, j) => {
    const selected = best?.choices[i] === j;
    const text = price === null ? "Mavjud emas" : money(price);
    const label = [item.name, state.stores[j].name, text, selected ? "tanlangan" : "", "tahrirlash"].filter(Boolean);
    const cell = button("price" + (selected ? " chosen" : ""), label.join(", "), () => editItem(i, j));
    cell.id = "price-" + i + "-" + j;
    const value = node("span", "", price === null ? "—" : money(price).split(" so")[0]);
    if (selected) value.prepend(icon("check"));
    cell.append(storeName(j), value);
    box.append(cell);
  });
  return box;
}

function renderTable(best) {
  const area = $("items");
  area.classList.toggle("wide", state.stores.length > 3);
  area.style.setProperty("--count", state.stores.length);
  const head = node("div", "grid table-head");
  head.append(node("span", "", "Nomi"), node("span", "", "Miqdor"));
  state.stores.forEach((shop, j) => {
    const cell = node("div");
    const fee = state.pickup ? "Olib ketish" : "+" + money(shop.fee);
    cell.append(storeName(j), node("small", "", fee));
    head.append(cell);
  });
  area.replaceChildren(head);
  state.items.forEach((item, i) => area.append(rowFor(item, i, best)));
  if (!state.items.length) area.replaceChildren(node("p", "empty", "Ro‘yxat bo‘sh. Birinchi mahsulotni qo‘shing."));
  $("number").textContent = state.items.length;
  $("add").disabled = state.items.length >= limits.items;
  $("clear").disabled = !state.items.length;
  $("legend").hidden = !state.items.length;
}

function renderComparison(single) {
  const list = $("compare");
  list.replaceChildren();
  list.parentElement.hidden = !state.items.length;
  const max = Math.max(1, ...single);
  single.forEach((total, j) => {
    const row = node("div", "compare-row");
    const track = node("div", "track");
    const fill = node("div");
    fill.style.width = 100 * total / max + "%";
    fill.style.background = labels[j];
    track.append(fill);
    row.append(storeName(j), track, node("span", "", total === null ? "To‘liq emas" : money(total)));
    list.append(row);
  });
}

function renderOrders({ best, savings, missing }) {
  const total = $("total");
  const orders = $("orders");
  total.replaceChildren(node("span", "", "Eng arzon reja"));
  orders.replaceChildren();
  $("save").disabled = !best;
  if (!best) {
    total.append(node("h2", "", "Hisob kutilmoqda"));
    orders.append(node("p", "empty", missing.length ?
      "Kamida bitta do‘kon narxini kiriting — " + missing.join(", ") + "." :
      "Mahsulot qo‘shsangiz, xarid rejasi shu yerda ko‘rinadi."));
    return;
  }
  const amount = node("h2", "", money(best.total));
  const message = savings === null ? "Bitta do‘konda to‘liq ro‘yxat yo‘q." :
    savings === 0 ? "Bitta do‘kondan olish qulay." : "Bitta do‘konga nisbatan " + money(savings) + " tejaladi.";
  total.append(amount, node("p", "saving", message));
  orders.append(line("Mahsulotlar", money(best.goods)), line("Yetkazish", money(best.delivery)));
  for (const order of best.orders) {
    const section = node("section", "order");
    const title = node("h3", "line");
    title.append(storeName(order.store), node("span", "", money(order.subtotal + order.fee)));
    section.append(title);
    for (const entry of order.lines) {
      const item = state.items[entry.item];
      section.append(line(item.name + " · " + item.qty + " " + item.unit, money(entry.amount)));
    }
    if (order.fee) section.append(line("Yetkazish", money(order.fee), "fee"));
    orders.append(section);
  }
}

function render() {
  const result = plan(state);
  document.querySelector('input[value="' + (state.pickup ? "pickup" : "delivery") + '"]').checked = true;
  renderTable(result.best);
  renderOrders(result);
  renderComparison(result.single);
  $("storage").textContent = saved ? "O‘zgarishlar shu brauzerda saqlanadi." :
    "Brauzer xotirasi ishlamadi. Rejani TXT qilib yuklab oling.";
  $("sample").textContent = "Dastlabki narxlar shartli. Haqiqiy narxlarni mahsulot nomi yoki narx ustiga bosib kiriting.";
}

function input(label, value, numeric = false, required = true) {
  const field = node("label", "field", label);
  const control = node("input");
  control.required = required;
  control.value = value ?? "";
  if (numeric) {
    control.type = "text";
    control.inputMode = "numeric";
    control.pattern = "[0-9 ]+";
    control.placeholder = required ? "0" : "Mavjud emas";
    control.maxLength = 14;
  } else control.maxLength = limits.name;
  field.append(control);
  return { field, control };
}

function number(control, optional = false) {
  const raw = control.value.replace(/ /g, "");
  if (!raw && optional) return null;
  if (!/^\d+$/.test(raw) || +raw > limits.money) {
    control.focus();
    throw new Error("0 dan 999 999 999 gacha butun son kiriting.");
  }
  return Number(raw);
}

const editor = $("editor");
const fields = $("fields");
function prepare(title, onSave) {
  $("title").textContent = title;
  $("error").textContent = "";
  $("delete").hidden = true;
  fields.replaceChildren();
  $("form").onsubmit = event => {
    event.preventDefault();
    try {
      const [next, target] = onSave();
      validate(next);
      editor.close();
      commit(next, target);
    } catch (err) {
      $("error").textContent = err.message;
    }
  };
}

function editItem(index, shop) {
  const item = state.items[index];
  const name = input("Mahsulot nomi", item?.name);
  const qty = input("Miqdor", item?.qty ?? 1, true);
  const unit = node("select");
  units.forEach(u => unit.append(new Option(u, u)));
  unit.value = item?.unit ?? "dona";
  const unitLabel = node("label", "field", "Birlik");
  unitLabel.append(unit);
  const prices = state.stores.map((s, j) => input(s.name + " · so‘m", item?.prices[j], true, false));

  prepare(item ? "Mahsulotni tahrirlash" : "Mahsulot qo‘shish", () => {
    const next = structuredClone(state);
    next.items[index] = {
      name: name.control.value.trim(), unit: unit.value, qty: number(qty.control),
      prices: prices.map(p => number(p.control, true))
    };
    return [next, "item-" + index];
  });
  const duo = node("div", "duo");
  duo.append(qty.field, unitLabel);
  fields.append(name.field, duo, node("p", "hint", "Bir birlik narxini kiriting. Mahsulot yo‘q bo‘lsa, katakni bo‘sh qoldiring."));
  prices.forEach(p => fields.append(p.field));
  $("delete").hidden = !item;
  $("delete").onclick = () => {
    if (!confirm(item.name + " ro‘yxatdan o‘chirilsinmi?")) return;
    const next = structuredClone(state);
    next.items.splice(index, 1);
    editor.close();
    commit(next, "add");
  };
  editor.showModal();
  (prices[shop]?.control ?? name.control).focus();
}

function editStores() {
  const draft = [];
  const list = node("div");
  const add = button("border", "Do‘kon qo‘shish", () => addRow(), "plus");
  add.append("Do‘kon qo‘shish");
  function refresh() {
    add.disabled = draft.length >= limits.stores;
    draft.forEach(r => { r.remove.disabled = draft.length === 1; });
  }
  function addRow(original = null) {
    const shop = state.stores[original];
    const name = input("Do‘kon nomi", shop?.name);
    const fee = input("Yetkazish · so‘m", shop?.fee ?? 0, true);
    const row = node("div", "duo shop-row");
    const remove = button("icon danger", (shop?.name || "Yangi do‘kon") + "ni olib tashlash", () => {
      draft.splice(draft.indexOf(record), 1);
      row.remove();
      refresh();
      add.focus();
    }, "trash");
    const record = { original, name, fee, remove };
    draft.push(record);
    row.append(name.field, fee.field, remove);
    list.append(row);
    refresh();
    if (!shop) name.control.focus();
  }
  prepare("Do‘konlar", () => {
    const stores = draft.map(r => ({ name: r.name.control.value.trim(), fee: number(r.fee.control) }));
    const items = state.items.map(item => ({
      ...item, prices: draft.map(r => r.original === null ? null : item.prices[r.original])
    }));
    const next = { stores, items, pickup: state.pickup };
    validate(next);
    const removed = state.stores.filter((_, i) => !draft.some(r => r.original === i));
    if (removed.length && !confirm("Ushbu do‘konlar va narxlari o‘chirilsinmi? " +
      removed.map(s => s.name).join(", "))) throw new Error("O‘zgarishlar hali saqlanmadi.");
    return [next, "shops"];
  });
  fields.append(node("p", "hint", "Har bir do‘kon uchun yetkazish haqi bir marta qo‘shiladi. Yangi do‘kon narxlarini mahsulotlar bo‘limida kiriting."), list, add);
  state.stores.forEach((_, i) => addRow(i));
  editor.showModal();
  draft[0].name.control.focus();
}

$("shops").onclick = editStores;
$("guide").onclick = () => $("info").showModal();
document.querySelectorAll(".close").forEach(btn => { btn.onclick = () => btn.closest("dialog").close(); });
$("add").onclick = () => editItem(state.items.length);
$("mode").onchange = event => commit({ ...state, pickup: event.target.value === "pickup" });
$("clear").onclick = () => {
  if (confirm("Barcha mahsulotlar o‘chirilsinmi? Do‘konlar saqlanadi.")) commit({ ...state, items: [] }, "add");
};
$("restore").onclick = () => {
  if (confirm("Hozirgi mahsulot va do‘konlar namuna bilan almashtirilsinmi?")) commit(example());
};
$("save").onclick = () => {
  const file = new Blob([receipt(state)], { type: "text/plain;charset=utf-8" });
  const a = node("a");
  a.href = URL.createObjectURL(file);
  a.download = "savat.txt";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
render();
