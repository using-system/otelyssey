// The sea of the chart, alive: telemetry drifts from the code that writes it to those who read it,
// around the islands scripts/seachart.py drew. Also the harbours' notes, keyboard and courses.

import { calm } from "./common.js";

const SVG = "http://www.w3.org/2000/svg";
const sea = document.querySelector(".sea");
const canvas = sea.querySelector("canvas");
const pen = canvas.getContext("2d");
const charts = [...sea.querySelectorAll(".chart")];
const shownChart = () => charts.find((chart) => chart.getBoundingClientRect().width > 0) ?? charts[0];

// --- the currents

const CELL = 10;
const SIGNALS = ["traces", "metrics", "logs"];
let size = { w: 0, h: 0 };
let grid = [];
let columns = 0;
let drops = [];
let inks = [];
let pointer = null;
// the sea fills over its first frames rather than in one long task
let warming = 0;
// where the water stays calm: under the words that have to be read
let still = new Uint8Array();

function islandsInPixels(chart, scale, left, top) {
  return [...chart.querySelectorAll(".island")].map(({ dataset: d }) => ({
    x: d.cx * scale + left,
    y: d.cy * scale + top,
    rx: d.rx * scale * 1.02,
    ry: d.ry * scale * 1.02,
  }));
}

// eastward, wandering, and sliding along the coasts; null on land
function flow(x, y, islands, unit) {
  const a = x / unit;
  const b = y / unit;
  let u = 1 + 0.35 * Math.sin(b * 0.011 + a * 0.004) + 0.3 * Math.cos(b * 0.021 - a * 0.006);
  let v = 0.55 * Math.sin(a * 0.0075 + b * 0.005) + 0.4 * Math.cos(a * 0.014 - b * 0.011);
  for (const isle of islands) {
    const dx = (x - isle.x) / isle.rx;
    const dy = (y - isle.y) / isle.ry;
    const box = (Math.abs(dx) ** 2.7 + Math.abs(dy) ** 2.7) ** (1 / 2.7);
    if (box < 0.94) return null;
    if (box > 2.1) continue;
    let nx = (Math.sign(dx) * Math.abs(dx) ** 1.7) / isle.rx;
    let ny = (Math.sign(dy) * Math.abs(dy) ** 1.7) / isle.ry;
    const length = Math.hypot(nx, ny) || 1;
    nx /= length;
    ny /= length;
    const inward = u * nx + v * ny;
    const near = ((2.1 - box) / 1.1) ** 1.4;
    if (inward < 0) {
      u -= inward * nx * Math.min(1.15, near * 1.15);
      v -= inward * ny * Math.min(1.15, near * 1.15);
      // what comes straight at a coast has to choose a side
      const side = dy >= 0 ? 1 : -1;
      u += -ny * side * near * 0.25 * nx;
      v += side * near * 0.45 * Math.abs(nx);
    }
  }
  return [u, v];
}

function launch(drop, anywhere) {
  drop.x = anywhere || Math.random() < 0.85 ? Math.random() * size.w : -4;
  drop.y = Math.random() * size.h;
  drop.life = 90 + Math.random() * 200;
  // the three signals run in bands that mix, as in the marketplace's banner
  const band = (drop.y / size.h) * 3 + (Math.random() - 0.5) * 1.5;
  drop.ink = Math.max(0, Math.min(2, Math.floor(band)));
  return drop;
}

function survey() {
  const box = sea.getBoundingClientRect();
  const chart = shownChart();
  const frame = chart.getBoundingClientRect();
  if (!box.width || !frame.width) return;
  // a phone's screen is dense and its processor is not: fewer pixels there
  const ratio = Math.min(innerWidth < 721 ? 1.5 : 2, devicePixelRatio || 1);
  size = { w: box.width, h: box.height };
  canvas.width = Math.round(size.w * ratio);
  canvas.height = Math.round(size.h * ratio);
  pen.setTransform(ratio, 0, 0, ratio, 0, 0);
  const units = chart.viewBox.baseVal.width;
  const scale = frame.width / units;
  chart.style.setProperty("--unit", (1 / scale).toFixed(3));
  const islands = islandsInPixels(chart, scale, frame.left - box.left, frame.top - box.top);
  const unit = Math.max(0.35, Math.min(1, size.w / 1440));
  columns = Math.ceil(size.w / CELL) + 1;
  grid = [];
  for (let y = 0; y <= size.h + CELL; y += CELL) {
    for (let i = 0; i < columns; i++) grid.push(flow(i * CELL, y, islands, unit));
  }
  still = new Uint8Array(grid.length);
  const read = [...chart.querySelectorAll(".port text"), ...sea.parentElement.querySelectorAll(".or a, .legend li")];
  for (const words of read) {
    const at = words.getBoundingClientRect();
    if (!at.width) continue;
    for (let y = at.top - box.top; y <= at.bottom - box.top; y += CELL / 2) {
      for (let x = at.left - box.left - 4; x <= at.right - box.left + 4; x += CELL) {
        still[Math.floor(y / CELL) * columns + Math.floor(x / CELL)] = 1;
      }
    }
  }
  const many = Math.min(1500, Math.round((size.w * size.h) / 760));
  drops = Array.from({ length: many }, () => launch({}, true));
  readInks();
  warming = calm.matches ? 0 : 12;
}

function readInks() {
  const style = getComputedStyle(sea);
  inks = SIGNALS.map((signal) => {
    const probe = document.createElement("i");
    probe.className = `ink-${signal}`;
    sea.append(probe);
    const ink = getComputedStyle(probe).color;
    probe.remove();
    return ink;
  });
  pen.lineWidth = parseFloat(style.getPropertyValue("--current-width")) || 1.2;
  pen.lineCap = "round";
}

function drift(fade) {
  if (fade) {
    pen.globalCompositeOperation = "destination-out";
    pen.globalAlpha = 0.04;
    pen.fillRect(0, 0, size.w, size.h);
  }
  pen.globalCompositeOperation = "source-over";
  pen.globalAlpha = 0.75;
  const paths = inks.map(() => new Path2D());
  for (const drop of drops) {
    const cell = Math.floor(drop.y / CELL) * columns + Math.floor(drop.x / CELL);
    const at = grid[cell];
    if (!at || --drop.life < 0 || drop.x > size.w || drop.y < 0 || drop.y > size.h) {
      launch(drop, false);
      if (drop.x < 0) drop.x = 0;
      continue;
    }
    let [u, v] = at;
    if (pointer) {
      const dx = drop.x - pointer.x;
      const dy = drop.y - pointer.y;
      const d2 = dx * dx + dy * dy;
      if (d2 < 14400) {
        // a hand in the water: the current parts around it and swirls behind
        const force = (1 - d2 / 14400) * 1.9;
        const d = Math.sqrt(d2) || 1;
        u += (dx / d - dy / d) * force;
        v += (dy / d + dx / d) * force;
      }
    }
    const x = drop.x + u * 0.95;
    const y = drop.y + v * 0.95;
    if (!still[cell]) {
      paths[drop.ink].moveTo(drop.x, drop.y);
      paths[drop.ink].lineTo(x, y);
    }
    drop.x = x;
    drop.y = y;
  }
  paths.forEach((path, i) => {
    pen.strokeStyle = inks[i];
    pen.stroke(path);
  });
}

let running = 0;
let seen = true;
let beat = 0;
function loop() {
  running = requestAnimationFrame(loop);
  // one frame in two on a small screen: a battery is there too
  beat ^= 1;
  if (beat && innerWidth < 721) return;
  for (let i = warming > 0 ? 6 : 1; i > 0; i--) drift(true);
  if (warming > 0) warming--;
}
function sail() {
  cancelAnimationFrame(running);
  running = 0;
  if (calm.matches) {
    // no motion asked for: the same currents, drawn once as lines
    pen.clearRect(0, 0, size.w, size.h);
    for (let i = 0; i < 46; i++) drift(false);
  } else if (seen && !document.hidden) {
    loop();
  }
}

survey();
sail();
new IntersectionObserver(([entry]) => {
  if (seen === entry.isIntersecting) return;
  seen = entry.isIntersecting;
  sail();
}).observe(sea);
document.addEventListener("visibilitychange", sail);
calm.addEventListener("change", sail);
let waiting;
new ResizeObserver(() => {
  const box = sea.getBoundingClientRect();
  if (Math.abs(box.width - size.w) < 1 && Math.abs(box.height - size.h) < 1) return;
  clearTimeout(waiting);
  waiting = setTimeout(() => {
    survey();
    sail();
  }, 120);
}).observe(sea);
addEventListener("themechange", () => {
  readInks();
  pen.clearRect(0, 0, size.w, size.h);
  if (calm.matches) sail();
});
sea.parentElement.addEventListener("pointermove", (event) => {
  if (event.pointerType === "touch") return;
  const box = sea.getBoundingClientRect();
  pointer = { x: event.clientX - box.left, y: event.clientY - box.top };
});
sea.parentElement.addEventListener("pointerleave", () => (pointer = null));

// --- which harbours answer

// `names`: the plugins that match, or null for all of them
export function beacon(names) {
  for (const chart of charts) {
    chart.classList.toggle("searching", names !== null);
    for (const port of chart.querySelectorAll(".port")) {
      port.classList.toggle("hit", names !== null && names.has(port.dataset.port));
    }
    for (const island of chart.querySelectorAll(".island")) {
      const ports = [...island.querySelectorAll(".port")];
      const hits = names === null ? ports.length : ports.filter((p) => names.has(p.dataset.port)).length;
      const count = island.querySelector(".count");
      const noun = ports.length === 1 ? "plugin" : "plugins";
      count.textContent = names === null ? `${ports.length} ${noun}` : `${hits} of ${ports.length}`;
      island.classList.toggle("silent", names !== null && hits === 0);
    }
    roam(chart);
  }
}

// --- one tab stop for the chart, arrows inside

function roam(chart) {
  const ports = [...chart.querySelectorAll("a.port")];
  const open = ports.filter((port) => !chart.classList.contains("searching") || port.classList.contains("hit"));
  for (const port of ports) port.setAttribute("tabindex", "-1");
  open[0]?.setAttribute("tabindex", "0");
  chart.roaming = open;
}
for (const chart of charts) {
  roam(chart);
  chart.addEventListener("keydown", (event) => {
    const at = chart.roaming.indexOf(document.activeElement);
    if (at < 0) return;
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const next = chart.roaming[(at + step + chart.roaming.length) % chart.roaming.length];
    chart.roaming[at].setAttribute("tabindex", "-1");
    next.setAttribute("tabindex", "0");
    next.focus();
  });
}

// --- a harbour's note, and the other shores it trades with

const note = document.querySelector(".note");
function describe(port) {
  const entry = document.querySelector(`.entry[data-name="${CSS.escape(port.dataset.port)}"]`);
  if (!note || !entry) return;
  const title = document.createElement("strong");
  title.textContent = port.dataset.port;
  const about = document.createElement("p");
  about.textContent = entry.querySelector(".entry-about").textContent;
  note.replaceChildren(title, about, entry.querySelector(".legs").cloneNode(true), entry.querySelector(".tested").cloneNode(true));
  note.hidden = false;
  const hero = note.offsetParent;
  const edge = hero.getBoundingClientRect();
  const spot = port.querySelector(".dot").getBoundingClientRect();
  // over the island, so that the harbour's own name stays in sight
  const west = port.dataset.side === "-1";
  const wanted = (west ? spot.right + 14 : spot.left - note.offsetWidth - 14) - edge.left - hero.clientLeft;
  const left = Math.max(12, Math.min(wanted, hero.clientWidth - note.offsetWidth - 12));
  const middle = spot.top - edge.top - hero.clientTop;
  // pushed back by the frame it would cover the name: above it then
  const top = Math.abs(left - wanted) < 2 ? middle - note.offsetHeight / 2 : middle - note.offsetHeight - 20;
  note.style.left = `${left}px`;
  note.style.top = `${Math.max(12, Math.min(top, hero.clientHeight - note.offsetHeight - 12))}px`;
  trade(port, entry.dataset.category.split(" ").slice(1));
}
function trade(port, others) {
  const chart = port.closest(".chart");
  const course = chart.querySelector(".course");
  course.replaceChildren();
  const [x, y] = [Number(port.dataset.x), Number(port.dataset.y)];
  for (const category of others) {
    const isle = chart.querySelector(`.island[data-island="${CSS.escape(category)}"]`);
    if (!isle) continue;
    const { cx, cy } = isle.dataset;
    const bend = (Number(cx) - x) * 0.16;
    const d = `M${x} ${y}Q${(x + Number(cx)) / 2} ${(y + Number(cy)) / 2 - Math.abs(bend) - 24} ${cx} ${cy}`;
    course.append(line(d));
  }
}
function line(d) {
  const path = document.createElementNS(SVG, "path");
  path.setAttribute("d", d);
  return path;
}
if (note) {
  const hide = () => {
    note.hidden = true;
    for (const chart of charts) chart.querySelector(".course").replaceChildren();
  };
  for (const port of sea.querySelectorAll("a.port")) {
    port.addEventListener("pointerenter", () => describe(port));
    port.addEventListener("focus", () => describe(port));
    port.addEventListener("pointerleave", hide);
    port.addEventListener("blur", hide);
  }
}

// --- a course to the plugins the guide found, and the ship on it

let voyage = 0;
export function sailTo(names) {
  cancelAnimationFrame(voyage);
  const chart = shownChart();
  const course = chart.querySelector(".course");
  for (const port of chart.querySelectorAll(".port")) {
    port.classList.toggle("pick-port", names.includes(port.dataset.port));
  }
  course.replaceChildren();
  const frame = chart.viewBox.baseVal;
  const scale = Math.max(0.4, frame.width / 1440);
  const stops = names
    .map((name) => chart.querySelector(`.port[data-port="${CSS.escape(name)}"]`))
    .filter(Boolean)
    .map((port) => {
      const isle = port.closest(".island").dataset;
      const north = { x: Number(isle.cx), y: isle.cy - isle.ry * 1.1 - 34 * scale };
      return { x: Number(port.dataset.x), y: Number(port.dataset.y), side: Number(port.dataset.side), north };
    })
    .sort((a, b) => a.x - b.x || a.y - b.y);
  if (!stops.length) return;
  let from = { x: 40 * scale, y: Math.round(frame.height * 0.3), side: 1 };
  let d = `M${from.x} ${from.y}`;
  const turn = (to, side) => {
    const pull = 60 * scale + Math.abs(to.x - from.x) * 0.3;
    d += `C${from.x + from.side * pull} ${from.y} ${to.x + side * pull} ${to.y} ${to.x} ${to.y}`;
  };
  for (const stop of stops) {
    // an east coast is reached by rounding the north of its island
    if (stop.side > 0 && from.x < stop.north.x) {
      turn(stop.north, -1);
      from = { ...stop.north, side: 1 };
    }
    turn(stop, stop.side);
    from = stop;
  }
  const path = line(d);
  const vessel = document.createElementNS(SVG, "g");
  vessel.setAttribute("class", "vessel");
  const mark = document.querySelector(".brand .ship").cloneNode(true);
  mark.setAttribute("width", "40");
  mark.setAttribute("height", "40");
  mark.setAttribute("x", "-20");
  mark.setAttribute("y", "-34");
  vessel.append(mark);
  course.append(path, vessel);
  const length = path.getTotalLength();
  const unit = Number(chart.style.getPropertyValue("--unit")) || 1;
  const place = (part) => {
    const { x, y } = path.getPointAtLength(length * part);
    // it comes to rest above the name of its last harbour
    vessel.setAttribute("transform", `translate(${x} ${y - 10 * unit * part}) scale(${Math.min(2.6, unit)})`);
  };
  if (calm.matches) return place(1);
  const started = performance.now();
  const time = 900 + Math.min(1600, length);
  const step = (now) => {
    const t = Math.min(1, (now - started) / time);
    place(t < 0.5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2);
    if (t < 1) voyage = requestAnimationFrame(step);
  };
  voyage = requestAnimationFrame(step);
}
