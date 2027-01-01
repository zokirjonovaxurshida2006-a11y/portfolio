"use strict";

const $ = id => document.getElementById(id);
const types = [...document.querySelectorAll(".palette button")];
const initialHint = $("hint").textContent;
const historyStack = [];
let rows, index, cursor, anchor, edge, messageTimer;
let unsaved = false;

function sample() {
  return [
    ["O‘zbekiston poytaxti Toshkent shahridir.", [["O‘zbekiston", "LOC"], ["Toshkent", "LOC"]]],
    ["15-may kuni Samarqand shahrida «Ziyo Lab» jamoasi robototexnika ko‘rgazmasini ochadi.",
      [["15-may", "DATE"], ["Samarqand", "LOC"], ["Ziyo Lab", "ORG"]]],
    ["Dilnoza va Akmal yangi loyihani taqdim etishdi."],
    ["«Orzu Tech» jamoasi Farg‘ona vodiysiga yo‘l oldi."],
    ["Ko‘rgazma 20-iyun kuni yakunlanadi."],
    ["Тадбир Бухоро шаҳрида ўтказилди."]
  ].map(([text, items = []], i) => {
    const entities = items.map(([value, label]) => {
      const start = [...text.slice(0, text.indexOf(value))].length;
      return { start, end: start + [...value].length, label };
    });
    return Belgi.row({ text, entities, reviewed: i === 0 });
  });
}

function element(tag, text, css) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (css) el.className = css;
  return el;
}

function notify(message) {
  clearTimeout(messageTimer);
  $("status").textContent = message;
  messageTimer = setTimeout(() => { $("status").textContent = ""; }, 3200);
}

function load(data, example) {
  rows = data;
  historyStack.length = 0;
  unsaved = false;
  $("source").textContent = example ? "Namuna" : "Mening matnim";
  $("rows").replaceChildren();
  $("jump").replaceChildren();
  rows.forEach((item, i) => {
    const btn = element("button");
    btn.tabIndex = -1;
    btn.append(element("b"), element("span", item.text));
    btn.onclick = () => {
      show(i);
      focusWord();
    };
    $("rows").append(btn);
    $("jump").add(new Option("", i));
    updateRow(i);
  });
  show(Math.max(0, rows.findIndex(r => !r.reviewed)));
}

function updateRow(i) {
  const item = rows[i], btn = $("rows").children[i];
  const prefix = (i + 1) + ". " + (item.reviewed ? "Tasdiqlandi. " : "");
  btn.setAttribute("aria-label", prefix + item.text);
  btn.firstChild.textContent = item.reviewed ? "✓" : i + 1;
  btn.firstChild.classList.toggle("done", item.reviewed);
  $("jump").options[i].text = prefix + item.text;
}

function show(i) {
  if (i < 0 || i >= rows.length) return;
  const previous = $("rows").querySelector("[aria-current]");
  if (previous) {
    previous.removeAttribute("aria-current");
    previous.tabIndex = -1;
  }
  const nav = $("rows"), btn = nav.children[i];
  btn.setAttribute("aria-current", "true");
  btn.tabIndex = 0;
  const top = btn.getBoundingClientRect().top - nav.getBoundingClientRect().top;
  if (top < 0 || top + btn.offsetHeight > nav.clientHeight) nav.scrollTop += top;
  index = i;
  cursor = 0;
  anchor = edge = null;
  $("jump").value = index;
  const count = rows.filter(r => r.reviewed).length;
  $("count").textContent = count + " / " + rows.length + " tasdiqlandi";
  $("progress").max = rows.length;
  $("progress").value = count;
  $("current").textContent = (i + 1) + "-gap";
  $("prev").disabled = i === 0;
  $("next").disabled = i === rows.length - 1;
  $("back").disabled = !historyStack.length;
  const reviewed = rows[i].reviewed;
  $("state").textContent = reviewed ? "Tasdiqlandi" : "Tahrirda";
  $("state").classList.toggle("done", reviewed);
  $("approve").disabled = reviewed;
  $("approve").querySelector("span").textContent = reviewed ? "Tasdiqlangan" :
    count === rows.length - 1 ? "Tasdiqlash" : "Tasdiqlash va o‘tish";
  renderSentence();
}

function renderSentence() {
  const { text, tokens, entities } = rows[index];
  const sentence = $("sentence");
  sentence.replaceChildren();
  tokens.forEach(({ value, gap, start }, i) => {
    const word = element("button", value);
    const entity = entities.find(e => e.start <= start && start < e.end);
    if (entity) {
      word.dataset.label = entity.label;
      word.title = Belgi.labels[entity.label];
      word.setAttribute("aria-label", value + ", " + word.title);
    }
    word.onclick = event => {
      if (event.shiftKey && anchor === null) anchor = cursor;
      if (anchor !== null && (event.shiftKey || (anchor === edge && i !== anchor))) {
        edge = i;
      } else if (anchor !== null && i >= Math.min(anchor, edge) && i <= Math.max(anchor, edge)) {
        anchor = edge = null;
      } else if (entity) {
        anchor = tokens.findIndex(t => t.start === entity.start);
        edge = tokens.findIndex(t => t.end === entity.end);
      } else {
        anchor = edge = i;
      }
      cursor = i;
      paintSelection();
    };
    sentence.append(gap, word);
  });
  $("total").textContent = entities.length;
  $("list").replaceChildren();
  if (!entities.length) $("list").append(element("p", "Bu gapga hali belgi qo‘yilmagan."));
  const chars = [...text];
  for (const e of entities) {
    const entry = element("div", undefined, "entry");
    const chip = element("span", Belgi.labels[e.label], "chip");
    chip.dataset.label = e.label;
    chip.prepend(types.find(t => t.dataset.label === e.label).firstChild.cloneNode(true));
    const value = chars.slice(e.start, e.end).join("");
    const remove = element("button", undefined, "plain");
    remove.append($("reset").firstChild.cloneNode(true));
    remove.title = value + " belgisini o‘chirish";
    remove.setAttribute("aria-label", remove.title);
    remove.onclick = () => {
      const rest = entities.filter(other => other !== e);
      change({ ...rows[index], entities: rest, reviewed: false });
      focusWord();
    };
    entry.append(chip, element("strong", value), element("code", `[${e.start}, ${e.end})`), remove);
    $("list").append(entry);
  }
  paintSelection();
}

function paintSelection() {
  const low = Math.min(anchor, edge), high = Math.max(anchor, edge);
  Array.from($("sentence").children).forEach((word, i) => {
    word.tabIndex = i === cursor ? 0 : -1;
    word.setAttribute("aria-pressed", anchor !== null && i >= low && i <= high);
  });
  $("reset").disabled = anchor === null;
  $("hint").textContent = anchor === null ? initialHint :
    low === high ? "Belgi turini tanlang yoki birikmaning ikkinchi chetini bosing." :
      "Oraliq tanlandi. Pastdan belgi turini tanlang.";
}

function focusWord() {
  $("sentence").children[cursor].focus();
}

function change(next, destination = index) {
  historyStack.push({ index, previous: rows[index] });
  if (historyStack.length > 100) historyStack.shift();
  rows[index] = next;
  unsaved = true;
  updateRow(index);
  const oldCursor = cursor;
  const same = destination === index;
  show(destination);
  if (same) {
    cursor = oldCursor;
    paintSelection();
  }
}

function apply(label) {
  if (anchor === null) return notify("Avval gapdan so‘z yoki birikma tanlang.");
  const item = rows[index];
  try {
    const next = Belgi.annotate(item, anchor, edge, label);
    if (JSON.stringify(item.entities) === JSON.stringify(next.entities)) {
      return notify(label ? "Bu belgi allaqachon qo‘yilgan." : "Tanlovda belgi yo‘q.");
    }
    change(next);
    focusWord();
  } catch (error) {
    notify(error.message);
  }
}

function undo() {
  const action = historyStack.pop();
  if (!action) return;
  rows[action.index] = action.previous;
  unsaved = true;
  updateRow(action.index);
  show(action.index);
  focusWord();
}

function approve() {
  if (rows[index].reviewed) return;
  if (anchor !== null) return notify("Avval tanlovni belgilang yoki bekor qiling.");
  let next = rows.findIndex((r, i) => i > index && !r.reviewed);
  if (next === -1) next = rows.findIndex((r, i) => i !== index && !r.reviewed);
  change({ ...rows[index], reviewed: true }, next < 0 ? index : next);
  focusWord();
  if (next < 0) notify("Hamma gaplar tasdiqlandi. Eksport qilish mumkin.");
}

$("rows").onkeydown = event => {
  if (!["ArrowUp", "ArrowDown"].includes(event.key)) return;
  event.preventDefault();
  show(index + (event.key === "ArrowDown" ? 1 : -1));
  $("rows").children[index].focus();
};
$("jump").onchange = event => show(Number(event.target.value));
$("prev").onclick = () => show(index - 1);
$("next").onclick = () => show(index + 1);
$("back").onclick = undo;
$("approve").onclick = approve;
$("reset").onclick = () => {
  anchor = edge = null;
  paintSelection();
  focusWord();
};
for (const button of types) button.onclick = () => apply(button.dataset.label);

$("sentence").onkeydown = event => {
  if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
  event.preventDefault();
  // Assistive technology can focus a token without a click or arrow event.
  cursor = Array.from($("sentence").children).indexOf(event.target);
  const step = event.key === "ArrowRight" ? 1 : -1;
  const last = rows[index].tokens.length - 1;
  if (event.shiftKey && anchor === null) anchor = cursor;
  cursor = Math.max(0, Math.min(last, cursor + step));
  if (event.shiftKey) edge = cursor;
  paintSelection();
  focusWord();
};

document.addEventListener("keydown", event => {
  if (document.querySelector("dialog[open]") || event.target === $("jump") || event.altKey) return;
  if (event.ctrlKey || event.metaKey) {
    if (event.key.toLowerCase() === "z" && !event.shiftKey) undo();
    else if (event.key === "Enter" && !event.repeat) approve();
    else return;
    event.preventDefault();
  } else if (/^[1-4]$/.test(event.key)) apply(types[event.key - 1].dataset.label);
  else if (event.key === "Delete" && anchor !== null) apply(null);
  else if (event.key === "Escape" && anchor !== null) $("reset").click();
});

$("keys").onclick = () => $("keyDialog").showModal();
for (const button of document.querySelectorAll(".dismiss")) {
  button.onclick = () => button.closest("dialog").close();
}
$("openInput").onclick = () => {
  $("error").textContent = "";
  $("inputDialog").showModal();
};
function replaceWork(data, example) {
  if (unsaved && !confirm("Saqlanmagan o‘zgarishlar yo‘qoladi. Davom etasizmi?")) return;
  load(data, example);
  $("inputDialog").close();
  $("inputForm").reset();
  focusWord();
}
$("example").onclick = () => replaceWork(sample(), true);
$("file").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  $("error").textContent = "";
  $("file").disabled = $("submit").disabled = $("input").disabled = true;
  try {
    if (file.size > 16 * 1024 * 1024) throw Error("Fayl 16 MiB dan oshmasin.");
    const content = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
    if ($("file").files[0] !== file) return;
    $("format").value = /\.jsonl$/i.test(file.name) ? "jsonl" : "txt";
    $("input").value = content;
  } catch (error) {
    $("error").textContent = error instanceof TypeError ? "UTF-8 faylini tanlang." : error.message;
    $("file").value = "";
  } finally {
    $("file").disabled = $("submit").disabled = $("input").disabled = false;
  }
};
$("inputForm").onsubmit = event => {
  event.preventDefault();
  try {
    replaceWork(Belgi.read($("input").value, $("format").value), false);
  } catch (error) {
    $("error").textContent = error.message;
  }
};
$("openOutput").onclick = () => {
  const count = rows.filter(r => r.reviewed).length;
  $("jsonl").textContent = `JSONL saqlash · ${rows.length} ta gap`;
  $("bio").textContent = `BIO (.tsv) saqlash · ${count} ta gap`;
  $("bio").disabled = !count;
  $("outputDialog").showModal();
};
function download(name, data) {
  const url = URL.createObjectURL(new Blob([data], { type: "text/plain;charset=utf-8" }));
  const link = element("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
  $("outputDialog").close();
}
$("jsonl").onclick = () => {
  download("belgi.jsonl", Belgi.jsonl(rows));
  unsaved = false;
};
$("bio").onclick = () => download("belgi.tsv", Belgi.bio(rows));
window.addEventListener("beforeunload", event => {
  if (unsaved) {
    event.preventDefault();
    event.returnValue = true;
  }
});
load(sample(), true);
