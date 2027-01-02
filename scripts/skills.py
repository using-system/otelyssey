"""What a plugin's skills say of themselves, for the record's `skill_list`: read as text, cleaned
and bounded, never an instruction."""

from __future__ import annotations

import os
import re
from pathlib import Path

from scripts import store

SIZE = 64 * 1024  # what is read of a SKILL.md: its frontmatter is at the top
KEY_RE = re.compile(r"(description|compatibility)[ \t]*:(?:[ \t]+(.*))?\Z")
BLOCK_RE = re.compile(r"[>|][+-]?[1-9]?[+-]?(?:[ \t]+#.*)?\Z")
# a character by its code, a line that `\` folds (joined: its break and its indent are nothing, up
# to a `\` before a space), or one character
ESCAPE_RE = re.compile(
    r"\\(?:x([0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|U(000[0-9a-fA-F]{5}|0010[0-9a-fA-F]{4})"
    r"| +(?:\\(?= ))?|(.))"
)
DOUBLE_RE = re.compile(r'"(?:[^"\\]|\\.)*"')
SINGLE_RE = re.compile(r"'((?:[^']|'')*)'")


def one_line(value: str, limit: int) -> str:
    """One line of printable characters, cut at a word when it is longer than the limit."""
    line = " ".join("".join(c if c.isprintable() else " " for c in value).split())
    if len(line) <= limit:
        return line
    # the character at the cut too: a word that ends right there stays whole
    return (line[:limit].rpartition(" ")[0] or line[: limit - 1]).rstrip(" ,;:.") + "…"


def _unescaped(escape: re.Match) -> str:
    """What an escape of a double-quoted value stands for, every white space being a space."""
    if code := escape[1] or escape[2] or escape[3]:
        return chr(int(code, 16))
    return escape[4] if escape[4] in ('"', "\\", "/") else " " if escape[4] else ""


def _scalar(first: str, rest: list[str]) -> str:
    """The text of a YAML value, its first line and the indented ones below: a block, a quoted or
    a plain one. What is none of these is kept as it is written."""
    if first.startswith("#"):
        first = ""
    if BLOCK_RE.match(first):
        return " ".join(rest)
    value = " ".join([first, *rest]).strip()
    if quoted := DOUBLE_RE.match(value):
        return ESCAPE_RE.sub(_unescaped, quoted[0][1:-1])
    if quoted := SINGLE_RE.match(value):
        return quoted[1].replace("''", "'")
    return re.split(r"(?:^|\s)#", value, maxsplit=1)[0]


def front(text: str) -> dict[str, str]:
    """The description and the compatibility of a SKILL.md's frontmatter, the ones it has."""
    lines = [line.rstrip() for line in text.removeprefix("\ufeff").split("\n")]
    if lines[0] != "---" or "---" not in lines[1:]:
        return {}
    lines = lines[1 : lines.index("---", 1)]
    found: dict[str, str] = {}
    for number, line in enumerate(lines, 1):
        if not (key := KEY_RE.match(line)):
            continue
        end = number
        while end < len(lines) and (not lines[end] or lines[end][0] in " \t"):
            end += 1
        found[key[1]] = _scalar(key[2] or "", lines[number:end])
    return found


def read(checkout: Path, path: str) -> list[dict]:
    """The record's `skill_list` of the plugin at this path of the checkout. A skill's name is its
    directory, as the Agent Skills format wants; a link is followed inside the checkout only."""
    checkout = Path(os.path.realpath(checkout))
    directory = checkout / path / "skills"
    found: dict[str, dict] = {}
    for skill in sorted(directory.iterdir()) if directory.is_dir() else []:
        file = Path(os.path.realpath(skill / "SKILL.md"))
        name = one_line(skill.name.replace("`", "'"), store.SKILL_LIMITS["name"])
        if not file.is_relative_to(checkout) or not file.is_file() or not name:
            continue
        with open(file, "rb") as opened:
            texts = front(opened.read(SIZE).decode("utf-8", "replace"))
        entry = {"name": name, "description": ""}
        for key, value in texts.items():
            if line := one_line(value, store.SKILL_LIMITS[key]):
                entry[key] = line
        found[name] = entry
        if len(found) == store.SKILLS:
            break
    return list(found.values())
