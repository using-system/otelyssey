"""The image a link to the site shows when it is shared: a plugin's name hoisted in signal flags.

A PNG, which every reader of social cards takes, drawn without an image library: flat shapes, and
letters blended from `site/cards/` (the site's display face, its ASCII rendered once at three
sizes, as grey PNGs whose rows carry no filter). Only the plugin's name, which the store holds to
lowercase letters, digits, dots and dashes, is printed; never its own text."""

from __future__ import annotations

import json
import struct
import zlib
from functools import cache
from pathlib import Path

from scripts import flags

WIDTH, HEIGHT = 1200, 630
SEA, SHALLOW, LAND = (217, 236, 243), (186, 218, 232), (242, 220, 155)
INK, PAPER = (19, 41, 59), (255, 255, 255)
MARGIN = 84
SUBROWS = 4


def rgb(color: str) -> tuple[int, int, int]:
    return tuple(bytes.fromhex(color[1:]))  # type: ignore[return-value]


class Canvas:
    def __init__(self, color: tuple[int, int, int]):
        self.rows = [bytearray(bytes(color) * WIDTH) for _ in range(HEIGHT)]

    def rect(self, x: int, y: int, w: int, h: int, color: tuple[int, int, int]) -> None:
        x, end = max(0, x), min(WIDTH, x + w)
        for row in self.rows[max(0, y) : max(0, y + h)]:
            row[3 * x : 3 * end] = bytes(color) * (end - x)

    def blend(self, x: int, y: int, color: tuple[int, int, int], amount: float) -> None:
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            row = self.rows[y]
            for i in range(3):
                old = row[3 * x + i]
                row[3 * x + i] = round(old + (color[i] - old) * amount)

    def png(self) -> bytes:
        def chunk(kind: bytes, data: bytes) -> bytes:
            body = kind + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
        pixels = zlib.compress(b"".join(b"\0" + bytes(row) for row in self.rows), 9)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", pixels)
            + chunk(b"IEND", b"")
        )


def span(shape: tuple, y: float) -> tuple[float, float] | None:
    """Where a convex shape lies on a horizontal line, in the flag's units."""
    if shape[0] == "disc":
        reach = shape[1] ** 2 - (y - 30) ** 2
        return (30 - reach**0.5, 30 + reach**0.5) if reach > 0 else None
    found = []
    for (x1, y1), (x2, y2) in zip(shape, shape[1:] + shape[:1], strict=True):
        if min(y1, y2) <= y < max(y1, y2):
            found.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return (max(0, min(found)), min(60, max(found))) if len(found) > 1 else None


@cache
def flag(letter: str, size: int) -> tuple:
    """The pixels of a flag: for each, its color and how much of it the cloth covers."""
    pixels = [[((0, 0, 0), 0.0)] * size for _ in range(size)]
    for shape, color in flags.FLAGS[letter]:
        for y in range(size):
            cover = [0.0] * size
            for sub in range(SUBROWS):
                found = span(shape, (y + (sub + 0.5) / SUBROWS) * 60 / size)
                if not found:
                    continue
                start, end = found[0] * size / 60, found[1] * size / 60
                for x in range(int(start), min(size, int(end) + 1)):
                    cover[x] += max(0.0, min(x + 1, end) - max(x, start)) / SUBROWS
            for x, amount in enumerate(cover):
                if amount <= 0:
                    continue
                old, alpha = pixels[y][x]
                if color is None:
                    pixels[y][x] = old, alpha * (1 - amount)
                    continue
                new = rgb(color)
                if alpha:
                    new = tuple(round(o + (n - o) * amount) for o, n in zip(old, new, strict=True))
                pixels[y][x] = new, max(alpha, min(1.0, amount))
    return tuple(tuple(row) for row in pixels)


def hoist(canvas: Canvas, letters: str, x: int, y: int, size: int, gap: int) -> None:
    for letter in letters:
        for dy, row in enumerate(flag(letter, size)):
            for dx, (color, amount) in enumerate(row):
                if amount:
                    canvas.blend(x + dx, y + dy, color, amount)
        x += size + gap


@cache
def glyphs(directory: Path) -> dict[int, dict]:
    sizes = json.loads((directory / "glyphs.json").read_text(encoding="utf-8"))
    for size, sheet in sizes.items():
        data = (directory / f"glyphs-{size}.png").read_bytes()
        packed, at = b"", 8
        while at < len(data):
            length = struct.unpack(">I", data[at : at + 4])[0]
            if data[at + 4 : at + 8] == b"IDAT":
                packed += data[at + 8 : at + 8 + length]
            at += length + 12
        raw, stride = zlib.decompress(packed), sheet["width"] + 1
        sheet["rows"] = [raw[i * stride + 1 : (i + 1) * stride] for i in range(sheet["height"])]
    return {int(size): sheet for size, sheet in sizes.items()}


def cells(sheet: dict, text: str) -> list[tuple[int, int]]:
    return [tuple(sheet["cells"][ord(c) - 32 if 32 <= ord(c) < 127 else 31]) for c in text]


def write(canvas: Canvas, sheet: dict, text: str, x: int, y: int, color: tuple) -> None:
    pad = sheet["pad"]
    for start, advance in cells(sheet, text):
        for dy, row in enumerate(sheet["rows"]):
            for dx, grey in enumerate(row[start : start + advance + 2 * pad]):
                if grey:
                    canvas.blend(x - pad + dx, y + dy, color, grey / 255)
        x += advance


def card(directory: Path, name: str, line: str) -> bytes:
    """A name in flags, in letters, and one line of the site's own words."""
    canvas = Canvas(SEA)
    canvas.rect(0, HEIGHT - 124, WIDTH, 124, SHALLOW)
    canvas.rect(0, HEIGHT - 104, WIDTH, 104, LAND)
    # the scale a chart carries around its frame
    step = WIDTH // 24
    for i in range(24):
        for y in (0, HEIGHT - 14):
            canvas.rect(i * step, y, step, 14, INK if i % 2 else PAPER)
    letters = flags.spelled(name)
    room = WIDTH - 2 * MARGIN
    size = min(150, (room + 10) // max(1, len(letters)) - 10)
    if size < 50:  # too long a name for one line of flags: its initials
        letters, size = flags.initials(name), 150
    hoist(canvas, letters, MARGIN, 250 - size, size, 10)
    sheets = glyphs(directory)
    sheet = next(
        (sheets[s] for s in (96, 64) if sum(a for _, a in cells(sheets[s], name)) <= room),
        sheets[34],
    )
    write(canvas, sheet, name, MARGIN, 398 - sheet["ascent"], INK)
    write(canvas, sheets[34], line, MARGIN, 424, INK)
    write(canvas, sheets[34], "otelyssey", MARGIN, HEIGHT - 82, INK)
    return canvas.png()
