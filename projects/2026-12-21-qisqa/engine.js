/* Qisqa — dependency-free extractive summarization for Uzbek text. */
(function (root, build) {
  "use strict";
  if (typeof module === "object" && module.exports) module.exports = build();
  else root.Qisqa = build();
})(globalThis, function () {
  "use strict";

  const limits = Object.freeze({ chars: 30000, sentences: 180, output: 10 });
  const stop = new Set((
    "va ham yoki lekin biroq chunki bilan uchun kabi esa bu shu u uni unga uning " +
    "bir har juda agar hamda haqida keyin so'ng bo'lib bo'lgan bo'ladi edi " +
    "bor yo'q deb orqali faqat eng boshqa hamma o'z ko'ra qilib mumkin " +
    "ва ҳам ёки лекин бироқ чунки билан учун каби эса бу шу у уни унга унинг бир ҳар " +
    "жуда агар ҳамда ҳақида кейин сўнг бўлиб бўлган бўлади эди бор йўқ деб орқали " +
    "фақат энг бошқа ҳамма ўз кўра қилиб мумкин"
  ).split(" "));

  function tokens(text) {
    return text.normalize("NFKC").toLowerCase()
      .replace(/[‘’ʻʼ‛\u0060´]/gu, "'")
      .match(/[\p{L}\p{N}]+(?:'[\p{L}\p{N}]+)*/gu) || [];
  }

  // Keep decimals, domains and initials intact. Each nonempty line is a unit.
  function splitSentences(text) {
    const parts = [];
    for (const raw of text.split(/\r\n?|\n/u)) {
      const line = raw.trim();
      let start = 0;
      const push = end => {
        const sentence = line.slice(start, end).trim();
        if (/[\p{L}\p{N}]/u.test(sentence)) parts.push(sentence);
        start = end;
      };
      for (const m of line.matchAll(/[.!?…]+["'»”’)\]]*(?=\s|$)/gu)) {
        const end = m.index + m[0].length;
        if (m[0] === "." && end < line.length) {
          const left = line.slice(Math.max(start, m.index - 12), m.index);
          if (/(?:^|\s)(?:\p{Lu}|[Ss]h|[Cc]h|[Dd]r|[Pp]rof|[Mm]as|[Hh]k)$/u.test(left)) continue;
        }
        push(end);
      }
      push(line.length);
    }
    return parts;
  }

  function termCounts(words) {
    const counts = new Map();
    for (const word of words) {
      if (word.length < 2 || stop.has(word)) continue;
      counts.set(word, (counts.get(word) || 0) + 1);
    }
    return counts;
  }

  // Inverted index avoids traversing unrelated vocabulary for each pair.
  function graph(rows) {
    const n = rows.length;
    const postings = new Map();
    const edges = Array.from({ length: n }, () => new Float64Array(n));
    for (const row of rows) {
      for (const word of row.terms.keys()) {
        if (!postings.has(word)) postings.set(word, []);
        postings.get(word).push(row.id);
      }
    }
    for (const row of rows) {
      let norm = 0;
      for (const [word, freq] of row.terms) {
        const df = postings.get(word).length;
        const weight = (1 + Math.log(freq)) * (1 + Math.log((n + 1) / (df + 1)));
        row.terms.set(word, weight);
        norm += weight * weight;
      }
      for (const [word, weight] of row.terms) {
        row.terms.set(word, weight / Math.sqrt(norm));
      }
    }
    for (const [word, ids] of postings) {
      for (let p = 0; p < ids.length; p++) {
        const i = ids[p];
        for (let q = p + 1; q < ids.length; q++) {
          const j = ids[q];
          const contribution = rows[i].terms.get(word) * rows[j].terms.get(word);
          edges[i][j] += contribution;
          edges[j][i] += contribution;
        }
      }
    }
    return edges;
  }

  function rank(edges) {
    const n = edges.length;
    const sums = edges.map(row => row.reduce((a, b) => a + b, 0));
    const d = 0.85;
    let scores = Array(n).fill(1 / n);
    for (let step = 0; step < 80; step++) {
      const dangling = scores.reduce((sum, score, i) => sums[i] ? sum : sum + score, 0);
      const next = Array(n).fill((1 - d + d * dangling) / n);
      for (let i = 0; i < n; i++) {
        if (!sums[i]) continue;
        const scale = d * scores[i] / sums[i];
        for (let j = 0; j < n; j++) next[j] += scale * edges[i][j];
      }
      const change = next.reduce((s, x, i) => s + Math.abs(x - scores[i]), 0);
      scores = next;
      if (change < 1e-9) break;
    }
    return scores;
  }

  // Trade centrality against repeated content. Source order breaks ties.
  function select(scores, edges, count) {
    const peak = Math.max(...scores);
    const chosen = new Set();
    const overlaps = new Float64Array(scores.length);
    while (chosen.size < count) {
      let best = -1;
      let bestValue = -Infinity;
      for (let i = 0; i < scores.length; i++) {
        if (chosen.has(i)) continue;
        const value = 0.68 * scores[i] / peak - 0.32 * overlaps[i];
        if (value > bestValue + 1e-10) {
          bestValue = value;
          best = i;
        }
      }
      chosen.add(best);
      overlaps.forEach((x, i) => { overlaps[i] = Math.max(x, edges[best][i]); });
    }
    return chosen;
  }

  function summarize(text, count = 3) {
    if (typeof text !== "string") throw new TypeError("Matn kiriting.");
    if (!Number.isInteger(count) || count < 1 || count > limits.output) {
      throw new RangeError("1 dan 10 gacha gap tanlang.");
    }
    if (text.length > limits.chars) throw new RangeError("Matn 30 000 belgidan oshmasin.");
    const sentences = splitSentences(text);
    if (!sentences.length) throw new RangeError("Kamida bitta mazmunli gap kiriting.");
    if (sentences.length > limits.sentences) throw new RangeError("Bir safar 180 tagacha gap kiriting.");

    const seen = new Set();
    const rows = [];
    sentences.forEach((sentence, index) => {
      const words = tokens(sentence);
      const key = words.join(" ");
      if (!key || seen.has(key)) return;
      seen.add(key);
      rows.push({ id: rows.length, number: index + 1, text: sentence, terms: termCounts(words) });
    });
    if (!rows.length) throw new RangeError("Matnda so‘z topilmadi.");
    const edges = graph(rows);
    const scores = rank(edges);
    const chosen = select(scores, edges, Math.min(rows.length, count));
    const details = rows.map(({ id, number, text, terms }) => {
      const links = [];
      const shared = new Map();
      edges[id].forEach((value, j) => {
        if (value <= 0) return;
        links.push({ number: rows[j].number, similarity: Math.min(1, value) });
        for (const [term, w] of terms) {
          const other = rows[j].terms.get(term);
          if (other) shared.set(term, (shared.get(term) || 0) + w * other);
        }
      });
      const keywords = [...shared].sort((a, b) => b[1] - a[1]).slice(0, 5).map(pair => pair[0]);
      return { number, text, score: scores[id], selected: chosen.has(id), keywords, links };
    });
    const selected = details.filter(s => s.selected);
    const summary = selected.map(s => s.text).join(" ");
    const before = tokens(text).length;
    const after = tokens(summary).length;
    return {
      summary, details, before, after, total: sentences.length,
      duplicates: sentences.length - rows.length,
      saved: Math.round(100 * (1 - after / before))
    };
  }

  return Object.freeze({ summarize, splitSentences, tokens, limits });
});
