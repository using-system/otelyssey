"""Build the website: a chart of the store, a page per plugin, the guide, the comparison, and the
same catalogue for agents. Static files, written from `.store/`, `reviews/` and `site/`.

Every string of a plugin or of a review is someone else's: `scripts.markup` escapes what goes in
a page, the feed and the sitemap are written by an XML library, and the pages' own policy lets no
inline script or style run."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

from scripts import build, cards, flags, seachart, store
from scripts.markup import Html, code, h, https, join, link, plain
from scripts.sitedata import (
    ORDER,
    PUBLISHER_NOTICE,
    SCHEMA,
    Site,
    catalogue,
    effect,
    feed,
    gains,
    hooks_sentence,
    hooks_state,
    llms,
    load_reviews,
    number,
    ranking,
    scores,
    server_target,
    sitemap,
    standing,
    state,
)

ORIGIN = "https://using-system.github.io"
BASE = "/otelyssey/"
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'self'"
)
SUBMIT_URL = f"{build.REPO_URL}/issues/new?template=submit-plugin.yml"
RATING_TITLES = {
    "usefulness": "Useful",
    "accuracy": "Accurate",
    "clarity": "Clear",
    "setup": "Easy to set up",
}
METHOD_URL = f"{build.REPO_URL}/blob/main/skills/test-plugins/SKILL.md"
# how far the scores are blind, wherever the site tells how they were given
JUDGE = (
    "The judge is not told which answer had the plugin. An answer can still give it away: the "
    "review says so when it does."
)
GUIDE = "otelyssey-guide"  # the plugin that chooses from the project itself
NEIGHBOURS = 3
ABOUT = 450  # letters of a description above the install steps, the rest one tap away
SKILLS_SHOWN = 6
# the words of the filter for the standings of a plugin it does not show as they are
TESTED = {"none": "no", "loss": "flat"}
LEG_PICKS = 3


# --- pieces of a page


def hosts_of(records: dict[str, dict]) -> dict[str, str]:
    """Every host that installs at least one plugin, in the plugin pages' order."""
    order: dict[str, str] = {}
    widest = sorted(records.values(), key=lambda r: -len(build.installs(r)))
    for record in widest:
        for host in build.installs(record):
            order.setdefault(host["id"], host["label"])
    return order


def hoist(site: Site, letters: str) -> Html:
    sheet = site.asset("flags.svg")
    return h(
        "span",
        {"class": "hoist", "aria-hidden": "true"},
        *(
            h("svg", {"viewBox": "0 0 60 60"}, h("use", {"href": f"{sheet}#{letter}"}))
            for letter in letters
        ),
    )


SHIP = (
    ("ship-sail", "M9 5H31C34 12 34 19 30 25H10C14 19 13 12 9 5Z"),
    ("ship-stripe", "M14.5 5H20C23 12 23 19 20 25H15C18 19 18 12 14.5 5Z"),
    ("ship-stripe", "M25.5 5H31C34 12 34 19 30 25H25C28.5 19 29 12 25.5 5Z"),
    (
        "ship-hull",
        "M2 27C5 30 10 30 14 30H29C33 30 36 28 37 23C40 29 36 36 30 36H12C6 36 3 32 2 27Z",
    ),
)


def ship() -> Html:
    """The marketplace's mark: the banner's ship, its striped sail."""
    return h(
        "svg",
        {"class": "ship", "viewBox": "0 0 40 40", "aria-hidden": "true"},
        *(h("path", {"class": kind, "d": d}) for kind, d in SHIP),
    )


def name_hoist(site: Site, name: str) -> Html:
    """A whole name in flags, a hoist per word."""
    words = [flags.spelled(word) for word in name.replace(".", "-").split("-")]
    return h("div", {"class": "hoist-name"}, *(hoist(site, word) for word in words if word))


def legs(record: dict) -> Html:
    """Which parts of a signal's way the plugin covers, its first category the strongest."""
    titles = [build.CATEGORY_TITLES[c] for c in record["categories"]]
    marks = []
    for category in seachart.VOYAGE:
        kind = "off"
        if category in record["categories"]:
            kind = "main" if category == record["categories"][0] else "on"
        marks.append(h("i", {"class": f"leg leg-{kind}"}))
    return h(
        "span",
        {"class": "legs"},
        h("span", {"class": "legs-track", "aria-hidden": "true"}, *marks),
        h("span", {"class": "legs-text"}, ", ".join(titles)),
    )


def test_status(record: dict, review: dict | None) -> Html:
    kind = standing(record, review)
    if kind == "none":
        words = "Not tested yet"
    elif kind == "earlier":
        did = "Tested" if review["trials"] else "Read"
        words = f"{did} at {review['version']}, an earlier release"
    elif kind == "read":
        words = "Read by an agent, not tested"
    elif kind == "flat":
        words = "Tested: no measurable gain"
    else:
        low, high = map(number, scores(review))
        words = f"Tested: {low} without it, {high} with it"
    return h("span", {"class": f"tested tested-{kind}"}, h("i", {"aria-hidden": "true"}), words)


MOON = {"viewBox": "0 0 18 18", "aria-hidden": "true"}


def document(
    site: Site,
    *,
    title: str,
    description: str,
    path: str,
    body: Html,
    scripts: tuple[str, ...] = (),
    card: str = "card.png",
    current: str = "",
    index: bool = True,
) -> str:
    """A whole page. `path` is its own address, relative to the site's."""
    address = site.url(path)
    about = plain(description)[:300]
    metas = [
        {"name": "description", "content": about},
        {"name": "theme-color", "content": "#d9ecf3", "media": "(prefers-color-scheme: light)"},
        {"name": "theme-color", "content": "#0b2336", "media": "(prefers-color-scheme: dark)"},
        {"property": "og:type", "content": "website"},
        {"property": "og:site_name", "content": build.MARKETPLACE_NAME},
        {"property": "og:title", "content": title},
        {"property": "og:description", "content": about},
        {"property": "og:image", "content": site.url(card)},
        {"property": "og:image:width", "content": cards.WIDTH},
        {"property": "og:image:height", "content": cards.HEIGHT},
        {"name": "twitter:card", "content": "summary_large_image"},
    ]
    if index:
        metas.append({"property": "og:url", "content": address})
    else:
        metas.append({"name": "robots", "content": "noindex"})
    feed = {"rel": "alternate", "type": "application/atom+xml", "href": site.path("feed.xml")}
    data = {"rel": "alternate", "type": "application/json", "href": site.path("api/plugins.json")}
    font = {"rel": "preload", "as": "font", "type": "font/woff2", "crossorigin": True}
    pages = (
        ("plugins", "Plugins", site.path("#plugins")),
        ("guide", join("Which one", h("span", None, " for me?")), site.path("guide/")),
        ("compare", "Compare", site.path("compare/")),
        ("api", "For agents", site.path("api/")),
    )
    head = h(
        "head",
        None,
        h("meta", {"charset": "utf-8"}),
        h("meta", {"http-equiv": "Content-Security-Policy", "content": POLICY}),
        h(
            "meta",
            {
                "name": "viewport",
                "content": "width=device-width, initial-scale=1, viewport-fit=cover",
            },
        ),
        h("title", None, title),
        *(h("meta", meta) for meta in metas),
        h("link", {"rel": "canonical", "href": address}) if index else None,
        h("link", {"rel": "icon", "type": "image/svg+xml", "href": site.asset("icon.svg")}),
        h("link", feed | {"title": "New plugins and reviews"}),
        h("link", data | {"title": "The catalogue"}),
        h("link", font | {"href": site.asset("fonts/commissioner.woff2")}),
        h("link", font | {"href": site.asset("fonts/commissioner-flair.woff2")}),
        h("link", {"rel": "stylesheet", "href": site.asset("site.css")}),
        # before the page is painted: the theme the visitor chose
        h("script", {"src": site.asset("js/theme.js")}),
        h("script", {"type": "module", "src": site.asset("js/common.js")}),
        *(h("script", {"type": "module", "src": site.asset(f"js/{s}.js")}) for s in scripts),
    )
    header = h(
        "header",
        {"class": "masthead"},
        h("a", {"class": "brand", "href": site.path()}, ship(), h("span", None, "otelyssey")),
        h(
            "nav",
            {"aria-label": "Site"},
            *(
                h("a", {"href": href, "aria-current": "page" if key == current else None}, label)
                for key, label, href in pages
            ),
        ),
        h(
            "button",
            {"class": "theme", "type": "button"},
            h("svg", MOON, h("path", {"d": "M15.5 12.6A7 7 0 1 1 8.4 2.6a5.6 5.6 0 0 0 7.1 10Z"})),
            h("span", None, "Night chart"),
        ),
    )
    footer = h(
        "footer",
        {"class": "foot"},
        h(
            "p",
            None,
            "otelyssey is an open marketplace, run by its own repository. Each plugin belongs to "
            "its publisher; its description is theirs.",
        ),
        h(
            "ul",
            None,
            h("li", None, link(SUBMIT_URL, "Submit a plugin")),
            h("li", None, link(build.REPO_URL, "Source on GitHub")),
            h("li", None, h("a", {"href": site.path("feed.xml")}, "Feed of new plugins")),
            h("li", None, h("a", {"href": site.path("llms.txt")}, "llms.txt")),
            h("li", None, link(f"{build.REPO_URL}/blob/main/docs/PRIVACY.md", "Privacy")),
        ),
    )
    page = h(
        "html",
        {"lang": "en", "data-base": site.base},
        head,
        h(
            "body",
            None,
            h("a", {"class": "skip", "href": "#main"}, "Skip to the content"),
            header,
            h("main", {"id": "main"}, body),
            footer,
            h("p", {"class": "said", "role": "status", "aria-live": "polite"}),
        ),
    )
    return f"<!doctype html>\n{page}\n"


def copyable(text: str, label: str) -> Html:
    """A block of commands; the script gives it its copy button."""
    shown = code(text)
    return h(
        "pre", {"class": "copyable", "data-label": label, "tabindex": "0"}, h("code", None, shown)
    )


def host_panels(hosts: list[dict]) -> Html:
    """A tab and a section per host. Without script the sections follow each other, under their
    titles; with it one shows at a time, the visitor's own once chosen."""
    panels = []
    for host in hosts:
        steps = []
        for step in host["steps"]:
            if step["kind"] == "setting":
                steps.append(h("p", None, "Add to ", h("code", None, step["file"]), ":"))
            elif step["kind"] == "merge":
                steps.append(h("p", None, "Then merge into ", h("code", None, step["file"]), ":"))
            elif step["kind"] == "import":
                steps.append(h("p", None, "Choose “Import power from GitHub”, and give it:"))
            steps.append(copyable(step["text"], f"{host['label']} install"))
        panels.append(
            h(
                "section",
                {"class": "host", "data-host": host["id"], "id": f"on-{host['id']}"},
                h("h3", None, host["label"]),
                *steps,
            )
        )
    tabs = [
        h(
            "button",
            {
                "type": "button",
                "role": "tab",
                "data-host": host["id"],
                "aria-controls": f"on-{host['id']}",
                "aria-selected": "false" if i else "true",
            },
            host["label"],
        )
        for i, host in enumerate(hosts)
    ]
    tablist = {"class": "tabs", "role": "tablist", "aria-label": "Your coding agent"}
    return h("div", {"class": "hosts"}, h("div", tablist, *tabs), *panels)


# --- the tide: what the plugin changes, measured


def crest(y: float, width: int, name: str) -> Html:
    """Water up to a level, its surface in small waves; it runs past the bottom, to have some
    left when it rises."""
    wave = 26
    d = f"M{-wave} {y:g}" + f"q{wave / 4:g} -5 {wave / 2:g} 0t{wave / 2:g} 0" * (width // wave + 3)
    return h("path", {"class": f"water {name}", "d": f"{d}V700H{-wave}Z"})


def tide(without: float, with_: float, size: str) -> Html:
    """A tide staff, 0 to 10, and the ship on the water: low water is the agent alone, high water
    the agent with the plugin. When the plugin harms, the ship sits under the other mark."""
    width, height, top, tall, unit = {
        "wide": (860, 350, 74, 236, 1.0),
        "narrow": (340, 312, 66, 206, 0.86),
        "small": (230, 178, 34, 112, 0.5),
    }[size]
    low, high = number(without), number(with_)
    label = f"Out of 10: {low} without the plugin, {high} with it"

    def level(value: float) -> float:
        return round(top + tall * (1 - value / 10), 1)

    # the figures of the scale stand clear of the water
    staff = [h("rect", {"class": "shore", "width": 30, "height": height})]
    for i in range(10):
        box = {"x": 30, "y": round(top + i * tall / 10, 1), "width": 10}
        box |= {"height": round(tall / 10, 1), "class": "board-dark" if i % 2 else "board-light"}
        staff.append(h("rect", box))
    for value in (0, 5, 10):
        staff.append(
            h(
                "text",
                {"x": 24, "y": level(value) + 4, "text-anchor": "end", "class": "tick"},
                value,
            )
        )
    rises = with_ >= without
    upper, lower = max(without, with_), min(without, with_)
    edge, right = 6, width - 16
    figure = {"class": "figure"}

    def words(text: str, name: str, y: float, ground: str) -> Html:
        at = {"x": right, "y": round(y, 1), "text-anchor": "end", "class": f"level on-{ground}"}
        return h("text", at, h("tspan", figure, text), f" {name}")

    plugin = " the plugin" if size != "small" else ""
    names = {"with": f"with{plugin}", "without": f"without{plugin}"}
    above, below = ("with", "without") if rises else ("without", "with")
    figures = {"with": high, "without": low}
    high_words = words(figures[above], names[above], level(upper) - edge - 4, "sky")
    # the lower mark is written whole under its surface: the frame has the room for it at 0
    under = {"wide": 33, "narrow": 33, "small": 27}[size]
    low_words = words(figures[below], names[below], level(lower) + under, below)
    if figures["with"] == figures["without"]:
        both = "either way" if size == "small" else "with and without the plugin"
        high_words = words(high, both, level(upper) - edge - 4, "sky")
        low_words = None
    keel = {"wide": 250, "narrow": 104, "small": 80}[size]
    scale = 2.1 * unit
    spot = f"translate({keel - 20 * scale:.1f} {level(with_) - 31 * scale:.1f}) scale({scale:g})"
    vessel = h("g", {"transform": spot}, *(h("path", {"class": kind, "d": d}) for kind, d in SHIP))
    moving = h("g", {"class": "high"}, vessel, crest(level(with_), width, "with"))
    still = crest(level(without), width, "without")
    return h(
        "svg",
        {
            "class": f"tide tide-{size}",
            "viewBox": f"0 0 {width} {height}",
            "role": "img",
            "aria-label": label,
            # how far the water has to rise, for the script
            "data-rise": round(level(without) - level(with_), 1),
        },
        *((moving, still) if rises else (still, moving)),
        *staff,
        h("g", {"class": "marks"}, high_words, low_words),
    )


def review_links(record: dict, review: dict) -> Html:
    """How it was tested, and the way to contest it, on every review."""
    name = record["name"]
    page = f"{build.REPO_URL}/blob/main/reviews/{name}.json"
    about = {
        "template": "bug_report.yml",
        "title": f"fix(reviews): correct the review of {name}",
        "where": page,
    }
    tasks = f"{build.REPO_URL}/blob/main/reviews/tasks/{name}.json"
    return h(
        "div",
        {"class": "recourse"},
        h("p", None, link(tasks, "How it was tested: the tasks, and how each is scored"))
        if review["trials"]
        else None,
        h(
            "p",
            None,
            "Something here is wrong or unfair? Anyone can say so, the plugin’s author first. ",
            link(
                f"{build.REPO_URL}/issues/new?{urlencode(about)}",
                "Contest this review",
                **{"class": "quiet"},
            ),
        ),
    )


def measure(review: dict) -> Html:
    """What the trials show, large; a difference the method cannot tell from noise is no gain,
    and is not drawn as one."""
    low, high = scores(review)
    tasks = len(review["trials"])
    several = f"{tasks} task{'' if tasks == 1 else 's'}"
    if effect(review) == "none":
        return h(
            "div",
            {"class": "flat"},
            h("p", {"class": "tide-says"}, "No measurable gain"),
            h(
                "p",
                None,
                f"On {several}, the answers averaged {number(low)} out of 10 without the plugin "
                f"and {number(high)} with it. The difference is too small for this test to tell "
                "it from chance. One task alone moves even more: below, read the reasons more than "
                "the scores.",
            ),
        )
    gain = high - low
    way = "higher" if gain > 0 else "lower"
    return h(
        "figure",
        None,
        h("p", {"class": "tide-says"}, f"{number(abs(gain))} points {way} with the plugin"),
        tide(low, high, "wide"),
        tide(low, high, "narrow"),
        h(
            "figcaption",
            None,
            f"The mean of {several}, each scored from 0 to 10. So few tasks show a direction, not "
            "a benchmark, and one task alone moves by chance: below, read the reasons more than "
            "the scores.",
        ),
    )


def review_section(record: dict, review: dict | None) -> Html:
    if review is None:
        return h(
            "section",
            {"class": "review", "id": "review"},
            h("h2", None, "Not tested yet"),
            h(
                "p",
                None,
                "No test agent has tried this plugin. It passed the marketplace’s checks, which "
                "look at its format and its content, not at how much it helps.",
            ),
        )
    tried = bool(review["trials"])
    parts: list[Html] = []
    if state(record, review) == "earlier":
        parts.append(
            h(
                "p",
                {"class": "notice"},
                f"{'Tested' if tried else 'Read'} at an earlier release: {review['version']}, "
                f"commit {review['sha'][:12]}. The marketplace now lists {record['version']}, "
                f"commit {record['sha'][:12]}, which may behave differently.",
            )
        )
    parts.append(h("p", {"class": "verdict"}, review["verdict"]))
    agent = h("strong", None, review["model"])
    method = (
        (
            agent,
            " did each task without the plugin and with it, several times, and ",
            h("strong", None, review["judge"]),
            " scored the answers.",
        )
        if tried
        else (agent, " read the plugin without trying it, so nothing here was measured.")
    )
    parts.append(
        h(
            "p",
            {"class": "byline"},
            "Written by an AI agent, not a person. ",
            *method,
            f" Version {review['version']}, on ",
            h("time", {"datetime": review["tested_at"]}, review["tested_at"]),
            f". {JUDGE}" if tried else ".",
        )
    )
    # what the review says of its own independence comes before what it found
    disclosed = [x for x in review["limits"] if x.startswith("Disclosure:")]
    parts += [h("p", {"class": "notice"}, x) for x in disclosed]
    if tried:
        parts.append(measure(review))
        parts.append(
            h(
                "ol",
                {"class": "trials"},
                *(
                    h(
                        "li",
                        None,
                        tide(t["without"], t["with"], "small"),
                        h("h3", None, t["task"]),
                        h("p", None, t["why"]) if t["why"] else None,
                    )
                    for t in review["trials"]
                ),
            )
        )
    parts.append(
        h(
            "dl",
            {"class": "ratings"},
            *(
                h(
                    "div",
                    None,
                    h("dt", None, RATING_TITLES[key]),
                    h("dd", None, "Not measured")
                    if value is None
                    else h("dd", None, pips(value), f"{number(value)} of 5"),
                )
                for key, value in review["ratings"].items()
            ),
        )
    )
    if review["best_for"]:
        parts.append(h("p", None, h("strong", None, "Best for: "), review["best_for"]))
    limits = [x for x in review["limits"] if x not in disclosed]
    columns = [
        h(
            "div",
            None,
            h("h3", None, title),
            h("ul", None, *(h("li", None, x) for x in entries)),
        )
        for entries, title in (
            (review["strengths"], "What works"),
            (limits, "Where it falls short"),
        )
        if entries
    ]
    if columns:
        parts.append(h("div", {"class": "strengths"}, *columns))
    parts.append(review_links(record, review))
    return h(
        "section",
        {"class": "review", "id": "review"},
        h("h2", None, "What a test agent found" if tried else "What an agent read"),
        *parts,
    )


def pips(value: float) -> Html:
    return h(
        "span",
        {"class": "pips", "aria-hidden": "true"},
        *(h("i", {"class": "on" if i < round(value) else None}) for i in range(5)),
    )


# --- the pages


def stars(record: dict) -> tuple:
    """The stars of the repository, nothing for none: it is often one made to carry the plugin."""
    count = record["stats"]["stars"]
    return (h("b", None, f"{count:,}"), " star" if count == 1 else " stars") if count else ()


def row(site: Site, record: dict, review: dict | None, rank: int) -> Html:
    """A plugin in the catalogue. Its filters are data the script reads, the words a search looks
    in among them."""
    name, kind = record["name"], standing(record, review)
    carries = [*(["mcp"] if record["mcp"] else []), *(["skills"] if record["skills"] else [])]
    words = [name, name.replace("-", " "), record["author"]["name"], record["description"]]
    skills = [plain(skill["name"]).strip() for skill in record.get("skill_list") or []]
    words += [*record["keywords"], *record["mcp"], *record["categories"], record["repository"]]
    data = {
        "class": "entry",
        "data-name": name,
        "data-rank": rank,
        "data-stars": record["stats"]["stars"],
        "data-listed": record["admitted_at"],
        "data-category": " ".join(record["categories"]),
        "data-host": " ".join(host["id"] for host in build.installs(record)),
        "data-has": " ".join(carries),
        "data-hooks": hooks_state(record),
        "data-tested": TESTED.get(kind, kind),
        "data-words": plain(" ".join(words)).lower(),
        "data-skills": "\n".join(skills) or None,
    }
    contents = {"mcp": "MCP server", "skills": "Skills"}
    facts = [contents[c] for c in carries]
    if hooks_state(record) == "runs":
        facts.append("Runs hooks")
    return h(
        "li",
        data,
        hoist(site, flags.initials(name)),
        h(
            "div",
            {"class": "entry-main"},
            h(
                "h3",
                None,
                h("a", {"href": site.path(f"plugins/{name}/")}, name),
                h("span", {"class": "by"}, f"by {plain(record['author']['name'])}"),
            ),
            h("p", {"class": "entry-about"}, plain(record["description"])),
        ),
        h(
            "div",
            {"class": "entry-facts"},
            legs(record),
            h("span", None, ", ".join(facts)),
            test_status(record, review),
        ),
        h(
            "span",
            {"class": "stars"},
            *stars(record),
        ),
        h(
            "label",
            {"class": "pick"},
            h("input", {"type": "checkbox", "data-pick": name}),
            h("span", None, "Compare"),
        ),
    )


def facets(records: dict[str, dict], reviews: dict[str, dict]) -> Html:
    """The filters, each choice with its count; a choice nobody meets is left out."""

    def options(name: str, title: str, choices: list[tuple[str, str, int]]) -> Html:
        shown = [(value, label, n) for value, label, n in choices if n]
        if len(shown) < 2:  # nothing to choose between
            return Html()
        return h(
            "fieldset",
            {"class": f"facet facet-{name}"},
            h("legend", None, title),
            *(
                h(
                    "label",
                    None,
                    h("input", {"type": "checkbox", "name": name, "value": value}),
                    h("span", None, label, " ", h("small", None, n)),
                )
                for value, label, n in shown
            ),
        )

    values = records.values()
    kinds = [standing(r, reviews.get(n)) for n, r in records.items()]
    tests = [TESTED.get(kind, kind) for kind in kinds]
    hooks = [hooks_state(r) for r in values]
    hosts = [{x["id"] for x in build.installs(r)} for r in values]
    host_options = [
        h("option", {"value": key}, f"{label} ({sum(key in x for x in hosts)})")
        for key, label in hosts_of(records).items()
    ]
    return h(
        "form",
        {"class": "filters", "id": "filters", "role": "search"},
        h(
            "div",
            {"class": "find"},
            h("label", {"for": "q"}, "Search the plugins"),
            h(
                "input",
                {
                    "type": "search",
                    "id": "q",
                    "name": "q",
                    "autocomplete": "off",
                    "spellcheck": "false",
                    "placeholder": "grafana, collector, traces…",
                },
            ),
        ),
        h("button", {"type": "button", "class": "open-filters"}, "Filters"),
        h(
            "dialog",
            # a group on a wide screen, where it is never opened
            {"class": "panel", "role": "group", "aria-label": "Filters"},
            h(
                "div",
                {"class": "panel-head"},
                h("strong", {"tabindex": "-1"}, "Filters"),
                h("button", {"type": "button", "class": "clear quiet"}, "Clear"),
                h("button", {"type": "button", "class": "close quiet"}, "Close"),
            ),
            h(
                "div",
                {"class": "find"},
                h("label", {"for": "host"}, "My agent"),
                h(
                    "select",
                    {"id": "host", "name": "host"},
                    h("option", {"value": ""}, "Any"),
                    *host_options,
                ),
            ),
            h(
                "div",
                {"class": "find"},
                h("label", {"for": "sort"}, "Order"),
                h(
                    "select",
                    {"id": "sort", "name": "sort"},
                    h("option", {"value": ""}, "Measured gain first"),
                    h("option", {"value": "stars"}, "Most starred"),
                    h("option", {"value": "new"}, "Newest"),
                    h("option", {"value": "name"}, "Name"),
                ),
            ),
            h(
                "div",
                {"class": "facets"},
                options(
                    "category",
                    "What it is for",
                    [
                        (c, build.CATEGORY_TITLES[c], sum(c in r["categories"] for r in values))
                        for c in seachart.VOYAGE
                    ],
                ),
                options(
                    "has",
                    "What it brings",
                    [
                        ("mcp", "MCP server", sum(bool(r["mcp"]) for r in values)),
                        ("skills", "Skills", sum(r["skills"] for r in values)),
                    ],
                ),
                options(
                    "hooks",
                    "Hooks",
                    [
                        ("runs", "Runs hooks", hooks.count("runs")),
                        ("none", "No hooks", hooks.count("none")),
                        ("unchecked", "Not checked yet", hooks.count("unchecked")),
                    ],
                ),
                options(
                    "tested",
                    "Tested by an agent",
                    [
                        ("gain", "A gain measured", tests.count("gain")),
                        ("flat", "No gain measured", tests.count("flat")),
                        ("read", "Only read", tests.count("read")),
                        ("earlier", "At an earlier release", tests.count("earlier")),
                        ("no", "Not yet", tests.count("no")),
                    ],
                ),
            ),
            h("button", {"type": "button", "class": "button done close"}, "Show plugins"),
        ),
    )


def leg_picks(records: dict[str, dict], order: list[str]) -> dict[str, list[str]]:
    """For each category the first plugins of `order`, those it is the main category of before
    the others; none twice."""
    picks: dict[str, list[str]] = {}
    for category in seachart.VOYAGE:
        main = [n for n in order if records[n]["categories"][0] == category]
        picks[category] = main[:LEG_PICKS]
    taken = {n for names in picks.values() for n in names}
    for category, names in picks.items():
        for n in order:
            if len(names) >= LEG_PICKS:
                break
            if n not in taken and category in records[n]["categories"]:
                names.append(n)
                taken.add(n)
    return picks


def chart(site: Site, size: str, records: dict, reviews: dict) -> Html:
    def address(kind: str, name: str) -> str:
        if kind == "plugin":
            return site.path(f"plugins/{name}/")
        return site.path(f"?category={name}#plugins")

    states = {n: standing(r, reviews.get(n)) for n, r in records.items()}
    label = f"Chart of the {len(records)} plugins, by what they are for"
    return seachart.draw(size, records, states, address, label)


def sea(site: Site, records: dict, reviews: dict, sizes: tuple[str, ...]) -> Html:
    return h(
        "div",
        {"class": "sea"},
        h("canvas", {"class": "currents", "aria-hidden": "true"}),
        *(chart(site, size, records, reviews) for size in sizes),
    )


# the hosts that add the whole marketplace: by name, never by what a plugin's steps say
MARKETPLACE_HOSTS = ("claude-code", "copilot-cli", "codex", "grok-build", "apm", "vscode", "hermes")


def marketplace_hosts(records: dict[str, dict]) -> list[dict]:
    """How they add it: the first line of a plugin's steps, which holds no value of its own."""
    hosts = {}
    for record in records.values():
        for host in build.installs(record):
            first = host["steps"][0]
            if host["id"] in MARKETPLACE_HOSTS and host["id"] not in hosts:
                line = first["text"].split("\n")[0]
                hosts[host["id"]] = {**host, "steps": [{**first, "text": line}]}
    return [hosts[key] for key in hosts_of(records) if key in hosts]


def agent_prompt(site: Site) -> str:
    return (
        "Help me choose an observability plugin for this project. Do not install anything yet.\n"
        f"Read {site.url('llms.txt')} and follow its steps.\n"
        "Look at what this project uses, then name the one or two plugins that fit best, or none.\n"
        "Tell me why, what I need before they work, and the commands to install them in this agent."
    )


def span(low: float, high: float) -> Html:
    """The tide lying down: what the agent reached alone, then what the plugin added, 0 to 10."""

    def bar(name: str, start: float, end: float) -> Html:
        at = {"x": round(start, 1), "width": round(end - start, 1), "y": 0, "height": 10}
        return h("rect", {"class": name, **at})

    frame = {"viewBox": "0 0 100 10", "preserveAspectRatio": "none", "aria-hidden": "true"}
    return h(
        "svg",
        {"class": "span", **frame},
        bar("span-track", 0, 100),
        bar("without", 0, low * 10),
        bar("with", low * 10 + 0.4, high * 10),
    )


def measured_section(site: Site, records: dict, reviews: dict) -> Html | None:
    """The gains the test agents measured, a list per tester: their scores do not compare."""
    groups = gains(records, reviews)
    if not groups:
        return None
    kinds = {n: standing(r, reviews.get(n)) for n, r in records.items()}
    tested = sum(kind in ("gain", "flat", "loss") for kind in kinds.values())
    owner = build.MARKETPLACE_REPO.split("/")[0]

    def page(name: str) -> Html:
        return h("a", {"href": site.path(f"plugins/{name}/#review")}, name)

    def line(name: str) -> Html:
        low, high = scores(reviews[name])
        ours = records[name]["repository"].split("/")[0] == owner
        return h(
            "li",
            None,
            hoist(site, flags.initials(name)),
            h(
                "span",
                {"class": "gain-name"},
                page(name),
                h("small", None, "by this marketplace’s owner") if ours else None,
            ),
            span(low, high),
            h("span", {"class": "gain-from"}, f"{number(low)} without, {number(high)} with"),
            h("b", {"class": "gain"}, f"+{number(high - low)}"),
        )

    lists = [
        join(
            h(
                "p",
                {"class": "byline"},
                h("strong", None, model),
                " did the tasks, ",
                h("strong", None, judge),
                " scored the answers.",
            ),
            *(h("ul", {"class": "gains"}, *map(line, names)) for names in found),
        )
        for (model, judge), found in groups.items()
    ]
    flat = [page(n) for n, kind in kinds.items() if kind == "flat"]
    worse = [page(n) for n, kind in kinds.items() if kind == "loss"]
    others = [
        h("li", None, words, *(x for link_ in found for x in (" ", link_)))
        for words, found in (
            ("Tested, no measurable gain:", flat),
            ("Tested, worse with the plugin:", worse),
        )
        if found
    ]
    return h(
        "section",
        {"class": "measured wrap", "id": "measured"},
        h("h2", None, "What a plugin changes, measured"),
        h(
            "p",
            {"class": "lead"},
            "An AI agent does the same tasks without the plugin, then with it, and another one "
            f"scores the answers out of 10. {JUDGE} {tested} of the {len(records)} plugins are "
            "tested so far, on a few tasks each: a direction, not a benchmark. Gains less than a "
            "point apart are not ranked: they stand together, in alphabetical order.",
        ),
        h("p", {"class": "or"}, link(METHOD_URL, "Read the method")),
        h(
            "ul",
            {"class": "span-key", "aria-hidden": "true"},
            h("li", {"class": "key-without"}, "The agent alone"),
            h("li", {"class": "key-with"}, "What the plugin adds"),
        ),
        *lists,
        h("ul", {"class": "gain-others"}, *others) if others else None,
    )


def home_page(site: Site, records: dict, reviews: dict) -> str:
    order = ranking(records, reviews)
    hosts = hosts_of(records)
    standings = {n: standing(records[n], reviews.get(n)) for n in records}
    gained = list(standings.values()).count("gain")
    signals = (("traces", "Traces"), ("metrics", "Metrics"), ("logs", "Logs"))
    hero = h(
        "section",
        {"class": "hero", "aria-labelledby": "title"},
        sea(site, records, reviews, ("large", "small")),
        h("p", {"class": "tap"}, "Tap an island to list its plugins."),
        h(
            "div",
            {"class": "cartouche"},
            h("h1", {"id": "title"}, "Observability plugins for your coding agent"),
            h(
                "p",
                None,
                f"{len(records)} plugins that teach Claude Code, Copilot, Codex and "
                f"{len(hosts) - 3} other hosts to instrument, query and debug with OpenTelemetry. "
                "Each is checked before it is listed, and pinned to one commit.",
            )
            if len(hosts) > 3
            else None,
            h(
                "form",
                {"class": "hail", "action": site.path(), "method": "get", "role": "search"},
                h("label", {"for": "hail"}, "What do you use, or want to do?"),
                h(
                    "div",
                    None,
                    h(
                        "input",
                        {
                            "type": "search",
                            "id": "hail",
                            "name": "q",
                            "autocomplete": "off",
                            "spellcheck": "false",
                            "placeholder": "grafana, collector, traces…",
                        },
                    ),
                    h("button", {"type": "submit"}, "Show plugins"),
                ),
            ),
            h(
                "noscript",
                None,
                h("p", {"class": "or"}, h("a", {"href": "#plugins"}, "See all the plugins")),
            ),
            h("ul", {"class": "hits", "hidden": True, "aria-label": "First matches"}),
            h(
                "p",
                {"class": "or"},
                h("a", {"href": site.path("guide/")}, "Help me choose one"),
                h("a", {"href": "#measured"}, f"See what {gained} of them change")
                if gained
                else None,
            ),
        ),
        h(
            "ul",
            {"class": "legend", "aria-label": "Key to the chart"},
            *(h("li", {"class": f"key-{key}"}, label) for key, label in signals),
            h("li", {"class": "key-light"}, "An agent measured a gain") if gained else None,
        ),
        h("div", {"class": "note", "hidden": True}),
    )
    picks = []
    useful = [n for n in order if standings[n] not in ("flat", "loss")]
    for category, names in leg_picks(records, useful).items():
        if not names:
            continue
        items = [
            h(
                "li",
                None,
                hoist(site, flags.initials(n)),
                h(
                    "div",
                    None,
                    h("a", {"href": site.path(f"plugins/{n}/")}, n),
                    h("p", None, plain(records[n]["description"])),
                    test_status(records[n], reviews[n]) if n in reviews else None,
                ),
            )
            for n in names
        ]
        picks.append(
            h(
                "li",
                {"class": "stage"},
                h("h3", None, build.CATEGORY_TITLES[category]),
                h("p", {"class": "stage-about"}, build.CATEGORY_TAGLINES[category]),
                h("ul", None, *items),
            )
        )
    rule = (
        "the plugins with a gain measured by our agents, then those with the most starred "
        "repositories"
        if gained
        else "those with the most starred repositories, until our test agents have tried them"
    )
    first = h(
        "section",
        {"class": "first wrap"},
        h("h2", None, "Worth knowing first"),
        h(
            "p",
            {"class": "lead"},
            f"A signal leaves your code, goes through a collector, lands in a backend and is read "
            f"back. For each step, {rule}. Stars count the whole repository, not the plugin alone.",
        ),
        h("ol", {"class": "voyage"}, *picks),
    )
    listing = h(
        "section",
        {"class": "catalogue wrap", "id": "plugins"},
        h("h2", None, "All the plugins"),
        h(
            "details",
            {"class": "order"},
            h("summary", None, "How they are ordered"),
            h("p", None, ORDER),
        ),
        facets(records, reviews),
        h("p", {"class": "count", "role": "status"}, f"{len(records)} plugins"),
        h(
            "ol",
            {"class": "entries"},
            *(row(site, records[n], reviews.get(n), i) for i, n in enumerate(order)),
        ),
        h(
            "div",
            {"class": "nothing", "hidden": True},
            h("p", None, "No plugin matches all of this. Remove a filter, or start again."),
            h("button", {"type": "button", "class": "clear"}, "Clear the filters"),
        ),
    )
    ways = h(
        "section",
        {"class": "ways wrap"},
        h(
            "div",
            None,
            h("h2", None, "Let your agent choose"),
            h(
                "p",
                None,
                "It can see your project, so it compares better than a form. Open it "
                "there and paste:",
            ),
            copyable(agent_prompt(site), "prompt"),
            h(
                "p",
                None,
                "Or install ",
                h("a", {"href": site.path(f"plugins/{GUIDE}/#install")}, GUIDE),
                ": it does this each time you ask.",
            )
            if GUIDE in records
            else None,
        ),
        h(
            "div",
            None,
            h("h2", None, "Add the whole marketplace"),
            h("p", None, "Once added, any plugin installs by its name."),
            host_panels(marketplace_hosts(records)),
        ),
    )
    return document(
        site,
        title="otelyssey: observability plugins for your coding agent",
        description=f"An open marketplace of {len(records)} plugins that teach AI coding agents "
        "to instrument, query and debug with OpenTelemetry. Search, compare, install.",
        path="",
        body=join(hero, measured_section(site, records, reviews), first, listing, ways),
        scripts=("chart", "catalogue"),
        current="plugins",
    )


def neighbours(records: dict[str, dict], name: str, order: list[str]) -> list[str]:
    """The plugins nearest to this one: the categories and the keywords they share."""
    here = records[name]
    common = {"observability", "mcp", "monitoring", "opentelemetry", "skills"}
    words = {k.lower() for k in here["keywords"]} - common

    def near(other: dict) -> float:
        shared = len(words & {k.lower() for k in other["keywords"]})
        same = len(set(here["categories"]) & set(other["categories"]))
        return shared * 2 + same + 2 * (here["categories"][0] == other["categories"][0])

    found = [n for n in order if n != name and near(records[n]) > 0]
    return sorted(found, key=lambda n: (-near(records[n]), order.index(n)))[:NEIGHBOURS]


def coded(text: str) -> Html:
    """A sentence, its backticks turned into code: as they are when one has no pair."""
    if text.count("`") % 2:
        return join(text)
    parts = text.split("`")
    return join(*(h("code", None, part) if i % 2 else part for i, part in enumerate(parts)))


def skills_section(record: dict) -> Html:
    """What the record says of the skills: each of them once the nightly has read the release,
    the first ones in sight and the others one tap away; until then, whether there are some."""
    about = "instructions your agent loads when a task calls for them."
    skills = record.get("skill_list")
    if skills is None and record["skills"]:
        return h("p", None, f"Skills: {about}")
    if not skills:
        return h("p", None, "No skills.")
    items = [
        h(
            "li",
            None,
            h("h3", None, plain(skill["name"])),
            h("p", None, coded(plain(skill["description"])))
            if plain(skill["description"])
            else None,
            h("p", {"class": "asks"}, coded(plain(skill["compatibility"])))
            if "compatibility" in skill
            else None,
        )
        for skill in skills
    ]
    count = "One skill" if len(items) == 1 else f"{len(items)} skills"
    # two or three more are not worth a tap
    shown = len(items) if len(items) <= SKILLS_SHOWN + 3 else SKILLS_SHOWN
    rest = h(
        "details",
        None,
        h("summary", None, f"The {len(items) - shown} other skills"),
        h("ul", {"class": "skills"}, *items[shown:]),
    )
    return join(
        h("p", None, f"{count}: {about} In the publisher’s words:"),
        h("ul", {"class": "skills"}, *items[:shown]),
        rest if shown < len(items) else None,
    )


def plugin_page(site: Site, records: dict, reviews: dict, name: str, order: list[str]) -> str:
    record, review = records[name], reviews.get(name)
    repo = f"https://github.com/{record['repository']}"
    tree = f"{repo}/tree/{record['sha']}" + (f"/{quote(record['path'])}" if record["path"] else "")
    author, stats = record["author"], record["stats"]
    description = plain(record["description"])
    servers = [
        h(
            "li",
            None,
            h("h3", None, key),
            h(
                "p",
                None,
                "Starts " if s["type"] == "stdio" else "Connects to ",
                h("code", None, code(server_target(s))),
                " on your machine." if s["type"] == "stdio" else ".",
            ),
            h(
                "details",
                None,
                h("summary", None, "Its configuration"),
                copyable(
                    json.dumps({key: s}, indent=2, ensure_ascii=False), f"{key} configuration"
                ),
            ),
        )
        for key, s in record["mcp"].items()
    ]
    needs = build.setup_needs(record)
    inside = [
        skills_section(record),
        h("ul", {"class": "servers"}, *servers) if servers else h("p", None, "No MCP server."),
    ]
    if needs:
        inside.append(h("h3", None, "What the MCP server needs"))
        inside.append(h("ul", None, *(h("li", None, coded(need)) for need in needs)))
    inside.append(h("h3", None, "Hooks"))
    inside.append(h("p", None, hooks_sentence(record) + "."))
    if record.get("hooks"):
        files = [
            h("li", None, link(url, plain(path))) for path, url in build.hook_urls(record)[:10]
        ]
        inside.append(h("ul", None, *files))
    codex = record.get("codex", {})
    on_codex = None
    if codex is None:
        on_codex = "Codex cannot read this release yet."
    elif codex:
        on_codex = f"Codex installs {codex['version']}, the last release it reads."
    particulars = [
        ("For", legs(record)),
        (
            "Version",
            join(record["version"], h("small", None, on_codex) if on_codex else None),
        ),
        ("Commit", link(tree, h("code", None, record["sha"][:12]))),
        ("Repository", link(repo, record["repository"])),
        ("Publisher", link(author.get("url"), plain(author["name"]))),
        ("License", plain(record["license"])),
        ("Homepage", link(record["homepage"], "Open") if https(record["homepage"]) else None),
        (
            "Stars",
            stats["stars"]
            and join(
                f"{stats['stars']:,}",
                h(
                    "small",
                    None,
                    f"{stats['forks']:,} fork{'' if stats['forks'] == 1 else 's'}, the "
                    f"whole repository, "
                    f"on {stats['refreshed_at'][:10]}",
                ),
            ),
        ),
        ("Listed since", h("time", {"datetime": record["admitted_at"]}, record["admitted_at"])),
    ]
    keywords = [k for k in map(plain, record["keywords"]) if k]
    near = neighbours(records, name, order)
    versus = site.path("compare/?p=" + ",".join([name, *near[:2]]))
    body = join(
        h(
            "div",
            {"class": "plugin-head"},
            h(
                "div",
                {"class": "wrap"},
                name_hoist(site, name),
                h("h1", None, name),
                h("p", {"class": "about"}, store.cut(description, ABOUT)),
                h(
                    "details",
                    None,
                    h("summary", None, "The whole description"),
                    h("p", None, description),
                )
                if len(description) > ABOUT
                else None,
                h(
                    "p",
                    {"class": "plugin-marks"},
                    h("span", None, f"Described by its publisher, {plain(author['name'])}"),
                    test_status(record, review),
                ),
            ),
        ),
        h(
            "div",
            {"class": "plugin wrap"},
            h(
                "div",
                {"class": "plugin-main"},
                h(
                    "section",
                    {"id": "install"},
                    h("h2", None, "Install"),
                    host_panels(build.installs(record)),
                ),
                review_section(record, review),
                h("section", {"class": "inside"}, h("h2", None, "What it installs"), *inside),
                h(
                    "section",
                    {"class": "near"},
                    h("h2", None, "Near it on the chart"),
                    h(
                        "ul",
                        None,
                        *(
                            h(
                                "li",
                                None,
                                hoist(site, flags.initials(n)),
                                h(
                                    "div",
                                    None,
                                    h("a", {"href": site.path(f"plugins/{n}/")}, n),
                                    h("p", None, plain(records[n]["description"])),
                                ),
                            )
                            for n in near
                        ),
                    ),
                    h("p", None, h("a", {"class": "button", "href": versus}, "Compare them")),
                )
                if near
                else None,
            ),
            h(
                "aside",
                {"class": "particulars", "aria-label": "Particulars"},
                h(
                    "dl",
                    None,
                    *(
                        h("div", None, h("dt", None, term), h("dd", None, value))
                        for term, value in particulars
                        if value is not None
                    ),
                ),
                h(
                    "ul",
                    {"class": "keywords", "aria-label": "Keywords"},
                    *(h("li", None, k) for k in keywords[:16]),
                )
                if keywords
                else None,
            ),
        ),
    )
    return document(
        site,
        title=f"{name}: {build.CATEGORY_TITLES[record['categories'][0]].lower()} plugin, otelyssey",
        description=description,
        path=f"plugins/{name}/",
        body=body,
        card=f"plugins/{name}/card.png",
        scripts=("plugin",),
    )


def guide_page(site: Site, records: dict, reviews: dict) -> str:
    """The questions are the script's, from the data; without it, the catalogue's filters."""
    body = h(
        "div",
        {"class": "guide"},
        h(
            "div",
            {"class": "guide-ask"},
            h("h1", None, "Which one for me?"),
            h(
                "p",
                {"class": "lead"},
                "Answer what you can. The chart keeps the plugins that fit, and says why.",
            ),
            h("form", {"id": "questions"}),
            h("a", {"class": "button see", "href": "#picks", "hidden": True}),
            h(
                "noscript",
                None,
                h(
                    "p",
                    None,
                    "This page needs JavaScript. ",
                    h("a", {"href": site.path("#plugins")}, "See all the plugins"),
                    " instead.",
                ),
            ),
        ),
        h(
            "div",
            {"class": "guide-show"},
            sea(site, records, reviews, ("large", "small")),
            h("p", {"class": "sight", "role": "status"}),
            h("ol", {"class": "picks", "id": "picks"}),
            h(
                "section",
                {"class": "aboard"},
                h("h2", None, "Let your agent look at your project"),
                h(
                    "p",
                    None,
                    h("a", {"href": site.path(f"plugins/{GUIDE}/")}, GUIDE),
                    ", this marketplace’s own plugin, reads the project itself: its languages, "
                    "its SDK, its Collector and its backend. Then it says which plugins fit, and "
                    "why.",
                ),
                host_panels(build.installs(records[GUIDE])),
            )
            if GUIDE in records
            else None,
        ),
    )
    return document(
        site,
        title="Which observability plugin is for me? otelyssey",
        description="Say what you want to do, where your telemetry goes and which coding agent "
        "you use: two or three plugins that fit, and the reason for each.",
        path="guide/",
        body=body,
        scripts=("chart", "guide"),
        current="guide",
    )


def compare_page(site: Site) -> str:
    body = h(
        "div",
        {"class": "compare wrap"},
        h("h1", None, "Compare plugins"),
        h("p", {"class": "lead"}, "Two or three, side by side. What differs stands out."),
        h("form", {"id": "choose"}),
        h("div", {"id": "versus"}),
        h(
            "noscript",
            None,
            h(
                "p",
                None,
                "This page needs JavaScript. ",
                h("a", {"href": site.path("#plugins")}, "See all the plugins"),
                " instead.",
            ),
        ),
    )
    return document(
        site,
        title="Compare observability plugins, otelyssey",
        description="Two or three agent plugins for OpenTelemetry and observability side by side: "
        "what they bring, what they need, where they install, what the test agents measured.",
        path="compare/",
        body=body,
        scripts=("compare",),
        current="compare",
    )


API_FIELDS = (
    ("name", "The plugin’s name, the one the install commands take."),
    ("url", "Its page here."),
    ("version, license, listed_at", "As listed; the date it entered the marketplace."),
    ("categories", "One to four of the ids in the top-level categories, the main one first."),
    (
        "repository",
        "url, path of the plugin in it, ref, sha (the pinned commit) and stars. 0 stars "
        "says nothing: many repositories are made to carry one plugin.",
    ),
    ("skills", "Whether it brings skills."),
    (
        "skill_list",
        "Each skill’s name and description, and compatibility when it states what it needs: the "
        "publisher’s own words. null when they are not read yet, whatever skills says.",
    ),
    ("mcp_servers", "For each: name, type (stdio, streamable-http or sse) and target."),
    ("needs", "What the MCP servers ask of the machine: a program, an address, variables."),
    ("hooks, hooks_detail", "runs, none or unchecked; then the same in a sentence."),
    ("publisher_text", "author, description, keywords, homepage: the publisher’s own words."),
    (
        "install",
        "By host id: a label and steps. A step’s kind is run (shell lines), setting or merge "
        "(JSON for the file it names) or import (an address to give the host).",
    ),
    (
        "review",
        "null, or an AI agent’s review: model, judge, method, version, sha, tested_at, "
        "of_listed_version, verdict, best_for, ratings (1 to 5), tasks, score_without and "
        "score_with (means, 0 to 10), effect, strengths, limits. effect is gain, none (too small "
        "to tell from chance), loss or not measured. Two scores compare only with the same model "
        f"and judge. {JUDGE} A plugin that was only read has no judge, no score and no "
        "usefulness: null each.",
    ),
)


def api_page(site: Site) -> str:
    def own(path: str) -> Html:
        return h("a", {"href": site.path(path)}, site.url(path))

    body = h(
        "div",
        {"class": "prose wrap"},
        h("h1", None, "For agents and scripts"),
        h("p", {"class": "lead"}, "The same catalogue, without the sea."),
        h("h2", None, "Ask your agent"),
        h("p", None, "Open it in your project and paste:"),
        copyable(agent_prompt(site), "prompt"),
        h("h2", None, "Addresses"),
        h(
            "dl",
            {"class": "fields"},
            h("dt", None, own("llms.txt")),
            h(
                "dd",
                None,
                "What the marketplace is, and how an agent picks a plugin and installs it.",
            ),
            h("dt", None, site.url("api/plugins/"), h("i", None, "name"), ".json"),
            h(
                "dd",
                None,
                "One plugin, by its name: its entry of plugins.json under ",
                h("code", None, "plugin"),
                ". An agent reads those it hesitates between.",
            ),
            h("dt", None, own("api/plugins.json")),
            h(
                "dd",
                None,
                "Every plugin: install steps per host, and its review’s summary. Large: for a "
                "script.",
            ),
            h("dt", None, own("feed.xml")),
            h("dd", None, "An Atom feed of the new plugins and the new reviews."),
        ),
        h("h2", None, "The shape of plugins.json"),
        h(
            "p",
            None,
            "The top level holds ",
            h("code", None, "schema"),
            f" (now {SCHEMA}), ",
            h("code", None, "notice"),
            ", ",
            h("code", None, "categories"),
            " and ",
            h("code", None, "plugins"),
            ", in the order of the site. Fields are added without notice; schema changes only "
            "when one goes or changes its meaning.",
        ),
        h(
            "dl",
            {"class": "fields"},
            *(join(h("dt", None, h("code", None, k)), h("dd", None, v)) for k, v in API_FIELDS),
        ),
        h("h2", None, "Whose words these are"),
        h("p", None, coded(PUBLISHER_NOTICE)),
    )
    return document(
        site,
        title="For agents and scripts, otelyssey",
        description="The otelyssey catalogue as JSON, llms.txt for coding agents, and an Atom "
        "feed of new plugins and reviews.",
        path="api/",
        body=body,
        current="api",
    )


def lost_page(site: Site) -> str:
    body = h(
        "div",
        {"class": "lost wrap"},
        name_hoist(site, "404"),
        h("h1", None, "Nothing at this address"),
        h(
            "p",
            {"class": "lead"},
            "The page does not exist, or its plugin has left the marketplace.",
        ),
        h(
            "p",
            None,
            h("a", {"class": "button", "href": site.path("#plugins")}, "See all the plugins"),
        ),
    )
    return document(
        site,
        title="Nothing at this address, otelyssey",
        description="This page does not exist.",
        path="404.html",
        body=body,
        index=False,
    )


# --- the build


def assets(source: Path) -> dict[str, bytes]:
    """What the pages load, from `site/`: the stylesheet, the scripts, the faces, the flags."""
    found = {
        str(path.relative_to(source)): path.read_bytes()
        for path in sorted(source.rglob("*"))
        if path.is_file() and path.relative_to(source).parts[0] in ("fonts", "js", "site.css")
    }
    for name in ("icon.svg", "frame.svg"):
        found[name] = (source / name).read_bytes()
    found["flags.svg"] = flags.sprite().encode()
    return found


def pages(root: Path, origin: str = ORIGIN, base: str = BASE) -> dict[str, bytes]:
    """Every file of the site, by its path."""
    records = store.load_store(root)
    for name, record in records.items():
        # a name is a path and an address here: what the store refuses is not published
        if errors := store.validate_record(record):
            raise ValueError(f".store/{name}.json: {'; '.join(errors)}")
    reviews = load_reviews(root, records)
    source = Path(__file__).parent.parent / "site"
    loaded = assets(source)
    digest = hashlib.sha256()
    for name, data in loaded.items():
        digest.update(f"{name}\0{len(data)}\0".encode() + data)
    site = Site(origin, base, f"assets/{digest.hexdigest()[:12]}")
    order = ranking(records, reviews)
    data = catalogue(site, records, reviews)
    whole = build.render_json(data)
    written: dict[str, str | bytes] = {
        "index.html": home_page(site, records, reviews),
        "guide/index.html": guide_page(site, records, reviews),
        "compare/index.html": compare_page(site),
        "api/index.html": api_page(site),
        "404.html": lost_page(site),
        "api/plugins.json": whole,
        "llms.txt": llms(site, records, reviews, len(whole.encode())),
        "feed.xml": feed(site, records, reviews),
        "sitemap.xml": sitemap(site, records, reviews),
        "card.png": cards.card(
            source / "cards", "otelyssey", "Observability plugins for your coding agent"
        ),
    }
    for plugin in data["plugins"]:
        one = {"schema": data["schema"], "notice": data["notice"], "plugin": plugin}
        written[f"api/plugins/{plugin['name']}.json"] = build.render_json(one)
    for name in records:
        main = build.CATEGORY_TITLES[records[name]["categories"][0]]
        written[f"plugins/{name}/index.html"] = plugin_page(site, records, reviews, name, order)
        written[f"plugins/{name}/card.png"] = cards.card(
            source / "cards", name, f"{main}, for your coding agent"
        )
    for name, data in loaded.items():
        written[f"{site.assets}/{name}"] = data
    return {k: v if isinstance(v, bytes) else v.encode("utf-8") for k, v in written.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="build the website from the store")
    parser.add_argument("--root", default=".", help="the repository root")
    parser.add_argument("--out", default="_site", help="the directory to write, emptied first")
    parser.add_argument("--origin", default=ORIGIN, help="scheme and host it is served from")
    parser.add_argument("--base", default=BASE, help="the path it is served under")
    args = parser.parse_args(argv)
    if not re.match(r"^/(?:[A-Za-z0-9._-]+/)*\Z", args.base):
        print("--base: a path that starts and ends with a slash", file=sys.stderr)
        return 2
    out = Path(args.out)
    # it empties the directory: only one it made, or an empty one
    if out.exists() and any(out.iterdir()) and not (out / "llms.txt").is_file():
        print(f"{out}: not empty, and not a build of this site", file=sys.stderr)
        return 2
    try:
        site = pages(Path(args.root), args.origin, args.base)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    shutil.rmtree(out, ignore_errors=True)
    for relative, data in site.items():
        path = out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"wrote {len(site)} files to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
