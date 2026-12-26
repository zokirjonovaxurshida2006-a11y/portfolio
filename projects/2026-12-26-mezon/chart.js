"use strict";

// The chart and the range share a 42px left and 14px right inset.
function createChart(svg, choose) {
  const ns = "http://www.w3.org/2000/svg";
  let points, tick, width, height, marker;
  const left = 42, right = 14, top = 14;
  const x = i => left + i * (width - left - right) / 100;
  const y = value => top + (1 - value) * (height - top - 31);

  function add(tag, attrs, parent = svg) {
    const node = document.createElementNS(ns, tag);
    for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
    parent.append(node);
    return node;
  }

  function cursor(index) {
    tick = index;
    if (!marker) return;
    marker.replaceChildren();
    add("line", { x1: x(tick), x2: x(tick), y1: top, y2: y(0), class: "cursor" }, marker);
    for (const key of ["precision", "recall", "f1"]) {
      const value = points[tick][key];
      if (value !== null)
        add("circle", { cx: x(tick), cy: y(value), r: 4.5, class: key }, marker);
    }
  }

  function draw(data, index) {
    points = data;
    tick = index;
    width = svg.clientWidth;
    height = svg.clientHeight;
    if (width < 80 || height < 60) return;
    svg.replaceChildren();
    const gradient = add("linearGradient", { id: "wash", x1: 0, x2: 0, y1: 0, y2: 1 }, add("defs", {}));
    add("stop", { offset: 0, "stop-color": "#7361ee", "stop-opacity": .16 }, gradient);
    add("stop", { offset: 1, "stop-color": "#7361ee", "stop-opacity": .01 }, gradient);
    for (const n of [0, 25, 50, 75, 100]) {
      const pos = y(n / 100);
      add("line", { x1: left, x2: x(100), y1: pos, y2: pos, class: "guide" });
      add("text", { x: left - 9, y: pos + 4, "text-anchor": "end" }).textContent = n + "%";
      add("text", { x: x(n), y: height - 8, "text-anchor": "middle" }).textContent = (n / 100).toFixed(2);
    }

    for (const key of ["f1", "recall", "precision"]) {
      // Undefined precision or F1 can only occur at the end of the scale.
      const values = data.map(p => p[key]).filter(v => v !== null);
      if (!values.length) continue;
      const line = values.map((v, i) => (i ? "L" : "M") + x(i) + " " + y(v)).join(" ");
      if (key === "f1")
        add("path", { d: line + "V" + y(0) + "H" + left + "Z", fill: "url(#wash)" });
      add("path", { d: line, class: "series " + key });
      if (values.length === 1) add("circle", { cx: left, cy: y(values[0]), r: 3, class: key });
    }
    marker = add("g", {});
    cursor(index);
  }

  svg.addEventListener("click", event => {
    const offset = event.clientX - svg.getBoundingClientRect().left - left;
    choose(Math.max(0, Math.min(100, Math.round(offset * 100 / (width - left - right)))));
  });
  new ResizeObserver(() => { if (points) draw(points, tick); }).observe(svg);
  return { draw, cursor };
}
