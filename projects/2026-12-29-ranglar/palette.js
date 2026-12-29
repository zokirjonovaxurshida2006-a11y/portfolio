"use strict";

const Ranglar = (() => {
  const hex = rgb => "#" + rgb.map(c => c.toString(16).padStart(2, "0")).join("").toUpperCase();
  const distance = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;

  function histogram(pixels) {
    if (!pixels || !Number.isInteger(pixels.length) || pixels.length % 4)
      throw new Error("RGBA ma’lumotlari noto‘g‘ri.");
    const counts = new Map();
    for (let i = 0; i < pixels.length; i += 4) {
      const alpha = pixels[i + 3];
      if (!alpha) continue;
      let key = 0;
      for (let j = 0; j < 3; j++) {
        const channel = 255 - Math.round((255 - pixels[i + j]) * alpha / 255);
        key = key * 256 + channel;
      }
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    if (!counts.size) throw new Error("Rasmda ko‘rinadigan piksel yo‘q.");
    return Array.from(counts, ([key, count]) => ({
      rgb: [key >> 16, (key >> 8) & 255, key & 255], count, key
    })).sort((a, b) => b.count - a.count || a.key - b.key);
  }

  // Pick the most common color first, then favor distant, frequent colors.
  function seed(points, k) {
    const centers = [points[0].rgb];
    const nearest = new Float64Array(points.length).fill(Infinity);
    while (centers.length < k) {
      let best = 0, next;
      for (let i = 0; i < points.length; i++) {
        const p = points[i];
        nearest[i] = Math.min(nearest[i], distance(p.rgb, centers.at(-1)));
        const score = nearest[i] * Math.sqrt(p.count);
        if (score > best) { best = score; next = p.rgb; }
      }
      if (!next) break;
      centers.push(next);
    }
    return centers;
  }

  function group(points, centers) {
    const bins = centers.map(() => ({ sum: [0, 0, 0], count: 0 }));
    for (const p of points) {
      let winner = 0, min = Infinity;
      for (let i = 0; i < centers.length; i++) {
        const d = distance(p.rgb, centers[i]);
        if (d < min) { winner = i; min = d; }
      }
      const bin = bins[winner];
      bin.count += p.count;
      for (let c = 0; c < 3; c++) bin.sum[c] += p.rgb[c] * p.count;
    }
    return bins;
  }

  // Largest remainder rounding makes the displayed percentages sum to 100.0.
  function shares(colors) {
    const total = colors.reduce((sum, c) => sum + c.count, 0);
    const tenths = colors.map(c => Math.floor(c.count * 1000 / total));
    const order = colors.map((c, i) => ({ i, rest: c.count * 1000 % total }))
      .sort((a, b) => b.rest - a.rest);
    const left = 1000 - tenths.reduce((sum, n) => sum + n, 0);
    for (let i = 0; i < left; i++) tenths[order[i].i]++;
    return colors.map((c, i) => ({ ...c, percent: tenths[i] / 10 }));
  }

  function extract(pixels, k) {
    if (!Number.isInteger(k) || k < 3 || k > 8) throw new Error("3–8 ta rang tanlang.");
    const points = histogram(pixels);
    let centers = seed(points, k);
    for (let round = 0; round < 24; round++) {
      const bins = group(points, centers);
      const next = bins.map((b, i) => b.count ?
        b.sum.map(n => Math.round(n / b.count)) : centers[i]);
      if (next.every((c, i) => !distance(c, centers[i]))) break;
      centers = next;
    }
    const colors = group(points, centers)
      .map((bin, i) => ({ hex: hex(centers[i]), count: bin.count }))
      .filter(c => c.count).sort((a, b) => b.count - a.count);
    return shares(colors);
  }

  function css(colors) {
    return [":root {", ...colors.map((c, i) => "  --rang-" + (i + 1) + ": " + c.hex + ";"), "}", ""].join("\n");
  }

  return { extract, css };
})();
if (typeof module !== "undefined" && module.exports) module.exports = Ranglar;
