// Two or three plugins side by side, from the address: ?p=one,two,three

import { MAX_PICKS, el, hoist, initials, pageOf, pick, picked, plugins } from "./common.js";

const form = document.getElementById("choose");
const versus = document.getElementById("versus");

const stat = (value) => value.toLocaleString("en");
const points = (value) => `${+value.toFixed(1)}`;
const items = (values, none) =>
  values.length ? el("ul", {}, values.map((value) => el("li", {}, value))) : none;

// one bar per case, on the same 0 to 10: the agent alone, then with the plugin
function bars(review) {
  const bar = (name, value, label) => {
    const fill = el("i", { class: name });
    fill.style.width = `${value * 10}%`;
    return el("div", { class: "bar" }, el("span", {}, label), el("b", {}, fill), points(value));
  };
  return el(
    "div",
    { class: "bars" },
    bar("without", review.score_without, "Without"),
    bar("with", review.score_with, "With"),
  );
}

function tested(plugin) {
  const review = plugin.review;
  if (!review) return "Not tested yet";
  const parts = [];
  // a difference the method cannot tell from noise is not drawn as one
  if (review.effect === "gain" || review.effect === "loss") parts.push(bars(review));
  else if (review.effect === "none") {
    parts.push(el("p", {}, el("strong", {}, "No measurable gain"), `: ${points(review.score_without)} without, ${points(review.score_with)} with.`));
  } else parts.push(el("p", {}, el("strong", {}, "Not measured: only read")));
  parts.push(el("p", {}, review.verdict));
  const how = review.judge ? `${review.model}, scored by ${review.judge}` : review.model;
  parts.push(el("small", {}, `An AI agent, ${how}, on version ${review.version}, ${review.tested_at}.`));
  if (!review.of_listed_version) parts.push(el("small", {}, `The marketplace now lists another release: ${plugin.version}, commit ${plugin.repository.sha.slice(0, 12)}.`));
  return el("div", {}, parts);
}

const reviewed = (plugin) => JSON.stringify(plugin.review);

// the names once the release is read, else whether there are some
const MANY = 10;
function skills(plugin) {
  const names = plugin.skill_list?.map((skill) => skill.name);
  if (!names) return plugin.skills ? "Yes" : "None";
  const more = names.length - MANY;
  return items(more > 1 ? [...names.slice(0, MANY), `and ${more} others`] : names, "None");
}

// a term, what to show, what to compare it by
function lines(catalogue) {
  const title = (id) => catalogue.categories[id].title;
  const hosts = new Set(catalogue.plugins.flatMap((p) => Object.values(p.install).map((h) => h.label)));
  const installs = (p) => {
    const labels = new Set(Object.values(p.install).map((h) => h.label));
    const missing = [...hosts].filter((label) => !labels.has(label));
    if (!missing.length) return `All ${hosts.size} hosts`;
    return missing.length < 4 ? `All ${hosts.size} hosts but ${missing.join(", ")}` : [...labels].join(", ");
  };
  return [
    ["In its publisher’s words", (p) => p.publisher_text.description, null],
    ["For", (p) => p.categories.map(title).join(", ")],
    ["Tested by an agent", tested, reviewed],
    ["Skills", skills],
    ["MCP servers", (p) => items(p.mcp_servers.map((s) => `${s.name}: ${s.target}`), "None")],
    ["What the MCP servers need", (p) => items(p.needs, p.mcp_servers.length ? "Nothing known" : "No MCP server")],
    ["Hooks", (p) => p.hooks_detail],
    ["Installs on", installs],
    ["Version", (p) => p.version],
    ["License", (p) => p.license],
    ["Repository stars", (p) => (p.repository.stars ? stat(p.repository.stars) : "No count")],
    ["Listed since", (p) => p.listed_at],
  ];
}

// scores compare only when the same agents did the tasks and scored them
const testers = (chosen) =>
  new Set(chosen.filter((p) => p.review?.judge).map((p) => `${p.review.model} ${p.review.judge}`)).size;

const plainly = (shown) => (typeof shown === "string" ? shown : shown.textContent);

function table(catalogue, chosen) {
  const head = el(
    "tr",
    { role: "row" },
    el("td", { class: "corner" }),
    chosen.map((p) =>
      el("th", { scope: "col", role: "columnheader" }, hoist(initials(p.name)), el("a", { href: pageOf(p.name) }, p.name)),
    ),
  );
  const body = lines(catalogue).map(([term, shown, by]) => {
    const cells = chosen.map(shown);
    const values = by === undefined ? cells.map(plainly) : by && chosen.map(by);
    const same = chosen.length > 1 && values && new Set(values).size === 1;
    return el(
      "tr",
      { class: same ? "same" : "differs", role: "row" },
      el("th", { scope: "row", role: "rowheader" }, term, same ? el("small", {}, "the same") : null, by === reviewed && testers(chosen) > 1 ? el("small", {}, "by different agents: these scores do not compare") : null),
      cells.map((cell, i) => el("td", { role: "cell", "data-name": chosen[i].name }, cell)),
    );
  });
  const open = chosen.map((p) =>
    el("td", { role: "cell", class: "go" }, el("a", { class: "button", href: `${pageOf(p.name)}#install` }, `Install ${p.name}`)),
  );
  return el(
    "div",
    { class: "table", tabindex: "0", role: "region", "aria-label": "Comparison" },
    el(
      "table",
      { class: `of-${chosen.length}`, role: "table" },
      el("thead", {}, head),
      el("tbody", {}, body, el("tr", { role: "row" }, el("td", { class: "corner" }), open)),
    ),
  );
}

plugins().then(
  (catalogue) => {
    const byName = new Map(catalogue.plugins.map((p) => [p.name, p]));
    const names = [...byName.keys()].sort();
    const fields = Array.from({ length: MAX_PICKS }, (_, i) => {
      const label = ["First plugin", "Second plugin", "Third, if you like"][i];
      const select = el(
        "select",
        { "aria-label": label },
        el("option", { value: "" }, i < 2 ? "Choose a plugin" : "None"),
        names.map((name) => el("option", { value: name }, name)),
      );
      form.append(el("label", {}, label, select));
      return select;
    });
    const draw = (wanted) => {
      const chosen = [...new Set(wanted)].filter((name) => byName.has(name)).slice(0, MAX_PICKS);
      fields.forEach((field, i) => {
        field.value = chosen[i] ?? "";
        for (const option of field.options) {
          option.disabled = option.value !== "" && option.value !== field.value && chosen.includes(option.value);
        }
      });
      if (!chosen.length) {
        versus.replaceChildren(el("p", { class: "lead" }, "Choose two plugins above, or tick Compare in the list."));
      } else versus.replaceChildren(table(catalogue, chosen.map((name) => byName.get(name))));
      return chosen;
    };
    form.addEventListener("change", () => {
      const chosen = draw(fields.map((field) => field.value).filter(Boolean));
      pick(chosen);
      history.replaceState(null, "", chosen.length ? `?p=${chosen.map(encodeURIComponent).join(",")}` : location.pathname);
    });
    form.addEventListener("submit", (event) => event.preventDefault());
    const asked = (new URLSearchParams(location.search).get("p") ?? "").split(",").filter(Boolean);
    draw(asked.length ? asked : picked());
  },
  (error) => {
    versus.replaceChildren(el("p", {}, `${error.message} Reload the page to try again.`));
  },
);
