"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { analyze, parseCSV, mistakes, toCSV, MAX_BYTES } = require("./analysis.js");
const demo = fs.readFileSync(path.join(__dirname, "example.js"), "utf8").split("`")[1];
const rows = parseCSV(demo);
const header = "label,score\n";
const matrix = p => [p.tp, p.fp, p.fn, p.tn];

test("spam demo: moving to best F1 reduces FP but increases FN", () => {
  const { points, best, positives } = analyze(rows);
  assert.equal(rows.length, 200);
  assert.equal(positives, 72);
  assert.deepEqual(matrix(points[50]), [61, 19, 11, 109]);
  assert.equal(points[50].f1, 122 / 152);
  assert.equal(best, 54);
  assert.deepEqual(matrix(points[best]), [59, 12, 13, 116]);
  assert.equal(points[best].f1, 118 / 143);
});

test("BOM, quoted numbers, CRLF, empty lines and original line numbers", () => {
  assert.deepEqual(parseCSV('\ufeff"label",score\r\n\r\n1,".5"\r\n0, 1.00 '), [
    { line: 3, label: 1, score: 0.5 }, { line: 4, label: 0, score: 1 }
  ]);
});

test("invalid data never silently becomes zero", () => {
  for (const text of ["", header, "score,label\n0,1", "label,score,id\n0,1,2"]) {
    assert.throws(() => parseCSV(text));
  }
  for (const line of ["1,", "1", "0,1,0", "2,.5", "1,-1", "1,1.1", "1,1e-2", '0,".4',
    "0,=SUM()", "0,Infinity", "0,0.123456789", "0,NaN", ",.2"]) {
    assert.throws(() => parseCSV(header + "0,.2\n" + line), /3-satr/);
  }
});

test("file and row boundaries", () => {
  const full = header + "1,0.7\n".repeat(50000);
  assert.equal(analyze(parseCSV(full)).points[70].tp, 50000);
  assert.throws(() => parseCSV(full + "0,0"), /50 000/);
  assert.throws(() => parseCSV(" ".repeat(MAX_BYTES + 1)), /MiB/);
});

test("equality at 0, 0.29 and 1 and values just below a tick", () => {
  const data = parseCSV(header + "1,.29\n0,.28999999\n1,1\n0,0");
  const { points } = analyze(data);
  assert.deepEqual(matrix(points[0]), [2, 2, 0, 0]);
  assert.deepEqual(matrix(points[29]), [2, 0, 0, 2]);
  assert.deepEqual(matrix(points[100]), [1, 0, 1, 2]);
});

test("one class disables recommendations and undefined ratios use null", () => {
  const a = analyze(parseCSV(header + "0,0.2"));
  assert.equal(a.best, null);
  const p = a.points[50];
  assert.deepEqual([p.precision, p.recall, p.f1, p.accuracy], [null, null, null, 1]);
  const b = analyze(parseCSV(header + "1,0.2"));
  assert.equal(b.best, null);
  assert.equal(b.points[50].precision, null);
  assert.equal(b.points[50].f1, 0);
});

test("ties prefer fewer false positives then largest threshold", () => {
  const a = analyze(parseCSV(header + "1,.8\n1,.2\n0,.3\n0,.4"));
  assert.equal(a.points[20].f1, a.points[80].f1);
  assert.equal(a.best, 80);
});

test("filter and export use all matching lines with exact decimals", () => {
  const data = parseCSV(header + "1,0.00000001\n0,.5\n0,.3");
  assert.equal(toCSV(mistakes(data, 50)), "line,label,score,prediction,error,threshold\r\n" +
    "2,1,0.00000001,0,FN,0.50\r\n3,0,0.5,1,FP,0.50\r\n");
  assert.equal(mistakes(rows, 50, "FP").length, 19);
  assert.equal(mistakes(rows, 50, "FN").length, 11);
  assert.equal(toCSV(mistakes(rows, 50, "FP")).trim().split("\n").length, 20);
});

test("invalid programmatic inputs are rejected", () => {
  for (const bad of [[], null, [{ label: 2, score: 0 }], [{ label: 0, score: NaN }]])
    assert.throws(() => analyze(bad));
  for (const t of [-1, 101, 1.2, "2"]) assert.throws(() => mistakes(rows, t));
  assert.throws(() => mistakes(rows, 20, "X"));
});

test("all 101 thresholds match an independent scan of 300 generated datasets", () => {
  let seed = 26;
  function random(n) {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return Math.floor(n * seed / 2 ** 32);
  }
  for (let trial = 0; trial < 300; trial++) {
    const data = Array.from({ length: 1 + random(75) }, (_, i) => ({
      label: random(2), score: i % 2 ? random(101) / 100 : random(10001) / 10000, line: i + 2
    }));
    const { points, best } = analyze(data);
    const options = [];
    for (let i = 0; i <= 100; i++) {
      const yes = data.filter(x => x.score >= i / 100);
      const no = data.filter(x => x.score < i / 100);
      const tp = yes.filter(x => x.label).length, fn = no.filter(x => x.label).length;
      const fp = yes.length - tp, tn = no.length - fn;
      const p = points[i];
      assert.deepEqual(matrix(p), [tp, fp, fn, tn]);
      assert.equal(p.accuracy, (tp + tn) / data.length);
      assert.equal(p.precision, yes.length ? tp / yes.length : null);
      assert.equal(p.recall, tp + fn ? tp / (tp + fn) : null);
      const f1 = yes.length + tp + fn ? 2 * tp / (yes.length + tp + fn) : null;
      assert.equal(p.f1, f1);
      if (tp + fn && fp + tn) options.push({ f1, fp, i });
    }
    options.sort((a, b) => b.f1 - a.f1 || a.fp - b.fp || b.i - a.i);
    assert.equal(best, options[0]?.i ?? null);
  }
});
