// Before the first paint: scripts run, so the page may lay out what needs them; and the theme the
// visitor chose here, else the system's.
document.documentElement.classList.add("js");
try {
  const chosen = localStorage.getItem("otelyssey-theme");
  if (chosen === "light" || chosen === "dark") document.documentElement.dataset.theme = chosen;
} catch {
  // no storage: the system's theme
}
