// What every page shares: the theme, the copy buttons, the hosts' tabs, the plugins picked for a
// comparison. Data never becomes markup here: text goes in through textContent alone.

export const base = document.documentElement.dataset.base;
export const MAX_PICKS = 3;

export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === true) node.setAttribute(name, "");
    else if (value !== false && value != null) node.setAttribute(name, value);
  }
  node.append(...children.flat().filter((child) => child != null && child !== false));
  return node;
}

// a plugin's page: its name is the store's, encoded all the same
export const pageOf = (name) => `${base}plugins/${encodeURIComponent(name)}/`;

export function hoist(letters) {
  const sheet = new URL("../flags.svg", import.meta.url).pathname;
  const span = el("span", { class: "hoist", "aria-hidden": "true" });
  for (const letter of letters) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 60 60");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", `${sheet}#${letter}`);
    svg.append(use);
    span.append(svg);
  }
  return span;
}

// the same three letters as scripts/flags.py
export function initials(name) {
  const words = name
    .toLowerCase()
    .split(/[-.]/)
    .map((word) => word.replace(/[^a-z0-9]/g, ""))
    .filter(Boolean);
  return (words.length > 1 ? words.map((w) => w[0]).join("") : words.join("")).slice(0, 3);
}

let catalogue;
export function plugins() {
  catalogue ??= fetch(`${base}api/plugins.json`).then((answer) => {
    if (!answer.ok) throw new Error(`The catalogue did not load (${answer.status}).`);
    return answer.json();
  });
  return catalogue;
}

export const calm = matchMedia("(prefers-reduced-motion: reduce)");

const store = {
  read(area, key) {
    try {
      return area().getItem(key);
    } catch {
      return null;
    }
  },
  write(area, key, value) {
    try {
      area().setItem(key, value);
    } catch {
      // private browsing: the choice lasts as long as the page
    }
  },
};
const local = () => localStorage;
const session = () => sessionStorage;

const said = document.querySelector(".said");
export function say(words) {
  said.textContent = words;
  said.classList.add("shown");
  clearTimeout(say.timer);
  say.timer = setTimeout(() => said.classList.remove("shown"), 2400);
}

// --- day and night

const button = document.querySelector(".theme");
const MOON = button.querySelector("path").getAttribute("d");
const SUN = `M9 5.4a3.6 3.6 0 1 0 0 7.2a3.6 3.6 0 1 0 0 -7.2Z${[0, 45, 90, 135, 180, 225, 270, 315]
  .map((turn) => {
    const [x, y] = [Math.cos((turn * Math.PI) / 180), Math.sin((turn * Math.PI) / 180)];
    return `M${(9 + 5.4 * x).toFixed(1)} ${(9 + 5.4 * y).toFixed(1)}L${(9 + 7.8 * x).toFixed(1)} ${(9 + 7.8 * y).toFixed(1)}`;
  })
  .join("")}`;
const system = matchMedia("(prefers-color-scheme: dark)");
const night = () => (document.documentElement.dataset.theme ?? (system.matches ? "dark" : "light")) === "dark";
function nameTheme() {
  const [words, icon, theme] = night() ? ["Day chart", SUN, "light"] : ["Night chart", MOON, "dark"];
  button.lastElementChild.textContent = words;
  button.querySelector("path").setAttribute("d", icon);
  button.setAttribute("aria-label", `${words}: ${theme} theme`);
  button.title = `Use the ${theme} theme`;
}
nameTheme();
button.addEventListener("click", () => {
  const next = night() ? "light" : "dark";
  const turn = () => {
    document.documentElement.dataset.theme = next;
    nameTheme();
    dispatchEvent(new Event("themechange"));
  };
  store.write(local, "otelyssey-theme", next);
  if (document.startViewTransition && !calm.matches) document.startViewTransition(turn);
  else turn();
});
system.addEventListener("change", () => {
  nameTheme();
  dispatchEvent(new Event("themechange"));
});

// --- copy

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

for (const block of document.querySelectorAll(".copyable")) {
  const trigger = el("button", { type: "button", class: "copy" }, "Copy");
  trigger.setAttribute("aria-label", `Copy the ${block.dataset.label}`);
  const shell = el("div", { class: "copy-shell" });
  block.replaceWith(shell);
  shell.append(block, trigger);
  trigger.addEventListener("click", async () => {
    const done = await copy(block.querySelector("code").textContent);
    if (!done) {
      getSelection().selectAllChildren(block);
      say("Selected. Press Ctrl+C or ⌘C to copy.");
      return;
    }
    say("Copied");
    trigger.textContent = "Copied";
    setTimeout(() => (trigger.textContent = "Copy"), 1600);
  });
}

// --- a tab per host, the visitor's own first

const groups = [...document.querySelectorAll(".hosts")];
function show(group, id) {
  for (const tab of group.querySelectorAll("[role=tab]")) {
    const on = tab.dataset.host === id;
    tab.setAttribute("aria-selected", on);
    tab.tabIndex = on ? 0 : -1;
    // on a phone the tabs are one line that slides: the chosen one in its middle
    const strip = tab.parentElement;
    if (on && strip.scrollWidth > strip.clientWidth) {
      strip.scrollLeft += tab.getBoundingClientRect().left - (strip.clientWidth - tab.offsetWidth) / 2;
    }
  }
  for (const panel of group.querySelectorAll(".host")) panel.hidden = panel.dataset.host !== id;
}
for (const group of groups) {
  const tabs = group.querySelector(".tabs");
  const ids = [...tabs.children].map((tab) => tab.dataset.host);
  for (const panel of group.querySelectorAll(".host")) {
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-label", panel.querySelector("h3").textContent);
  }
  tabs.addEventListener("click", (event) => {
    const id = event.target.closest("[role=tab]")?.dataset.host;
    if (!id) return;
    store.write(local, "otelyssey-host", id);
    show(group, id);
  });
  tabs.addEventListener("keydown", (event) => {
    const all = [...tabs.children];
    const at = all.indexOf(document.activeElement);
    const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: all.length - 1 }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    const tab = all[(to + all.length) % all.length];
    tab.click();
    tab.focus();
  });
  const mine = store.read(local, "otelyssey-host");
  if (ids.length) show(group, ids.includes(mine) ? mine : ids[0]);
  group.classList.add("ready");
}

// --- picked for a comparison, for as long as the tab lives

export function picked() {
  try {
    const names = JSON.parse(store.read(session, "otelyssey-compare") ?? "[]");
    return Array.isArray(names) ? names.filter((n) => typeof n === "string").slice(0, MAX_PICKS) : [];
  } catch {
    return [];
  }
}
export function pick(names) {
  store.write(session, "otelyssey-compare", JSON.stringify(names.slice(0, MAX_PICKS)));
}

const boxes = [...document.querySelectorAll("[data-pick]")];
if (boxes.length) {
  const tray = el("div", { class: "tray", role: "region", "aria-label": "Comparison", hidden: true });
  document.body.append(tray);
  const draw = () => {
    const names = picked();
    for (const box of boxes) {
      box.checked = names.includes(box.dataset.pick);
      box.disabled = !box.checked && names.length >= MAX_PICKS;
    }
    tray.hidden = names.length === 0;
    const drop = el("button", { type: "button", class: "quiet" }, "Clear");
    drop.addEventListener("click", () => {
      pick([]);
      draw();
    });
    const go =
      names.length > 1
        ? el(
            "a",
            { class: "button", href: `${base}compare/?p=${names.map(encodeURIComponent).join(",")}` },
            `Compare ${names.length} plugins`,
          )
        : el("span", {}, "Pick one or two more");
    tray.replaceChildren(
      el("ul", {}, names.map((name) => el("li", {}, hoist(initials(name)), el("span", {}, name)))),
      go,
      drop,
    );
  };
  for (const box of boxes) {
    box.addEventListener("change", () => {
      const names = picked().filter((name) => name !== box.dataset.pick);
      if (box.checked) names.push(box.dataset.pick);
      pick(names);
      draw();
    });
  }
  addEventListener("pageshow", draw);
  draw();
}

// --- the flags of the plugin the visitor opens sail to its page

addEventListener("click", (event) => {
  const link = event.target.closest?.("a[href*='/plugins/']");
  const flags = link?.closest("li")?.querySelector(".hoist");
  if (flags && !calm.matches) flags.style.viewTransitionName = "hoist";
});

// --- "/" goes to the search, as on GitHub

addEventListener("keydown", (event) => {
  if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest("input, textarea, select")) return;
  const fields = [...document.querySelectorAll("#hail, #q")].filter((f) => f.offsetParent);
  if (!fields.length) return;
  event.preventDefault();
  const seen = fields.find((f) => {
    const box = f.getBoundingClientRect();
    return box.bottom > 0 && box.top < innerHeight;
  });
  (seen ?? fields.at(-1)).focus();
});
