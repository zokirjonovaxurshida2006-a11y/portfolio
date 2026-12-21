"use strict";

const $ = id => document.getElementById(id);
const examples = {
  trees: "Yozda shahar ko‘chalari tez qiziydi. Daraxtlar soyasi yo‘laklarni salqin saqlaydi. Keng bargli daraxtlar yozda quyosh nurini to‘sadi va asfaltning qizishini kamaytiradi. Soya tushgan yo‘laklarda piyoda yurish qulayroq.\n\nShahar uchun daraxtlar tanlashda mahalliy iqlim va suv zaxirasini hisobga olish kerak. Mahalliy iqlimga mos ko‘chatlar kamroq suv talab qiladi. Daraxtlar soyasi ayniqsa bekatlar va maktablar yonida muhim. Shuning uchun yangi ko‘chatlar ekishdan oldin piyoda yo‘llari va bekatlar xaritasi o‘rganiladi.",
  space: "Tog‘dagi rasadxonada kuzatuv quyosh botgach boshlanadi. Teleskop osmonning bir qismini tun davomida bir necha marta suratga oladi. Har bir suratga aniq vaqt belgisi qo‘yiladi. Teleskop qayd etgan tasvirlar kompyuterda bir-biriga solishtiriladi.\n\nUzoq yulduzlar tasvirlarda deyarli bir joyda turadi. Yaqin asteroid esa yulduzlar orasida siljiydi. Vaqt belgisi va ketma-ket tasvirlar asteroid qaysi tomonga ketayotganini aniqlashga yordam beradi.",
  water: "Мактаб боғида сув сарфини камайтириш учун тажриба бошланди. Ўқувчилар бир хил кўчатларни икки қаторга экилган ҳолда кузатишди. Биринчи қатор одатдагидек суғорилди. Иккинчи қатор учун томчилатиб суғориш усули танланди. Ҳар куни ўқувчилар ҳар бир қатор учун қанча сув кетганини ёзиб боришди. Тажриба якунида сув сарфини ва кўчатлар ўсишини таққослашди."
};

const source = $("source");
let lengthGoal = 3;
let result = null;
let exampleLoaded = false;
let timer;
let revision = 0;

function notify(message) {
  clearTimeout(timer);
  $("toast").textContent = message;
  $("toast").hidden = false;
  timer = setTimeout(() => { $("toast").hidden = true; }, 3200);
}

function updateLength() {
  $("length").textContent = lengthGoal + " gap";
  $("less").disabled = lengthGoal === 1;
  $("more").disabled = lengthGoal === Qisqa.limits.output;
}

function updateInput() {
  revision++;
  const text = source.value;
  const tooLong = text.length > Qisqa.limits.chars;
  $("count").textContent = tooLong
    ? text.length.toLocaleString("uz-UZ") + " / 30 000 belgi"
    : Qisqa.tokens(text).length + " so‘z  ·  " + Qisqa.splitSentences(text).length + " gap";
  $("count").classList.toggle("error", tooLong);
  $("clear").disabled = !text;
  invalidate(tooLong ? "Matn 30 000 belgidan oshmasin." : "Matn va gaplar sonini tanlab, «Qisqartirish» tugmasini bosing.", tooLong);
}

function invalidate(message, error = false) {
  result = null;
  $("summary").textContent = message;
  $("summary").className = error ? "empty error" : "empty";
  $("analysis").hidden = $("metrics").hidden = true;
  $("save").disabled = $("copy-summary").disabled = true;
  $("status").textContent = error ? message : "";
}

function showResult(scrollToResult = false) {
  try {
    result = Qisqa.summarize(source.value, lengthGoal);
  } catch (error) {
    invalidate(error.message, true);
    source.focus();
    return;
  }
  const rows = result.details.filter(row => row.selected);
  const summary = $("summary");
  summary.className = "";
  summary.replaceChildren();
  for (const row of rows) {
    const p = document.createElement("p");
    p.textContent = row.text;
    summary.append(p);
  }
  summary.scrollTop = 0;
  $("saved").textContent = result.saved + "%";
  $("ring").style.setProperty("--amount", result.saved + "%");
  $("stats").textContent = result.saved ? result.saved + "% qisqaroq" : "Asl hajm saqlandi";
  $("change").textContent = result.before + " so‘zdan " + result.after + " so‘z qoldi · " + rows.length + " gap";
  $("analysis").hidden = $("metrics").hidden = false;
  $("save").disabled = $("copy-summary").disabled = false;
  $("status").textContent = "Xulosa tayyor. " + $("change").textContent;
  drawMap();
  if (scrollToResult && matchMedia("(max-width: 760px)").matches) {
    $("result-heading").scrollIntoView({ block: "start" });
  }
}

// The map only shows edges incident on the active sentence to avoid visual clutter.
function drawMap() {
  const rows = result.details;
  const wrap = $("map");
  const plot = document.createElement("div");
  plot.className = "plot";
  plot.style.minWidth = Math.max(1, rows.length) * 46 + "px";
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 1000 100");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  plot.append(svg);
  const position = i => (i + 0.5) * 1000 / rows.length;
  const index = new Map(rows.map((row, i) => [row.number, i]));
  const nodes = rows.map((row, i) => {
    const button = document.createElement("button");
    button.className = "node" + (row.selected ? " picked" : "");
    button.textContent = row.number;
    button.style.left = position(i) / 10 + "%";
    button.setAttribute("aria-label", row.number + "-gap" + (row.selected ? ", tanlangan" : ""));
    button.addEventListener("click", () => inspect(i));
    button.addEventListener("keydown", e => {
      if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
      e.preventDefault();
      const j = (i + (e.key === "ArrowLeft" ? -1 : 1) + rows.length) % rows.length;
      nodes[j].focus();
      inspect(j);
    });
    plot.append(button);
    return button;
  });
  wrap.replaceChildren(plot);

  function inspect(i) {
    const row = rows[i];
    const x = position(i);
    svg.replaceChildren();
    nodes.forEach((button, j) => {
      button.setAttribute("aria-pressed", String(j === i));
      button.tabIndex = j === i ? 0 : -1;
    });
    for (const link of row.links) {
      const y = position(index.get(link.number));
      const height = 30 + 60 * Math.sqrt(Math.abs(x - y) / 1000);
      const path = document.createElementNS(ns, "path");
      path.setAttribute("d", "M " + x + " 100 Q " + (x + y) / 2 + " " + (100 - 2 * height) + " " + y + " 100");
      path.setAttribute("stroke-width", 1.4 + 4 * link.similarity);
      path.setAttribute("vector-effect", "non-scaling-stroke");
      svg.append(path);
    }
    const title = document.createElement("strong");
    title.textContent = row.number + "-gap · " + row.links.length + " ta bog‘lanish";
    const body = document.createElement("p");
    body.textContent = row.text;
    const why = document.createElement("span");
    why.textContent = row.keywords.length ? "Umumiy so‘zlar — " + row.keywords.join(", ") : "Boshqa gaplar bilan umumiy kalit so‘z topilmadi.";
    $("detail").replaceChildren(title, body, why);
    $("detail").scrollTop = 0;
  }
  const main = rows.reduce((a, b) => a.score >= b.score ? a : b);
  const start = index.get(main.number);
  inspect(start);
  wrap.scrollLeft = nodes[start].offsetLeft - wrap.clientWidth / 2;
  $("hint").textContent = (result.duplicates ? result.duplicates + " ta takroriy gap olib tashlandi. " : "") +
    "Aloqalarni ko‘rish uchun gap raqamini tanlang.";
}

function loadText(text, sample) {
  if (!exampleLoaded && source.value.trim() && !confirm("Hozirgi matn almashtirilsinmi?")) return;
  source.value = text;
  exampleLoaded = sample;
  source.scrollTop = 0;
  updateInput();
  showResult();
}

source.addEventListener("input", () => {
  exampleLoaded = false;
  updateInput();
});
source.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    showResult(true);
  }
});
$("run").onclick = () => showResult(true);
$("clear").onclick = () => {
  source.value = "";
  exampleLoaded = false;
  updateInput();
  source.focus();
};
for (const [id, delta] of [["less", -1], ["more", 1]]) {
  $(id).onclick = () => {
    lengthGoal += delta;
    updateLength();
    if (result) showResult();
  };
}
$("examples").onchange = e => {
  const sample = examples[e.target.value];
  e.target.value = "";
  loadText(sample, true);
};
$("open").onclick = () => $("file").click();
$("file").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  if (!/\.txt$/i.test(file.name) || file.size > Qisqa.limits.chars * 4 + 3) {
    notify("30 000 belgigacha bo‘lgan TXT faylni tanlang.");
    return;
  }
  const beforeRead = revision;
  try {
    const text = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
    if (beforeRead !== revision) return;
    if (text.includes("\0") || !text.trim()) throw new Error();
    if (text.length > Qisqa.limits.chars) return notify("Matn 30 000 belgidan oshmasin.");
    loadText(text, false);
  } catch {
    notify("Faylni o‘qib bo‘lmadi. UTF-8 formatidagi TXT faylni tanlang.");
  }
};

function saveFile(name, content, mime) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([content], { type: mime + ";charset=utf-8" }));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
$("save").onclick = () => saveFile("qisqa.txt", result.summary, "text/plain");
$("export").onclick = () => saveFile("tahlil.json", JSON.stringify(result, null, 2), "application/json");
$("copy-summary").onclick = async () => {
  try {
    await navigator.clipboard.writeText(result.summary);
    notify("Xulosa nusxalandi.");
  } catch {
    const range = document.createRange();
    range.selectNodeContents($("summary"));
    const selection = getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    notify("Matn belgilandi. Ctrl + C yoki ⌘ + C tugmalarini bosing.");
  }
};
$("method").onclick = () => $("about").showModal();
function setTheme(dark) {
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  $("theme").setAttribute("aria-pressed", String(dark));
  $("theme").querySelector("use").setAttribute("href", dark ? "#sun" : "#moon");
}
$("theme").onclick = () => setTheme(document.documentElement.dataset.theme !== "dark");
setTheme(matchMedia("(prefers-color-scheme: dark)").matches);
updateLength();
loadText(examples.trees, true);
