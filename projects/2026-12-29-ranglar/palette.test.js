"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { extract, css } = require("./palette.js");
const red = [255, 0, 0, 255], green = [0, 255, 0, 255], blue = [0, 0, 255, 255];

test("dominant colors and exact shares", () => {
  assert.deepEqual(extract([...red, ...green, ...red, ...red], 3), [
    { hex: "#FF0000", count: 3, percent: 75 },
    { hex: "#00FF00", count: 1, percent: 25 }
  ]);
});

test("one solid color does not produce duplicate swatches", () => {
  assert.deepEqual(extract(blue, 8), [{ hex: "#0000FF", count: 1, percent: 100 }]);
});

test("ignore transparent pixels, composite partial opacity on white", () => {
  assert.deepEqual(extract([200, 0, 0, 0, 0, 0, 0, 128], 4),
    [{ hex: "#7F7F7F", count: 1, percent: 100 }]);
  assert.throws(() => extract([0, 0, 0, 0], 3), /piksel/);
});

test("malformed data and invalid k", () => {
  for (const input of [[], null, [2, 3]]) assert.throws(() => extract(input, 4));
  for (const k of [2, 3.5, 9, NaN, "4"]) assert.throws(() => extract(red, k));
});

test("weighted center reflects original pixel counts", () => {
  const data = [...red, ...red, ...red, 243, 0, 0, 255, ...green, ...blue];
  assert.deepEqual(extract(data, 3)[0], { hex: "#FC0000", count: 4, percent: 66.7 });
});

test("rounding and order of equal shares are deterministic", () => {
  const a = extract([...red, ...green, ...blue], 3);
  assert.deepEqual(a, extract([...blue, ...red, ...green], 3));
  assert.deepEqual(a.map(c => c.percent), [33.4, 33.3, 33.3]);
});

test("export uses valid CSS custom properties", () => {
  assert.equal(css(extract([...red, ...blue, ...red], 6)),
    ":root {\n  --rang-1: #FF0000;\n  --rang-2: #0000FF;\n}\n");
});

test("300 synthetic images preserve visible counts, ordering and 100.0 percent", () => {
  let seed = 29;
  function byte() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed >>> 24;
  }
  for (let i = 0; i < 300; i++) {
    const k = 3 + i % 6;
    const pixels = [red, ...Array.from({length: byte()}, () => [byte(), byte(), byte(), byte() % 2 * 255])];
    const colors = extract(new Uint8ClampedArray(pixels.flat()), k);
    assert.deepEqual(colors, extract(pixels.reverse().flat(), k));
    assert.equal(colors.reduce((n, c) => n + c.count, 0), pixels.filter(p => p[3]).length);
    assert.equal(colors.reduce((n, c) => n + Math.round(c.percent * 10), 0), 1000);
    assert.equal(new Set(colors.map(c => c.hex)).size, colors.length);
    assert.ok(colors.length <= k);
    colors.forEach((c, j) => {
      assert.match(c.hex, /^#[0-9A-F]{6}$/);
      assert.ok(!j || c.count <= colors[j-1].count);
    });
  }
});
