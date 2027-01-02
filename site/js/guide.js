// "Which one for me?": four questions, answered in any order; the chart follows each answer.

import { beacon, sailTo } from "./chart.js";
import { calm, el, hoist, initials, pageOf, plugins, base } from "./common.js";
import { BACKENDS, NEEDS, STACK, choose, offered } from "./guide-logic.js";

const form = document.getElementById("questions");
const sight = document.querySelector(".sight");
const list = document.getElementById("picks");
const see = document.querySelector(".see");

function question(title, name, type, choices) {
  return el(
    "fieldset",
    { class: "question" },
    el("legend", {}, title),
    el(
      "div",
      { class: "choices" },
      choices.map(({ id, label }) =>
        el("label", {}, el("input", { type, name, value: id }), el("span", {}, label)),
      ),
    ),
  );
}

function read() {
  const data = new FormData(form);
  return {
    need: data.get("need") ?? "",
    backend: data.get("backend") ?? "",
    other: data.get("backend") === "other" ? data.get("other") : "",
    stack: data.getAll("stack"),
    host: data.get("host") ?? "",
  };
}

function write(answers) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(answers)) {
    if (value.length) params.set(name, Array.isArray(value) ? value.join(",") : value);
  }
  const search = params.toString().replaceAll("%2C", ",");
  history.replaceState(null, "", search ? `?${search}` : location.pathname);
}

function restore() {
  const params = new URLSearchParams(location.search);
  for (const name of ["need", "backend", "host", "stack"]) {
    const values = (params.get(name) ?? "").split(",");
    for (const box of form.querySelectorAll(`input[name="${name}"]`)) box.checked = values.includes(box.value);
  }
  form.elements.other.value = params.get("other") ?? "";
}

function card({ plugin, reasons }) {
  const needs = plugin.needs;
  return el(
    "li",
    {},
    el("h2", {}, hoist(initials(plugin.name)), el("a", { href: pageOf(plugin.name) }, plugin.name)),
    el("p", {}, plugin.publisher_text.description),
    el("h3", {}, "Why it fits"),
    el("ul", {}, reasons.map((reason) => el("li", {}, reason))),
    needs.length ? el("p", { class: "needs" }, `${plugin.mcp_servers.length === 1 ? "Its MCP server needs" : "Its MCP servers need"} ${needs.join("; ")}.`) : null,
    plugin.review ? null : el("p", { class: "needs" }, "No agent has tested it yet."),
  );
}

let before = "";
function answer(catalogue) {
  const answers = read();
  write(answers);
  const other = form.elements.other;
  other.closest("label").hidden = answers.backend !== "other";
  const { fitting, picks } = choose(catalogue, answers);
  const all = catalogue.plugins.length;
  const any = Object.values(answers).some((value) => value.length);
  beacon(any ? new Set(fitting) : null);
  if (!any) sight.textContent = `${all} plugins in sight.`;
  else if (!fitting.length) {
    sight.textContent = "No plugin fits all of this. Change an answer: each one you remove brings some back.";
  } else sight.textContent = `${fitting.length} of ${all} plugins in sight.`;
  const names = picks.map((pick) => pick.plugin.name);
  list.replaceChildren(...picks.map(card));
  see.hidden = !names.length;
  see.textContent = names.length === 1 ? "See the one that fits" : `See the ${names.length} that fit best`;
  if (names.length > 1) {
    list.append(
      el("li", { class: "picks-more" }, el("a", { class: "button", href: `${base}compare/?p=${names.map(encodeURIComponent).join(",")}` }, `Compare these ${names.length}`)),
    );
  }
  if (names.join() !== before) sailTo(names);
  before = names.join();
}

plugins().then(
  (catalogue) => {
    const hosts = new Map();
    for (const plugin of catalogue.plugins) {
      for (const [id, { label }] of Object.entries(plugin.install)) hosts.set(id, label);
    }
    const backends = [
      ...offered(catalogue.plugins, BACKENDS),
      { id: "other", label: "Another one" },
      { id: "none", label: "Nowhere yet" },
    ];
    const where = question("Where does your telemetry go?", "backend", "radio", backends);
    where.append(
      el(
        "label",
        { class: "other", hidden: true },
        "Its name",
        el("input", { type: "text", name: "other", autocomplete: "off", spellcheck: "false", maxlength: "60" }),
      ),
    );
    const clear = el("button", { type: "reset", class: "quiet" }, "Start again");
    form.append(
      question("What should your agent help with?", "need", "radio", NEEDS),
      where,
      question("What is your project made of?", "stack", "checkbox", offered(catalogue.plugins, STACK)),
      question(
        "Which coding agent do you use?",
        "host",
        "radio",
        [...hosts].map(([id, label]) => ({ id, label })),
      ),
      clear,
    );
    restore();
    form.addEventListener("input", (event) => {
      answer(catalogue);
      // the install steps under the picks follow the agent just named
      if (event.target.name !== "host") return;
      [...document.querySelectorAll(".aboard [role=tab]")].find((tab) => tab.dataset.host === event.target.value)?.click();
    });
    form.addEventListener("reset", () => setTimeout(() => answer(catalogue)));
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      list.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth" });
    });
    addEventListener("popstate", () => {
      restore();
      answer(catalogue);
    });
    answer(catalogue);
  },
  (error) => {
    sight.textContent = `${error.message} Reload the page, or open the list of plugins.`;
  },
);
