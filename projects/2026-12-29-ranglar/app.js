"use strict";

const $ = id => document.getElementById(id);
let pixels, colors, request = 0, revision = 0;

async function copy(hex) {
  const current = ++revision;
  $("manual").hidden = true;
  try {
    await navigator.clipboard.writeText(hex);
    if (current === revision) $("notice").textContent = hex + " nusxalandi.";
  } catch {
    if (current !== revision) return;
    $("notice").textContent = "Brauzer avtomatik nusxalashga ruxsat bermadi.";
    $("manual").hidden = false;
    $("code").value = hex;
    $("code").focus();
    $("code").select();
  }
}

function render(data) {
  const k = Number($("count").value);
  const result = Ranglar.extract(data, k);
  revision++;
  colors = result;
  pixels = data;
  $("manual").hidden = true;
  $("strip").replaceChildren();
  $("list").replaceChildren();
  for (const { hex, count, percent } of colors) {
    const part = document.createElement("span");
    part.style.flexGrow = count;
    part.style.background = hex;
    $("strip").append(part);
    const button = document.createElement("button");
    button.setAttribute("aria-label", hex + " · " + percent + "% · nusxalash");
    const swatch = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.background = hex;
    const code = document.createElement("code");
    code.textContent = hex;
    const share = document.createElement("span");
    share.className = "share";
    share.textContent = percent.toFixed(1) + "%";
    const icon = document.createElement("span");
    icon.className = "copy";
    button.append(swatch, code, share, icon);
    button.onclick = () => copy(hex);
    $("list").append(button);
  }
  $("notice").textContent = (colors.length < k ? colors.length + " ta rang topildi. " : "") +
    "HEX kodini olish uchun rangni bosing.";
}

function show(image, name) {
  const scale = Math.min(1, 180 / Math.max(image.width, image.height));
  const small = document.createElement("canvas");
  small.width = Math.max(1, Math.round(image.width * scale));
  small.height = Math.max(1, Math.round(image.height * scale));
  const ctx = small.getContext("2d");
  ctx.drawImage(image, 0, 0, small.width, small.height);
  render(ctx.getImageData(0, 0, small.width, small.height).data);
  const preview = document.createElement("canvas");
  const ratio = Math.min(1, 1500 / Math.max(image.width, image.height));
  preview.width = Math.max(1, Math.round(image.width * ratio));
  preview.height = Math.max(1, Math.round(image.height * ratio));
  preview.getContext("2d").drawImage(image, 0, 0, preview.width, preview.height);
  preview.setAttribute("aria-label", name);
  preview.setAttribute("role", "img");
  $("preview").replaceChildren(preview);
  $("name").textContent = name;
  $("error").hidden = true;
}

async function openFile(file) {
  if (!file) return;
  const ticket = ++request;
  let image;
  try {
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type))
      throw new Error("JPG, PNG yoki WebP tanlang.");
    if (file.size > 12 * 1024 * 1024) throw new Error("Rasm 12 MiB dan oshmasin.");
    image = await createImageBitmap(file);
    if (ticket !== request) return;
    if (image.width * image.height > 32000000) throw new Error("32 megapikselgacha rasm tanlang.");
    show(image, file.name);
  } catch (error) {
    if (ticket !== request) return;
    $("error").textContent = error instanceof DOMException ? "Rasmni ochib bo‘lmadi." : error.message;
    $("error").hidden = false;
  } finally {
    image?.close();
  }
}

$("choose").onclick = () => $("file").click();
$("file").onchange = event => {
  openFile(event.target.files[0]);
  event.target.value = "";
};
$("source").ondragover = event => {
  event.preventDefault();
  $("source").classList.add("drag");
};
$("source").ondragleave = () => $("source").classList.remove("drag");
$("source").ondrop = event => {
  event.preventDefault();
  $("source").classList.remove("drag");
  openFile(event.dataTransfer.files[0]);
};
$("count").onchange = () => render(pixels);
$("reset").onclick = () => {
  request++;
  $("count").value = "6";
  show(landscape(), "Tog‘ ko‘li");
};
$("save").onclick = () => {
  const link = document.createElement("a");
  link.download = "ranglar.css";
  link.href = URL.createObjectURL(new Blob([Ranglar.css(colors)], { type: "text/css" }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
};
show(landscape(), "Tog‘ ko‘li");
