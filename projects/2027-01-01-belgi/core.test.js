"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { tokenize, read, row, annotate, bio, jsonl } = require("./core");
const words = text => tokenize(text).map(t => t.value);

test("Uzbek apostrophes, word-final g‘ and dates", () => {
  for (const mark of ["‘", "’", "'", "ʻ", "ʼ", "`"]) {
    const list = ["O" + mark + "zbekiston", "ma" + mark + "no", "tog" + mark, "15-may"];
    assert.deepEqual(words(list.join(" ")), list);
  }
});

test("Cyrillic, quotes, punctuation and combining marks", () => {
  assert.deepEqual(words("«Ўзбек тили», ‘matn’ — е\u0301!"),
    ["«", "Ўзбек", "тили", "»", ",", "‘", "matn", "’", "—", "е\u0301", "!"]);
});

test("UTF-8 BOM, CRLF, spaces and empty lines", () => {
  const rows = read("\uFEFF  bir  \r\n\t \r\nikki\r");
  assert.deepEqual(rows.map(x => x.text), ["  bir  ", "ikki"]);
  assert.equal(rows[0].tokens[0].start, 2);
});

test("Unicode code points rather than UTF-16 code units", () => {
  const [r] = read("🌿 Ziyo Lab Farg‘ona shahrida.");
  const result = annotate(annotate(r, 3, 3, "LOC"), 2, 1, "ORG");
  assert.deepEqual(result.entities, [
    { start: 2, end: 10, label: "ORG" }, { start: 11, end: 19, label: "LOC" }
  ]);
  assert.deepEqual(r.entities, []);
});

test("same word at different positions stays distinct", () => {
  const [r] = read("Navoiy va Navoiy");
  const result = annotate(annotate(r, 0, 0, "PER"), 2, 2, "LOC");
  assert.deepEqual(result.entities.map(e => e.start), [0, 10]);
});

test("changing or removing a label reopens the row", () => {
  const [r] = read("Ziyo Lab");
  const old = { ...annotate(r, 0, 1, "PER"), reviewed: true };
  const next = annotate(old, 1, 0, "ORG");
  assert.equal(old.entities[0].label, "PER");
  assert.equal(next.entities[0].label, "ORG");
  assert.equal(next.reviewed, false);
  assert.deepEqual(annotate(old, 0, 1, null).entities, []);
});

test("no partial overlaps or nested spans", () => {
  const item = annotate(read("A B C D")[0], 1, 2, "LOC");
  for (const [a, b] of [[0, 1], [2, 3], [0, 3], [1, 1]]) {
    assert.throws(() => annotate(item, a, b, "PER"), /oraliqda/);
  }
  assert.equal(annotate(item, 0, 0, "LOC").entities.length, 2);
});

test("JSONL preserves drafts, tabs, quotes, emoji and order", () => {
  const rows = read('  Ziyo\t"Lab" 🏡  \nБу гап.');
  rows[0] = annotate(rows[0], 0, 3, "ORG");
  rows[1].reviewed = true;
  const saved = jsonl(rows);
  assert.equal(saved.trimEnd().split("\n").length, 2);
  assert.deepEqual(read(saved, "jsonl"), rows);
  assert.ok(!saved.includes('"tokens"'));
});

test("BIO uses IOB2 with adjacent labels, punctuation and approved negatives", () => {
  const rows = read("Ziyo Lab Orzu!\nChala\nYo‘q.");
  rows[0] = { ...annotate(annotate(rows[0], 0, 1, "ORG"), 2, 2, "ORG"), reviewed: true };
  rows[2].reviewed = true;
  assert.equal(bio(rows), "Ziyo\tB-ORG\nLab\tI-ORG\nOrzu\tB-ORG\n!\tO\n\nYo‘q\tO\n.\tO\n");
  assert.throws(() => bio([rows[1]]), /tasdiqlang/);
});

test("JSONL reports physical error lines", () => {
  for (const invalid of ["{", "null", "42", "[]", '{"text":" "}', '{"text":"a","reviewed":"true"}']) {
    assert.throws(() => read('{"text":"A"}\n\n' + invalid, "jsonl"), /3-satr/);
  }
});

test("reject unknown labels, invalid boundaries and damaged Unicode", () => {
  const good = { start: 0, end: 3, label: "PER" };
  for (const bad of [null, { start: 1 }, { end: 2 }, { end: 0 }, { end: 8 },
    { label: "toString" }, { label: "B-PER" }, { start: "0" }]) {
    assert.throws(() => row({ text: "Ali", entities: [bad && { ...good, ...bad }] }));
  }
  assert.throws(() => row({ text: "Ali", entities: [good, good] }));
  assert.throws(() => row({ text: "\ud800" }));
  assert.throws(() => row({ text: "a\nb" }));
});

test("limits count nonempty rows and Unicode code points", () => {
  assert.equal(read("🐣".repeat(500)).length, 1);
  assert.throws(() => read("a".repeat(501)));
  assert.equal(read("a\n".repeat(500)).length, 500);
  assert.throws(() => read("a\n".repeat(501)));
  assert.throws(() => read("\n\t "));
});

test("250 reproducible mixed-script samples match an independent slicing check", () => {
  let seed = 101;
  const draw = items => {
    seed = (seed * 16807) % 2147483647;
    return items[seed % items.length];
  };
  for (let i = 0; i < 250; i++) {
    const units = Array.from({ length: 20 }, () => draw(["🏛", "Bog‘", "Қўқон", "12-may", "a", "Oʻz", "!"]));
    const text = units.map(value => draw([" ", "\t", "   "]) + value).join("");
    const [item] = read(text);
    assert.deepEqual(words(text), units);
    for (const { value, start, end } of item.tokens) {
      assert.equal(Array.from(text).slice(start, end).join(""), value);
    }
    const next = annotate(item, 3, 17, "LOC");
    assert.deepEqual(read(jsonl([next]), "jsonl"), [next]);
  }
});
