"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { summarize, splitSentences, tokens, limits } = require("./engine.js");

test("normalizes Uzbek apostrophes without changing original output", () => {
  const source = "O‘QUVCHI o‘qidi.";
  assert.deepEqual(tokens("O‘QUVCHI o'quvchi o’quvchi oʻquvchi oʼquvchi"), Array(5).fill("o'quvchi"));
  assert.equal(summarize(source).summary, source);
});

test("keeps initials, decimals, quotes and punctuation together", () => {
  const parts = ["A. Qodiriy haqida o‘qidim.", "Qiymati 3.14!", "«Rostmi?»", "Ha…", "Tamom"];
  assert.deepEqual(splitSentences(parts.join(" ")), parts);
});

test("supports Cyrillic and different newline styles", () => {
  assert.deepEqual(splitSentences("Китоб\r\nЯнги китоб\r\n\nМактаб"), ["Китоб", "Янги китоб", "Мактаб"]);
  assert.deepEqual(summarize("Китоб. Янги китоб!").details[0].keywords, ["китоб"]);
});

test("deduplicates capitalization, punctuation and apostrophes before ranking", () => {
  const r = summarize("O‘rik pishdi! O'RIK pishdi. Olma pishdi.", 8);
  assert.equal(r.duplicates, 1);
  assert.deepEqual(r.details.map(s => s.number), [1, 3]);
  assert.equal(r.summary, "O‘rik pishdi! Olma pishdi.");
  assert.equal(r.saved, 33);
});

test("selects the bridge in a three-sentence graph", () => {
  const r = summarize("Uzum. Uzum olma. Olma.", 1);
  assert.equal(r.summary, "Uzum olma.");
  assert.equal(r.details[1].links.length, 2);
  assert.ok(r.details[1].score > r.details[0].score);
});

test("preserves source order after ranking", () => {
  const r = summarize("Qalam. Qalam kitob. Kitob.", 2);
  assert.equal(r.summary, "Qalam. Qalam kitob.");
});

test("isolated sentences use stable source order and preserve probability mass", () => {
  const r = summarize("Dala! Koinot! Qalam! Maktab.", 2);
  assert.equal(r.summary, "Dala! Koinot!");
  assert.ok(r.details.every(row => row.links.length === 0 && row.score === 0.25));
});

test("graph with a dangling node is symmetric and normalized", () => {
  const r = summarize("Gul ochildi. Yangi gul. Bulutlar.");
  assert.ok(Math.abs(r.details.reduce((s, d) => s + d.score, 0) - 1) < 1e-8);
  assert.equal(r.details[0].links[0].similarity, r.details[1].links[0].similarity);
  assert.ok(r.details[2].score > 0);
  assert.ok(r.details[2].score < r.details[0].score);
});

test("uses available sentences for short input", () => {
  const r = summarize("Yagona gap.", 10);
  assert.equal(r.summary, "Yagona gap.");
  assert.deepEqual([r.before, r.after, r.saved], [2, 2, 0]);
});

test("stop words alone produce no artificial similarity", () => {
  assert.ok(summarize("Bu va u. U bilan ham.").details.every(row => !row.links.length));
});

test("rejects empty, non-text and punctuation-only input", () => {
  for (const s of ["", "   ", "!!! …  ", "🐞"]) assert.throws(() => summarize(s), RangeError);
  assert.throws(() => summarize(null), TypeError);
});

test("enforces both count and input caps", () => {
  for (const k of [0, -1, 1.5, NaN, 11]) assert.throws(() => summarize("So‘z.", k), RangeError);
  assert.throws(() => summarize("a".repeat(limits.chars + 1)), RangeError);
  assert.throws(() => summarize("Ha. ".repeat(limits.sentences + 1)), RangeError);
  assert.equal(summarize("a".repeat(limits.chars)).after, 1);
});

test("largest allowed connected graph has valid and reproducible results", () => {
  const text = Array.from({ length: limits.sentences }, (_, i) => "Loyiha " + i + ".").join(" ");
  const r = summarize(text, 10);
  assert.equal(r.details.filter(d => d.selected).length, 10);
  assert.equal(r.details.length, limits.sentences);
  assert.ok(r.details.every(d => d.links.length === limits.sentences - 1));
  assert.equal(summarize(text, 10).summary, r.summary);
});
