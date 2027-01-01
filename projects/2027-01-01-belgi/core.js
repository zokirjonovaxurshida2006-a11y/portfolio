"use strict";

const Belgi = (() => {
  const labels = { PER: "Shaxs", LOC: "Joy", ORG: "Tashkilot", DATE: "Sana" };
  const limit = 500;

  // JS regex offsets count UTF-16 units. Dataset offsets count Unicode code points.
  // Keep apostrophes inside words and after a final o/g, and keep internal hyphens.
  const pattern = /(?:(?![ʻʼ])[\p{L}\p{M}\p{N}]|(?<=[\p{L}\p{M}\p{N}])[’‘'ʻʼ`\-‑](?=[\p{L}\p{N}])|(?<=[ogOG])[’‘'ʻʼ`])+|\S/gu;

  function tokenize(text) {
    const tokens = [];
    let offset = 0, previous = 0;
    for (const match of text.matchAll(pattern)) {
      const value = match[0];
      const gap = text.slice(previous, match.index);
      const start = offset + [...gap].length;
      const end = start + [...value].length;
      tokens.push({ value, gap, start, end });
      offset = end;
      previous = match.index + value.length;
    }
    return tokens;
  }

  function row({ text, entities = [], reviewed = false }) {
    if (typeof text !== "string" || !text.trim() || /[\r\n\p{Cs}]/u.test(text))
      throw Error("Bir satrli, bo‘sh bo‘lmagan matn kerak.");
    if ([...text].length > limit) throw Error("Gap 500 belgidan oshmasin.");
    const tokens = tokenize(text);
    if (typeof reviewed !== "boolean" || !Array.isArray(entities) || entities.length > tokens.length)
      throw Error("entities ro‘yxati yoki reviewed qiymatini tekshiring.");
    const starts = new Set(tokens.map(t => t.start));
    const ends = new Set(tokens.map(t => t.end));
    const clean = entities.map(entity => {
      const { start, end, label } = entity ?? {};
      if (!starts.has(start) || !ends.has(end) || end <= start || !Object.keys(labels).includes(label))
        throw Error("Belgi turi yoki so‘z chegarasi noto‘g‘ri.");
      return { start, end, label };
    }).sort((a, b) => a.start - b.start);
    if (clean.some((e, i) => i && clean[i - 1].end > e.start))
      throw Error("Belgilar kesishmasligi kerak.");
    return { text, tokens, entities: clean, reviewed };
  }

  function read(input, format = "txt") {
    const rows = [];
    const lines = input.replace(/^\uFEFF/, "").split(/\r\n?|\n/);
    for (const [i, line] of lines.entries()) {
      if (!line.trim()) continue;
      if (rows.length >= limit) throw Error("Ko‘pi bilan 500 ta gap yuklang.");
      try {
        const data = format === "jsonl" ? JSON.parse(line) : { text: line };
        if (typeof data?.text !== "string") throw Error("text maydoni kerak.");
        rows.push(row(data));
      } catch (error) {
        const reason = error instanceof SyntaxError ? "JSON sintaksisini tekshiring." : error.message;
        throw Error(`${i + 1}-satr. ${reason}`);
      }
    }
    if (!rows.length) throw Error("Kamida bitta gap kiriting.");
    return rows;
  }

  function annotate(item, a, b, label) {
    const start = item.tokens[Math.min(a, b)]?.start;
    const end = item.tokens[Math.max(a, b)]?.end;
    if (start === undefined || end === undefined) throw Error("Avval so‘z tanlang.");
    const others = item.entities.filter(e => e.start !== start || e.end !== end);
    if (others.some(e => e.start < end && start < e.end))
      throw Error("Bu oraliqda belgi bor. Avval uni o‘chiring.");
    if (label !== null) others.push({ start, end, label });
    return row({ text: item.text, entities: others });
  }

  function jsonl(rows) {
    return rows.map(({ text, entities, reviewed }) =>
      JSON.stringify({ text, entities, reviewed })).join("\n") + "\n";
  }

  function bio(rows) {
    const ready = rows.filter(item => item.reviewed);
    if (!ready.length) throw Error("Avval kamida bitta gapni tasdiqlang.");
    return ready.map(({ tokens, entities }) => {
      let i = 0;
      return tokens.map(({ value, start }) => {
        while (entities[i]?.end <= start) i++;
        const e = entities[i];
        const tag = e && start >= e.start ? (start === e.start ? "B-" : "I-") + e.label : "O";
        return value + "\t" + tag;
      }).join("\n");
    }).join("\n\n") + "\n";
  }

  return { labels, tokenize, row, read, annotate, jsonl, bio };
})();

if (typeof module !== "undefined") module.exports = Belgi;
