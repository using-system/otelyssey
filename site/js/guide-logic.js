// The guide's judgment, apart from the page so that a test can run it: from the answers and the
// catalogue to two or three plugins, each with what makes it fit. No plugin is chosen by its
// name; the marketplace's own guide alone is left out by it. A reason states what the record
// holds, never what it would mean.

export const NEEDS = [
  { id: "instrumentation", label: "Add telemetry to my code" },
  { id: "collector", label: "Set up or fix a Collector" },
  { id: "backend", label: "Investigate errors, logs and traces" },
  { id: "observability", label: "Watch my app run, and improve it" },
  { id: "llm", label: "Trace and evaluate an LLM app" },
];

// the backends people name, and the words that name them in a record
export const BACKENDS = [
  ["grafana", "Grafana, Loki or Tempo", ["grafana", "loki", "tempo"]],
  ["datadog", "Datadog", ["datadog"]],
  ["dynatrace", "Dynatrace", ["dynatrace"]],
  ["elastic", "Elastic", ["elastic", "elasticsearch", "kibana"]],
  ["google-cloud", "Google Cloud", ["google cloud", "googlecloudplatform"]],
  ["new-relic", "New Relic", ["new relic", "new-relic", "newrelic"]],
  ["sentry", "Sentry", ["sentry"]],
  ["signoz", "SigNoz", ["signoz"]],
  ["sumo-logic", "Sumo Logic", ["sumo logic", "sumo-logic"]],
  ["honeybadger", "Honeybadger", ["honeybadger"]],
  ["phoenix", "Arize Phoenix", ["phoenix"]],
  ["langwatch", "LangWatch", ["langwatch"]],
  ["braintrust", "Braintrust", ["braintrust"]],
  ["last9", "Last9", ["last9"]],
  ["oneuptime", "OneUptime", ["oneuptime"]],
].map(([id, label, words]) => ({ id, label, words }));

export const STACK = [
  ["kubernetes", "Kubernetes", ["kubernetes"]],
  ["python", "Python", ["python"]],
  ["node", "Node or TypeScript", ["typescript", "node"]],
  ["java", "Java", ["java"]],
  ["dotnet", ".NET", [".net", "dotnet"]],
  ["go", "Go", ["go", "golang"]],
].map(([id, label, words]) => ({ id, label, words }));

const LLM = ["llm", "llms", "evals", "evaluations", "prompts", "genai", "llm-observability"];

const titled = (plugin) =>
  [plugin.name, plugin.name.replaceAll("-", " "), plugin.repository.url.split("/")[3]].join(" | ").toLowerCase();
const tagged = (plugin) => plugin.publisher_text.keywords.join(" | ").toLowerCase();
const said = (plugin) => plugin.publisher_text.description.toLowerCase();

// a whole word, so that "go" is not in "google"
export function mentions(text, word) {
  const at = text.indexOf(word);
  if (at < 0) return false;
  const edge = (c) => c === undefined || !/[a-z0-9]/.test(c);
  return (edge(text[at - 1]) && edge(text[at + word.length])) || mentions(text.slice(at + 1), word);
}
const isNamed = (plugin, words) => words.some((w) => mentions(titled(plugin), w));
const names = (plugin, words) => isNamed(plugin, words) || words.some((w) => mentions(tagged(plugin), w));
const tells = (plugin, words) => words.some((w) => mentions(said(plugin), w));

// the choices some plugin answers to
export const offered = (plugins, choices) =>
  choices.filter(({ words }) => plugins.some((p) => names(p, words) || tells(p, words)));

function needOf(plugin, need, titles) {
  if (need === "llm") {
    const word = LLM.find((w) => names(plugin, [w]));
    if (word) return [isNamed(plugin, LLM) ? 6 : 4, `Its name, repository or keywords mention “${word}”.`];
    const told = LLM.find((w) => tells(plugin, [w]));
    return told ? [4, `Its description mentions “${told}”.`] : null;
  }
  const at = plugin.categories.indexOf(need);
  if (at < 0) return null;
  const title = titles[need].title;
  return at === 0 ? [6, `Its main category is ${title}.`] : [3, `It is also listed under ${title}.`];
}

function backendOf(plugin, answers) {
  if (!answers.backend) return [0, null];
  const keepsData = plugin.categories[0] === "backend";
  if (answers.backend === "none") {
    if (keepsData) return [-2, null];
    if (plugin.categories.includes("backend")) return [0, null];
    return [2, "It is not listed under Backends, so you can choose one later."];
  }
  const typed = (answers.other ?? "").trim().toLowerCase();
  if (answers.backend === "other" && !typed) return [0, null];
  const words = answers.backend === "other" ? [typed] : BACKENDS.find((b) => b.id === answers.backend)?.words ?? [];
  // a keyword is often one of twenty: only the plugin's own name says what it is for
  const word = words.find((w) => names(plugin, [w]));
  if (word) return [isNamed(plugin, words) ? 9 : 6, `Its name, repository or keywords mention “${word}”.`];
  const told = words.find((w) => tells(plugin, [w]));
  if (told) return [6, `Its description mentions “${told}”.`];
  // another backend's plugin is of no use here
  return keepsData ? null : [0, null];
}

function evidence(plugin) {
  const review = plugin.review;
  if (!review?.of_listed_version) return [0, null];
  const [low, high] = [review.score_without, review.score_with];
  const figures = () => `${+low.toFixed(1)} without it, ${+high.toFixed(1)} with it`;
  // how large a gain is, only the catalogue's order says: it never mixes two testers' scores.
  // The limit under which a gain is noise is the catalogue's to know: `effect`
  if (review.effect === "gain") {
    return [2, `An AI agent's answers were better with it: ${figures()}, out of 10.`];
  }
  if (review.effect === "loss") return [-3, `An AI agent's answers were worse with it: ${figures()}, out of 10.`];
  if (review.effect === "none") return [0, "An AI agent tested it and measured no gain."];
  return [0, "An AI agent read it, and did not test it."];
}

// the page offers it beside the answers: it chooses too, it is not a choice
const GUIDE = "otelyssey-guide";

export function choose(catalogue, answers) {
  const fitting = [];
  catalogue.plugins.forEach((plugin, rank) => {
    if (plugin.name === GUIDE) return;
    const reasons = [];
    let score = 0;
    const count = (part) => {
      if (!part) return false;
      score += part[0];
      if (part[1]) reasons.push(part[1]);
      return true;
    };
    if (answers.need && !count(needOf(plugin, answers.need, catalogue.categories))) return;
    if (!count(backendOf(plugin, answers))) return;
    if (answers.host) {
      if (!plugin.install[answers.host]) return;
      reasons.push(`It installs on ${plugin.install[answers.host].label}.`);
    }
    const stack = STACK.filter((s) => (answers.stack ?? []).includes(s.id));
    const known = stack.filter((s) => names(plugin, s.words) || tells(plugin, s.words));
    if (known.length) count([2 * known.length, `It names ${known.map((s) => s.label).join(" and ")}.`]);
    count(evidence(plugin));
    fitting.push({ plugin, score, reasons, rank });
  });
  // the catalogue comes ranked, a measured gain first: its order settles what the answers do not
  fitting.sort((a, b) => b.score - a.score || a.rank - b.rank);
  const answered = Boolean(answers.need || (answers.backend && answers.backend !== "other") || answers.other || answers.stack?.length);
  const best = fitting[0]?.score ?? 0;
  const picks = answered ? fitting.slice(0, 3).filter((f, i) => i < 2 || f.score >= best * 0.6) : [];
  return { fitting: fitting.map((f) => f.plugin.name), picks };
}
