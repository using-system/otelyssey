"""The international signal flags, one drawing for the website and its social cards: a plugin's
emblem is its own name, hoisted. No logo is copied, none is invented."""

from __future__ import annotations

from scripts.markup import Html, h

SIZE = 60
RED, BLUE, YELLOW, BLACK, WHITE = "#d2232a", "#1d4e9e", "#f7c628", "#16202b", "#ffffff"
INITIALS = 3


def rect(x: float, y: float, w: float, height: float, color: str) -> tuple:
    return ((x, y), (x + w, y), (x + w, y + height), (x, y + height)), color


def field(color: str) -> tuple:
    return rect(0, 0, SIZE, SIZE, color)


def columns(*colors: str) -> list[tuple]:
    w = SIZE / len(colors)
    return [rect(i * w, 0, w, SIZE, color) for i, color in enumerate(colors)]


def rows(*colors: str) -> list[tuple]:
    w = SIZE / len(colors)
    return [rect(0, i * w, SIZE, w, color) for i, color in enumerate(colors)]


def quarters(a: str, b: str, c: str, d: str) -> list[tuple]:
    return [rect(0, 0, 30, 30, a), rect(30, 0, 30, 30, b), rect(0, 30, 30, 30, c)] + [
        rect(30, 30, 30, 30, d)
    ]


def cross(color: str, width: float) -> list[tuple]:
    start = (SIZE - width) / 2
    return [rect(start, 0, width, SIZE, color), rect(0, start, SIZE, width, color)]


def saltire(color: str) -> list[tuple]:
    return [
        (((0, 0), (9, 0), (60, 51), (60, 60), (51, 60), (0, 9)), color),
        (((60, 0), (60, 9), (9, 60), (0, 60), (0, 51), (51, 0)), color),
    ]


def disc(color: str, radius: float) -> tuple:
    return ("disc", radius), color


def swallowtail(left: str, right: str) -> list[tuple]:
    return [
        rect(0, 0, 30, SIZE, left),
        (((30, 0), (60, 0), (44, 30), (30, 30)), right),
        (((30, 30), (44, 30), (60, 60), (30, 60)), right),
    ]


def pennant(shapes: list[tuple]) -> list[tuple]:
    """A numeral flies on a tapered flag: the same field, its corners cut."""
    return shapes + [(((0, 0), (60, 0), (60, 15)), None), (((0, 60), (60, 45), (60, 60)), None)]


# each a list of convex shapes, the last on top; None cuts the cloth away
FLAGS: dict[str, list[tuple]] = {
    "a": swallowtail(WHITE, BLUE),
    "b": swallowtail(RED, RED),
    "c": rows(BLUE, WHITE, RED, WHITE, BLUE),
    "d": [field(YELLOW), rect(0, 15, 60, 30, BLUE)],
    "e": rows(BLUE, RED),
    "f": [field(WHITE), (((30, 0), (60, 30), (30, 60), (0, 30)), RED)],
    "g": columns(YELLOW, BLUE, YELLOW, BLUE, YELLOW, BLUE),
    "h": columns(WHITE, RED),
    "i": [field(YELLOW), disc(BLACK, 15)],
    "j": rows(BLUE, WHITE, BLUE),
    "k": columns(YELLOW, BLUE),
    "l": quarters(YELLOW, BLACK, BLACK, YELLOW),
    "m": [field(BLUE), *saltire(WHITE)],
    "n": [field(WHITE)]
    + [rect(15 * c, 15 * r, 15, 15, BLUE) for r in range(4) for c in range(4) if (r + c) % 2 == 0],
    "o": [field(RED), (((0, 0), (60, 60), (0, 60)), YELLOW)],
    "p": [field(BLUE), rect(20, 20, 20, 20, WHITE)],
    "q": [field(YELLOW)],
    "r": [field(RED), *cross(YELLOW, 14)],
    "s": [field(WHITE), rect(20, 20, 20, 20, BLUE)],
    "t": columns(RED, WHITE, BLUE),
    "u": quarters(RED, WHITE, WHITE, RED),
    "v": [field(WHITE), *saltire(RED)],
    "w": [field(BLUE), rect(12, 12, 36, 36, WHITE), rect(23, 23, 14, 14, RED)],
    "x": [field(WHITE), *cross(BLUE, 14)],
    "y": [field(YELLOW)]
    + [
        (((o, 0), (o + 12, 0), (o + 12 - 60, 60), (o - 60, 60)), RED) for o in (12, 36, 60, 84, 108)
    ],
    "z": [
        (((0, 0), (60, 0), (30, 30)), YELLOW),
        (((60, 0), (60, 60), (30, 30)), BLUE),
        (((60, 60), (0, 60), (30, 30)), RED),
        (((0, 60), (0, 0), (30, 30)), BLACK),
    ],
    "0": pennant(columns(YELLOW, RED, YELLOW)),
    "1": pennant([field(WHITE), disc(RED, 13)]),
    "2": pennant([field(BLUE), disc(WHITE, 13)]),
    "3": pennant(columns(RED, WHITE, BLUE)),
    "4": pennant([field(RED), *cross(WHITE, 12)]),
    "5": pennant(columns(YELLOW, BLUE)),
    "6": pennant(rows(BLACK, WHITE)),
    "7": pennant(rows(YELLOW, RED)),
    "8": pennant([field(WHITE), *cross(RED, 12)]),
    "9": pennant(quarters(WHITE, BLACK, RED, YELLOW)),
}


def spelled(name: str) -> str:
    """The letters and digits of a name, the ones a flag exists for."""
    return "".join(c for c in name.lower() if c in FLAGS)


def initials(name: str) -> str:
    """Three flags at most: the initials of a name in several words, the start of a single one."""
    words = [w for w in (spelled(part) for part in name.replace(".", "-").split("-")) if w]
    return ("".join(w[0] for w in words) if len(words) > 1 else "".join(words))[:INITIALS]


def sprite() -> Html:
    """Every flag as a symbol, clipped to its cloth."""
    symbols = []
    for letter, shapes in FLAGS.items():
        cloth = "0,0 60,0 60,60 0,60"
        if letter in "ab":
            cloth = "0,0 60,0 44,30 60,60 0,60"
        elif letter.isdigit():
            cloth = "0,0 60,15 60,45 0,60"
        drawn = []
        for shape, color in shapes:
            if color is None:
                continue
            if shape[0] == "disc":
                drawn.append(h("circle", {"cx": 30, "cy": 30, "r": shape[1], "fill": color}))
            else:
                points = " ".join(f"{x:g},{y:g}" for x, y in shape)
                drawn.append(h("polygon", {"points": points, "fill": color}))
        clip = h("clipPath", {"id": f"c{letter}"}, h("polygon", {"points": cloth}))
        edge = {"points": cloth, "fill": "none", "stroke": BLACK, "stroke-opacity": ".45"}
        symbols.append(
            h(
                "symbol",
                {"id": letter, "viewBox": "0 0 60 60"},
                clip,
                h("g", {"clip-path": f"url(#c{letter})"}, *drawn),
                h("polygon", edge | {"stroke-width": 2}),
            )
        )
    return h("svg", {"xmlns": "http://www.w3.org/2000/svg"}, *symbols)
