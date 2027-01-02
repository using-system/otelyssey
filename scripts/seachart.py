"""The chart of the marketplace: an island per category, a harbour per plugin on its coast.

Drawn from the store alone and always the same for the same store, so a plugin stays where a
visitor saw it. The website animates the sea between the islands (site/js/chart.js)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from scripts.build import CATEGORY_TITLES
from scripts.markup import Html, h

WIDTH, HEIGHT = 1440, 800
PITCHES = range(25, 17, -1)  # between two harbours of a coast: the widest that fits the screen
LABEL = 27  # letters of a name on the chart: the longer ones are cut
LETTER = 7.4  # the width of one, at most
COAST_POINTS = 220
SMALL_WIDTH, SMALL_HEIGHT = 390, 330
# the way of a signal: written by the code, routed by the Collector, kept by a backend, read back
VOYAGE = ("instrumentation", "collector", "backend", "observability")


@dataclass
class Island:
    category: str
    cx: float
    cy: float
    rx: float
    ry: float
    coast: list[tuple[float, float]] = field(default_factory=list)
    ports: dict[str, tuple[float, float, int]] = field(default_factory=dict)
    pitch: float = 0
    letters: dict[int, int] = field(default_factory=lambda: {-1: LABEL, 1: LABEL})  # by side


def coastline(island: Island) -> list[tuple[float, float]]:
    """A rounded box whose edge wanders: the seed is the category, never the clock."""
    rng = random.Random(f"otelyssey {island.category}")
    waves = [
        (k, rng.uniform(0.6, 1) * 0.2 / k**0.7, rng.uniform(0, math.tau))
        for k in (2, 3, 5, 7, 11, 17, 23, 31, 43, 59)
    ]
    points = []
    for i in range(COAST_POINTS):
        a = math.tau * i / COAST_POINTS
        c, s = math.cos(a), math.sin(a)
        box = (abs(c) ** 2.7 + abs(s) ** 2.7) ** (-1 / 2.7)
        r = box * (1 + sum(size * math.sin(k * a + phase) for k, size, phase in waves) * 0.62)
        points.append((island.cx + island.rx * r * c, island.cy + island.ry * r * s))
    return points


def shore(coast: list[tuple[float, float]], y: float, side: int) -> float:
    """Where the coast is at a height, on its west (-1) or its east (1)."""
    found = []
    for (x1, y1), (x2, y2) in zip(coast, coast[1:] + coast[:1], strict=True):
        if min(y1, y2) <= y <= max(y1, y2) and y1 != y2:
            found.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return (max(found) if side > 0 else min(found)) if found else coast[0][0]


def moor(island: Island, names: list[str], pitch: float) -> Island:
    """The harbours in alphabetical order, the west coast first, from north to south."""
    island.coast, island.pitch = coastline(island), pitch
    for side, group in zip((-1, 1), coasts(names), strict=True):
        for i, name in enumerate(group):
            y = island.cy + (i - (len(group) - 1) / 2) * pitch
            island.ports[name] = (shore(island.coast, y, side), y, side)
    return island


def by_category(records: dict[str, dict]) -> dict[str, list[str]]:
    return {c: sorted(n for n, r in records.items() if r["categories"][0] == c) for c in VOYAGE}


def half(names: list[str], pitch: float) -> float:
    """Half the height an island needs for its harbours."""
    return max(1, math.ceil(len(names) / 2)) * pitch / 2


def label(name: str, letters: int = LABEL) -> str:
    return name if len(name) <= letters else name[: letters - 1] + "…"


def coasts(names: list[str]) -> tuple[list[str], list[str]]:
    """The harbours of the west coast, and those of the east."""
    west = len(names) // 2
    return names[:west], names[west:]


def longest(names: list[str], letters: int = LABEL) -> float:
    return LETTER * min(letters, max(map(len, names), default=0))


def large(records: dict[str, dict]) -> tuple[float, list[Island]]:
    """The wide chart: the title stands in its north-west corner, the instrumentation under it,
    the backends in the open, the two others south of them. When a coast grows, its harbours
    come closer first, then the chart grows."""
    for pitch in PITCHES:
        height, islands = lay(by_category(records), pitch)
        if height <= HEIGHT:
            break
    return height, islands


def lay(names: dict[str, list[str]], pitch: float) -> tuple[float, list[Island]]:
    rooms = zip(names.items(), (46, 40, 46, 52), strict=True)
    ry = {c: half(n, pitch) + room for (c, n), room in rooms}
    north = 100  # above the backends, the compass rose beside
    south = north + 2 * ry["backend"] + 10
    height = max(
        HEIGHT,
        500 + 2 * ry["instrumentation"] + 66,
        south + 2 * max(ry["collector"], ry["observability"]) + 66,
    )
    rx = {"instrumentation": 104, "collector": 82, "backend": 92, "observability": 88}
    # the three southern islands share a width: the east one keeps its names off the edge, and
    # the names between them are cut until the middle one has its place
    sides = {category: coasts(group) for category, group in names.items()}
    east = min(1262, 1306 - longest(sides["observability"][1]))
    start, end = 330 + 104 * 1.1 + 13, east - 88 * 1.1 - 13
    body = 2 * (82 * 1.1 + 13)
    for letters in range(LABEL, 7, -1):
        west_of, east_of = (longest(group, letters) for group in sides["collector"])
        room = end - start - body - west_of - east_of
        room -= longest(sides["instrumentation"][1], letters)
        room -= longest(sides["observability"][0], letters)
        if room >= 40:
            break
    middle = start + longest(sides["instrumentation"][1], letters) + room / 2 + west_of + body / 2
    places = {
        "instrumentation": (330, height - ry["instrumentation"] - 66),
        "collector": (round(middle), height - ry["collector"] - 84),
        "backend": (968, north + ry["backend"]),
        "observability": (round(east), height - ry["observability"] - 74),
    }
    islands = {c: Island(c, *places[c], rx[c], ry[c]) for c in VOYAGE}
    islands["instrumentation"].letters[1] = letters
    islands["collector"].letters = {-1: letters, 1: letters}
    islands["observability"].letters[-1] = letters
    return height, [moor(island, names[c], pitch) for c, island in islands.items()]


def small(records: dict[str, dict]) -> tuple[float, list[Island]]:
    """The phone's chart: the four islands, a dot per harbour, no room for their names."""
    places = {
        "instrumentation": (82, 92, 64, 58),
        "collector": (98, 250, 50, 42),
        "backend": (216, 168, 46, 114),
        "observability": (332, 92, 50, 56),
    }
    islands = []
    for category, names in by_category(records).items():
        island = Island(category, *places[category])
        longest = max(1, math.ceil(len(names) / 2))
        islands.append(moor(island, names, min(15, 1.5 * island.ry / longest)))
    return SMALL_HEIGHT, islands


def path(points: list[tuple[float, float]]) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points) + "Z"


def rose(x: float, y: float, r: float, reach: float) -> Html:
    """A compass rose and its rhumb lines, as the portolan charts drew them."""
    rhumbs, petals = [], []
    for i in range(32):
        a = math.tau * i / 32
        c, s = math.sin(a), -math.cos(a)
        line = {"x1": f"{x + c * r:.1f}", "y1": f"{y + s * r:.1f}"}
        line |= {"x2": f"{x + c * reach:.1f}", "y2": f"{y + s * reach:.1f}"}
        if i % 2 == 0:
            rhumbs.append(h("line", line))
        if i % 4 == 0:
            tip = r * (1 if i % 8 == 0 else 0.68)
            for turn, kind in ((-0.39, "dark"), (0.39, "light")):
                px, py = math.sin(a + turn) * r * 0.24, -math.cos(a + turn) * r * 0.24
                points = f"{x:.1f},{y:.1f} {x + c * tip:.1f},{y + s * tip:.1f} "
                points += f"{x + px:.1f},{y + py:.1f}"
                petals.append(h("polygon", {"points": points, "class": f"petal-{kind}"}))
    ring = {"cx": f"{x:g}", "cy": f"{y:g}", "class": "rose-ring"}
    return h(
        "g",
        {"aria-hidden": "true"},
        h("g", {"class": "rhumbs"}, *rhumbs),
        h("g", {"class": "rose"}, h("circle", ring | {"r": f"{r * 0.8:g}"}), *petals),
    )


def light(x: float, y: float, state: str) -> Html:
    """A harbour's mark. The magenta flare is the charts' own sign for a light: here, a plugin
    that made an agent's answers better in a test of its listed version."""
    at = f"translate({x:.1f} {y:.1f})"
    flare = h("path", {"class": "flare", "d": "M1.5 -2C6 -5 13 -13 17 -19C18 -12 11 -2 3 2Z"})
    return h(
        "g",
        {"transform": at},
        flare if state == "gain" else None,
        h("circle", {"class": "halo", "r": 11}),
        h("circle", {"class": "dot", "r": 4}),
    )


def draw(
    size: str,
    records: dict[str, dict],
    states: dict[str, str],
    address,
    about: str,
) -> Html:
    """The chart as SVG: `large` links each harbour to its page, `small` links the islands only.
    `address(kind, name)` gives the link of a plugin or a category."""
    wide = size == "large"
    width = WIDTH if wide else SMALL_WIDTH
    height, islands = (large if wide else small)(records)
    shallows, lands = [], []
    for island in islands:
        outline = path(island.coast)
        for depth in ("deep", "shoal"):
            shallows.append(h("path", {"class": f"water-{depth}", "d": outline}))
    for island in islands:
        title = CATEGORY_TITLES[island.category]
        count = len(island.ports)
        ports = []
        for name, (x, y, side) in island.ports.items():
            mark = light(x, y, states[name])
            place = {"class": "port", "data-port": name}
            place |= {"data-x": f"{x:.1f}", "data-y": f"{y:.1f}", "data-side": side}
            if not wide:
                ports.append(h("g", place, mark))
                continue
            text = {"x": f"{x + 13 * side:.1f}", "y": f"{y + 4.5:.1f}"}
            text["text-anchor"] = "start" if side > 0 else "end"
            # a target as wide as its label, which a finger or a pointer does not miss
            words = label(name, island.letters[side])
            reach = 20 + 7.6 * len(words)
            target = {"x": f"{x - 10 if side > 0 else x - reach + 10:.1f}", "width": f"{reach:.0f}"}
            target |= {
                "y": f"{y - island.pitch / 2:.1f}",
                "height": island.pitch,
                "class": "target",
            }
            ports.append(
                h(
                    "a",
                    place | {"href": address("plugin", name), "aria-label": name},
                    h("rect", target),
                    mark,
                    h("text", text, words),
                )
            )
        middle = {"x": f"{island.cx:g}", "text-anchor": "middle"}
        lands.append(
            h(
                "g",
                {
                    "class": "island",
                    "data-island": island.category,
                    "data-cx": f"{island.cx:.0f}",
                    "data-cy": f"{island.cy:.0f}",
                    "data-rx": f"{island.rx:.0f}",
                    "data-ry": f"{island.ry:.0f}",
                },
                h(
                    "a",
                    {"class": "island-name", "href": address("category", island.category)},
                    h("title", None, f"Show the {title} plugins"),
                    h("path", {"class": "land", "d": path(island.coast)}),
                    h("text", middle | {"y": f"{island.cy:.0f}"}, title),
                    h(
                        "text",
                        middle | {"y": f"{island.cy + (19 if wide else 13):.0f}", "class": "count"},
                        f"{count} plugin{'' if count == 1 else 's'}",
                    ),
                ),
                *ports,
            )
        )
    return h(
        "svg",
        {
            "class": f"chart chart-{size}",
            "viewBox": f"0 0 {width} {height:g}",
            "role": "group",
            "aria-label": about,
        },
        rose(690, 84, 56, 1500) if wide else rose(330, 262, 24, 420),
        h("g", {"class": "shallows", "aria-hidden": "true"}, *shallows),
        h("g", {"class": "course", "aria-hidden": "true"}),
        *lands,
    )
