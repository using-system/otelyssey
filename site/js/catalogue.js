// Search, filters and order of the home page: the rows are in the page already, the state is in
// the address, and the chart answers to both.

import { beacon } from "./chart.js";
import { el, hoist, initials, pageOf } from "./common.js";

const form = document.getElementById("filters");
const hail = document.getElementById("hail");
const query = document.getElementById("q");
const list = document.querySelector(".entries");
const rows = [...list.children];
const count = document.querySelector(".count[role=status]");
const nothing = document.querySelector(".nothing");
const show = document.querySelector(".hail button");
const hits = document.querySelector(".hits");
const panel = document.querySelector(".panel");
const opener = document.querySelector(".open-filters");
const done = panel.querySelector(".done");
const phone = matchMedia("(max-width: 720px)");
const FACETS = ["category", "has", "hooks", "tested"];
const SELECTS = ["host", "sort"];

const reset = Object.assign(document.createElement("button"), { type: "button", className: "clear quiet" });
reset.textContent = "Clear the filters";
count.after(reset);

const words = (text) => text.toLowerCase().split(/[\s,]+/).filter(Boolean);
const boxes = (name) => [...form.querySelectorAll(`input[name="${name}"]`)];

function read() {
  const state = { q: query.value.trim(), host: form.elements.host.value, sort: form.elements.sort.value };
  for (const name of FACETS) state[name] = boxes(name).filter((b) => b.checked).map((b) => b.value);
  return state;
}

function fits(row, state) {
  const data = row.dataset;
  const text = `${data.words}\n${(data.skills ?? "").toLowerCase()}`;
  if (!words(state.q).every((word) => text.includes(word))) return false;
  if (state.host && !data.host.split(" ").includes(state.host)) return false;
  // what it brings adds up, the others are a choice
  if (!state.has.every((value) => data.has.split(" ").includes(value))) return false;
  return ["category", "hooks", "tested"].every(
    (name) => !state[name].length || data[name].split(" ").some((value) => state[name].includes(value)),
  );
}

// the skills that answer the search, in the row: those with the most of its words
const NAMED = 3;
function nameSkills(row, state) {
  row.querySelector(".entry-skills")?.remove();
  const all = words(state.q);
  if (!all.length || !row.dataset.skills) return;
  const scored = row.dataset.skills
    .split("\n")
    .map((skill) => [skill, all.filter((word) => skill.toLowerCase().includes(word)).length]);
  const best = Math.max(...scored.map(([, score]) => score));
  if (!best) return;
  const found = scored.filter(([, score]) => score === best).map(([skill]) => skill);
  const more = found.length - NAMED;
  row.querySelector(".entry-main").append(
    el(
      "p",
      { class: "entry-skills" },
      found.length === 1 ? "Its skill " : "Its skills ",
      ...found.slice(0, NAMED).flatMap((skill, i) => [i ? ", " : "", el("b", {}, skill)]),
      more > 0 ? ` and ${more} more` : "",
    ),
  );
}

// a name that says the word comes before a description that mentions it
function closeness(row, state) {
  const all = words(state.q);
  if (!all.length) return 0;
  const { name } = row.dataset;
  return -all.reduce((sum, w) => sum + (name.startsWith(w) ? 3 : name.includes(w) ? 2 : 0), 0);
}
const ORDERS = {
  "": (a, b) => a.dataset.rank - b.dataset.rank,
  stars: (a, b) => b.dataset.stars - a.dataset.stars,
  new: (a, b) => b.dataset.listed.localeCompare(a.dataset.listed),
  name: (a, b) => a.dataset.name.localeCompare(b.dataset.name),
};

function address(state) {
  const url = new URL(location.href);
  for (const name of [...FACETS, ...SELECTS, "q"]) url.searchParams.delete(name);
  if (state.q) url.searchParams.set("q", state.q);
  for (const name of SELECTS) if (state[name]) url.searchParams.set(name, state[name]);
  for (const name of FACETS) if (state[name].length) url.searchParams.set(name, state[name].join(","));
  return url.href.replaceAll("%2C", ",");
}

function update({ keep = true } = {}) {
  const state = read();
  const found = rows.filter((row) => fits(row, state));
  const order = ORDERS[state.sort] ?? ORDERS[""];
  found.sort((a, b) => (state.sort ? 0 : closeness(a, state) - closeness(b, state)) || order(a, b) || ORDERS[""](a, b));
  for (const row of rows) row.hidden = true;
  for (const row of found) {
    row.hidden = false;
    nameSkills(row, state);
  }
  list.append(...found);
  const narrowed = Boolean(state.q || state.host || FACETS.some((name) => state[name].length));
  const noun = (n) => `${n} plugin${n === 1 ? "" : "s"}`;
  count.textContent = narrowed ? `${found.length} of ${noun(rows.length)}` : noun(rows.length);
  const offer = narrowed ? (found.length ? `Show ${noun(found.length)}` : "No match") : "Show plugins";
  show.textContent = offer;
  done.textContent = offer;
  const filters = FACETS.reduce((sum, name) => sum + state[name].length, 0) + (state.host ? 1 : 0);
  opener.textContent = filters ? `Filters (${filters})` : "Filters";
  // where the chart has no room for names, the first answers stand under the search
  hits.hidden = !state.q || !found.length;
  hits.replaceChildren(
    ...(state.q ? found.slice(0, 3) : []).map(({ dataset: { name } }) =>
      el("li", {}, el("a", { href: pageOf(name) }, hoist(initials(name)), el("span", {}, name))),
    ),
  );
  reset.hidden = !narrowed;
  nothing.hidden = found.length > 0;
  beacon(narrowed ? new Set(found.map((row) => row.dataset.name)) : null);
  if (keep) {
    try {
      history.replaceState(null, "", address(state));
    } catch {
      // a browser that limits how often an address changes: the next change writes it
    }
  }
}

function load() {
  const params = new URLSearchParams(location.search);
  query.value = hail.value = params.get("q") ?? "";
  for (const name of SELECTS) {
    form.elements[name].value = params.get(name) ?? "";
    if (form.elements[name].selectedIndex < 0) form.elements[name].value = "";
  }
  for (const name of FACETS) {
    const values = (params.get(name) ?? "").split(",");
    for (const box of boxes(name)) box.checked = values.includes(box.value);
  }
  update({ keep: false });
}

// --- the phone's panel

opener.addEventListener("click", () => {
  panel.removeAttribute("role");
  panel.showModal();
  panel.querySelector(".panel-head strong").focus();
});
panel.addEventListener("close", () => {
  panel.setAttribute("role", "group");
  if (phone.matches) goToList();
});
panel.addEventListener("click", (event) => {
  // the button that closes, or the page seen behind
  if (event.target === panel || event.target.closest(".close")) panel.close();
});
phone.addEventListener("change", () => panel.open && panel.close());
// above the phone's keyboard: the field goes to the top, its answers follow it
for (const field of [hail, query]) {
  field.addEventListener("focus", () => {
    if (!phone.matches) return;
    setTimeout(() => (field === hail ? hail.form : form).scrollIntoView({ block: "start" }), 250);
  });
}

const goToList = () => document.getElementById("plugins").scrollIntoView();

query.addEventListener("input", () => {
  hail.value = query.value;
  update();
});
hail.addEventListener("input", () => {
  query.value = hail.value;
  update();
});
form.addEventListener("change", () => update());
form.addEventListener("submit", (event) => event.preventDefault());
hail.form.addEventListener("submit", (event) => {
  event.preventDefault();
  goToList();
});
for (const button of document.querySelectorAll(".clear")) {
  button.addEventListener("click", () => {
    hail.value = query.value = "";
    form.reset();
    update();
    if (!phone.matches) query.focus();
  });
}
for (const field of [hail, query]) {
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && field.value) {
      event.preventDefault();
      hail.value = query.value = "";
      update();
    } else if (event.key === "ArrowDown") {
      const first = list.querySelector(".entry:not([hidden]) h3 a");
      if (!first) return;
      event.preventDefault();
      first.focus();
    }
  });
}
list.addEventListener("keydown", (event) => {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  if (!step || !event.target.matches("h3 a")) return;
  event.preventDefault();
  const links = [...list.querySelectorAll(".entry:not([hidden]) h3 a")];
  const next = links[links.indexOf(event.target) + step];
  (next ?? (step < 0 ? query : event.target)).focus();
});
// an island's name keeps to its shore, without a new page
for (const link of document.querySelectorAll(".island-name")) {
  link.addEventListener("click", (event) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey) return;
    event.preventDefault();
    const { island } = link.closest(".island").dataset;
    for (const box of boxes("category")) box.checked = box.value === island;
    update();
    goToList();
  });
}
addEventListener("popstate", load);
load();
