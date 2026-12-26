// Integer threshold ticks avoid floating point drift from repeatedly adding 0.01.
(function (root) {
  "use strict";
  const LIMIT = 50000;
  const MAX_BYTES = 2 * 1024 * 1024;
  const grid = Array.from({ length: 101 }, (_, i) => i / 100);

  function parseCSV(source) {
    if (typeof source !== "string" || source.length > MAX_BYTES)
      throw new Error("UTF-8 fayl hajmi 2 MiB dan oshmasin.");
    const lines = source.replace(/^\uFEFF/, "").split(/\r\n|\r|\n/);
    const rows = [];
    let header = false;
    for (const [i, line] of lines.entries()) {
      if (!line.trim()) continue;
      const cells = line.split(",").map(s => s.trim().replace(/^"([^"]*)"$/, "$1").trim());
      if (!header) {
        if (cells.length !== 2 || cells[0] !== "label" || cells[1] !== "score")
          throw new Error("Birinchi satr label,score bo‘lishi kerak.");
        header = true;
        continue;
      }
      if (cells.length !== 2) throw new Error((i + 1) + "-satrda ikkita ustun kerak.");
      const [label, score] = cells;
      if (!/^[01]$/.test(label)) throw new Error((i + 1) + "-satrda label 0 yoki 1 bo‘lsin.");
      if (!/^(?:0(?:\.\d{1,8})?|1(?:\.0{1,8})?|\.\d{1,8})$/.test(score))
        throw new Error((i + 1) + "-satrda score uchun 0 dan 1 gacha son kiriting (ko‘pi bilan 8 kasr xonasi).");
      if (rows.length >= LIMIT) throw new Error("Ko‘pi bilan 50 000 ta yozuv yuklang.");
      rows.push({ line: i + 1, label: Number(label), score: Number(score) });
    }
    if (!rows.length) throw new Error("Faylda ma’lumot yo‘q. Kamida bitta yozuv kiriting.");
    return rows;
  }

  function metrics(tp, fp, fn, tn, threshold) {
    const ratio = (a, b) => b ? a / b : null;
    return {
      tp, fp, fn, tn, threshold,
      precision: ratio(tp, tp + fp),
      recall: ratio(tp, tp + fn),
      f1: ratio(2 * tp, 2 * tp + fp + fn),
      accuracy: ratio(tp + tn, tp + fp + fn + tn)
    };
  }

  function analyze(rows) {
    if (!Array.isArray(rows) || !rows.length || rows.length > LIMIT)
      throw new Error("Yozuvlar soni 1–50 000 oralig‘ida bo‘lsin.");
    const bins = grid.map(() => [0, 0]);
    let positives = 0;
    for (const { label, score } of rows) {
      if ((label !== 0 && label !== 1) || !Number.isFinite(score) || score < 0 || score > 1)
        throw new Error("Yaroqsiz sinf yoki ball.");
      // Last grid value <= score. floor(score * 100) would misplace 0.29.
      let lo = 0, hi = grid.length;
      while (hi - lo > 1) {
        const mid = (lo + hi) >> 1;
        if (grid[mid] <= score) lo = mid;
        else hi = mid;
      }
      bins[lo][label]++;
      positives += label;
    }
    const points = [];
    let tp = 0, fp = 0;
    for (let i = grid.length - 1; i >= 0; i--) {
      tp += bins[i][1];
      fp += bins[i][0];
      points[i] = metrics(tp, fp, positives - tp, rows.length - positives - fp, grid[i]);
    }
    // Avoid recommending a threshold when there is only one observed class.
    let best = null;
    if (positives && positives < rows.length) {
      best = 0;
      for (let i = 1; i < points.length; i++) {
        const a = points[i], b = points[best];
        // Compare F1 as fractions, then prefer fewer false positives and a higher tick.
        const delta = a.tp * (positives + b.tp + b.fp) - b.tp * (positives + a.tp + a.fp);
        if (delta > 0 || (delta === 0 && a.fp <= b.fp)) best = i;
      }
    }
    return { points, best, positives };
  }

  function mistakes(rows, tick, kind = "all") {
    if (!Number.isInteger(tick) || tick < 0 || tick > 100 || !["all", "FP", "FN"].includes(kind))
      throw new Error("Chegara yoki xato turi noto‘g‘ri.");
    const threshold = grid[tick];
    const output = [];
    for (const row of rows) {
      const prediction = Number(row.score >= threshold);
      if (prediction === row.label) continue;
      const error = prediction ? "FP" : "FN";
      if (kind === "all" || kind === error)
        output.push({ ...row, prediction, error, threshold });
    }
    return output;
  }

  const decimal = n => n.toFixed(8).replace(/0+$/, "").replace(/\.$/, "");
  function toCSV(errors) {
    const lines = ["line,label,score,prediction,error,threshold"];
    for (const e of errors)
      lines.push([e.line, e.label, decimal(e.score), e.prediction, e.error, e.threshold.toFixed(2)].join(","));
    return lines.join("\r\n") + "\r\n";
  }

  const api = { MAX_BYTES, parseCSV, analyze, mistakes, decimal, toCSV };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Mezon = api;
})(globalThis);
