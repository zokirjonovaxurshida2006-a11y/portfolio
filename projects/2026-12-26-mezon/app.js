"use strict";

const $ = id => document.getElementById(id);
const write = (id, value) => { $(id).textContent = value; };
const percent = value => value === null ? "—" : (100 * value).toFixed(1) + "%";
const size = 8;
let rows, stats, errors, page, kind = "all", version = 0;
const chart = createChart($("chart"), change);

function install(data, filename = null) {
  const next = Mezon.analyze(data);
  rows = data;
  stats = next;
  write("dataset", filename || "Namuna · Spam filtri");
  write("size", rows.length + " ta yozuv · " + stats.positives + " ta ijobiy");
  $("restore").hidden = !filename;
  $("error").hidden = true;
  kind = "all";
  document.querySelector('input[value="all"]').checked = true;
  const tick = $("range").valueAsNumber;
  chart.draw(stats.points, tick);
  change(tick);
}

function change(tick) {
  const p = stats.points[tick];
  $("range").value = tick;
  $("range").setAttribute("aria-valuetext", p.threshold.toFixed(2));
  $("range").style.setProperty("--at", tick + "%");
  write("current", p.threshold.toFixed(2));
  for (const key of ["f1", "precision", "recall", "accuracy"]) write(key, percent(p[key]));
  for (const key of ["tp", "fp", "fn", "tn"]) write(key, p[key]);
  write("prec-text", p.precision === null ? "Ijobiy bashorat yo‘q" :
    (p.tp + p.fp) + " ta ijobiy bashoratdan " + p.tp + " tasi to‘g‘ri");
  write("rec-text", p.recall === null ? "Ijobiy misol yo‘q" :
    stats.positives + " ta ijobiydan " + p.tp + " tasi topildi");
  write("acc-text", rows.length + " tadan " + (p.tp + p.tn) + " tasi to‘g‘ri");
  write("count", rows.length + " ta");
  write("summary", (p.tp + p.tn) + " ta to‘g‘ri · " + (p.fp + p.fn) + " ta xato");
  write("total", p.fp + p.fn);
  write("fp-count", p.fp);
  write("fn-count", p.fn);
  $("best").hidden = stats.best === null;
  if (stats.best === null) {
    write("suggestion", "Chegarani tavsiya qilish uchun ikkala sinf ham kerak.");
  } else {
    const best = stats.points[stats.best];
    write("suggestion", "Eng yuqori F1 " + percent(best.f1) + " · Chegara " + best.threshold.toFixed(2));
    write("best", tick === stats.best ? "Tanlandi" : "Qo‘llash");
    $("best").disabled = tick === stats.best;
  }
  chart.cursor(tick);
  showErrors();
}

function showErrors() {
  errors = Mezon.mistakes(rows, $("range").valueAsNumber, kind);
  showPage(0);
}

function showPage(index) {
  page = index;
  const start = page * size;
  const end = Math.min(start + size, errors.length);
  const body = $("list");
  body.replaceChildren();
  for (const e of errors.slice(start, end)) {
    const tr = body.insertRow();
    for (const value of [e.line, Mezon.decimal(e.score), e.label, e.prediction]) {
      tr.insertCell().textContent = value;
    }
    const tag = document.createElement("span");
    tag.className = "badge " + e.error;
    tag.textContent = e.error;
    tr.insertCell().append(tag);
  }
  $("empty").hidden = errors.length !== 0;
  $("mistakes").hidden = $("save").disabled = !errors.length;
  $("paging").hidden = errors.length <= size;
  write("position", (start + 1) + "–" + end + " / " + errors.length);
  $("prev").disabled = !page;
  $("next").disabled = end === errors.length;
}

function download(name, content) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

$("range").oninput = event => change(event.target.valueAsNumber);
$("best").onclick = () => {
  if (stats.best !== null) {
    change(stats.best);
    $("range").focus({ preventScroll: true });
  }
};
$("resetBtn").onclick = () => change(50);
$("filter").onchange = event => {
  kind = event.target.value;
  showErrors();
};
$("prev").onclick = () => showPage(page - 1);
$("next").onclick = () => showPage(page + 1);
$("sample").onclick = () => download("mezon-namuna.csv", sampleCSV);
$("save").onclick = () => download("xatolar-" + kind + "-" + $("current").value + ".csv", Mezon.toCSV(errors));
$("guide").onclick = () => $("info").showModal();
$("closeBtn").onclick = () => $("info").close();
$("open").onclick = () => $("file").click();
$("restore").onclick = () => {
  version++;
  install(Mezon.parseCSV(sampleCSV));
  $("open").focus();
};
$("file").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  event.target.value = "";
  const id = ++version;
  try {
    if (file.size > Mezon.MAX_BYTES) throw new Error("Fayl hajmi 2 MiB dan oshmasin.");
    const buffer = await file.arrayBuffer();
    if (id !== version) return;
    const text = new TextDecoder("utf-8", { fatal: true }).decode(buffer);
    install(Mezon.parseCSV(text), file.name);
  } catch (error) {
    if (id !== version) return;
    const msg = error instanceof TypeError || error instanceof DOMException ?
      "Faylni UTF-8 shaklida saqlab, qayta oching." : error.message;
    write("error", msg + " Oldingi natijalar saqlandi.");
    $("error").hidden = false;
  }
};
install(Mezon.parseCSV(sampleCSV));
