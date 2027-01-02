"""Which plugins of the store are close to another one, and why: the exact part of finding the same
plugin under another name. A reason is one to compare them, never a proof: the review reads both.
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path
from urllib.parse import urlsplit

from scripts import store

# no two listed plugins share more than 34 % of a skill's words, nor 31 % of their own (47 plugins,
# 2027-01-02); a copy keeps most of them
SAME_WORDS = 0.5
SAME_NAME = 0.85  # of its letters: the closest two listed plugins are at 0.81
VARIABLE_RE = re.compile(r"\$\{[^}]*\}?")
# a package, an image or a program, without its version or its tag
PACKAGE_RE = re.compile(r"@?\w[^@=:<>~!\[;,]*")
FILE_RE = re.compile(r"[./$]|.*\.(?:[cm]?[jt]sx?|jar|py|rb|sh)\Z")
# what launches a server, or says nothing of it
COMMON = set(
    "bash bun bunx c cmd deno dlx docker exec go java node npm npx pipx pnpm podman python python3 "
    "run sh tool ts-node tsx uv uvx x yarn mcp-remote app cli dist index main mcp mcp-server serve "
    "server start".split()
)
# an option's value is not the server's name, except after these: the first ones have no value
BARE = set(
    "-- -c -i -it -jar -lc -m -q -t -y --allow-http --init --isolated --no-cache --quiet --rm "
    "--yes".split()
)
PACKAGE = set("-p --from --package --refresh-package".split())


@cache
def _words(value: str) -> frozenset[str]:
    return frozenset(re.findall(r"\w+", value.casefold()))


def same_text(one: str, other: str) -> bool:
    """Most of their words in common: the same text, or one hardly rewritten."""
    words, others = _words(one), _words(other)
    return len(words & others) > SAME_WORDS * len(words | others)


def address(url: str) -> str | None:
    """A server's host and path; None for what each user sets, which names no server."""
    try:
        parts = urlsplit(VARIABLE_RE.sub("$", url))
        host = parts.hostname or ""
    except ValueError:
        return None
    if "." not in host.strip("$.") or host.startswith("127.") or host == "0.0.0.0":
        return None
    # git+https://host/owner/repo@v1
    return host + re.sub(r"(?<=[^/])@[^/]*\Z", "", parts.path.rstrip("/").casefold())


def _name(word: str) -> str | None:
    """What a word of a command line names: a remote server, a file without its directories, a
    package without its version."""
    if "://" in word:
        return address(word)
    if FILE_RE.match(word):
        word = word.rpartition("/")[2].partition(".")[0]
    found = PACKAGE_RE.match(word)
    name = found[0].casefold() if found else ""
    # a port, an IP address
    return None if name in COMMON or name.replace(".", "").isdigit() else name or None


def server_names(server: dict) -> set[str]:
    """What tells a server from another: its address, or the package and the program it starts,
    whatever their version; what follows is the program's own."""
    if "url" in server:
        return {found} if (found := address(server["url"])) else set()
    names: set[str] = set()
    option = ""
    for word in " ".join([server["command"], *server.get("args", [])]).split():
        if word.startswith("-"):
            option, _, word = word.partition("=")
            if not word:
                continue
        if (not option or option in BARE | PACKAGE) and (name := _name(word)):
            names.add(name)
            if option not in PACKAGE:
                break
        option = ""
    return names


def reasons(plugin: dict, other: dict) -> list[str]:
    """Why the two are close, nothing of the plugins' own text in it. Two numbers are the first's,
    then the second's."""
    found = []
    if all(plugin[k].casefold() == other[k].casefold() for k in ("repository", "path")):
        found.append("the same repository and path")
    ours, theirs = plugin.get("skill_list", []), other.get("skill_list", [])
    sizes = f"{len(ours)} and {len(theirs)}"
    copies = sum(any(same_text(s["description"], o["description"]) for o in theirs) for s in ours)
    if copies:
        found.append(f"skills with nearly the same description: {copies}, of {sizes}")
    names = {s["name"].casefold() for s in ours} & {s["name"].casefold() for s in theirs}
    # one name alone is a common word: two listed plugins have an `investigate`
    if len(names) > 1 and 2 * len(names) >= min(len(ours), len(theirs)):
        found.append(f"skill names in common: {len(names)}, of {sizes}")
    servers, others = (set().union(*map(server_names, p["mcp"].values())) for p in (plugin, other))
    if servers & others:
        found.append("the same MCP server")
    name, known = (re.sub(r"[^a-z0-9]", "", p["name"]) for p in (plugin, other))
    if SequenceMatcher(None, name, known).ratio() >= SAME_NAME:
        found.append("nearly the same name")
    if same_text(plugin["description"], other["description"]):
        found.append("nearly the same description")
    return found


def unread(record: dict) -> bool:
    """Its skills are not in the store yet: nothing was compared but the rest."""
    return record["skills"] and "skill_list" not in record


def close(plugin: dict, records: dict[str, dict]) -> dict[str, list[str]]:
    """The records close to the plugin, each with the reasons."""
    found = {}
    for name, record in records.items():
        why = reasons(plugin, record)
        if unread(record):
            why.append("its skills are not in the store yet")
        if why:
            found[name] = why
    return found


def line(record: dict, validation: dict, records: dict[str, dict]) -> str:
    """What the intake says of a submission, its derived record and its validation: the close
    records, for the review to open. Not how many were compared: the comment would change with every
    admission, and a ruling older than the comment is refused."""
    skills = validation["skill_list"]
    found = close({**record, "skill_list": skills}, records)
    named = ", ".join(f"`{name}` ({'; '.join(why)})" for name, why in found.items()) or "none"
    said = f"compared with every record; close ones, for the review to compare: {named}"
    if blank := sum(not skill["description"] for skill in skills):
        said += f"; not compared, no description read: {blank} of its {len(skills)} skills"
    return said


def unnamed(record: dict, comment: str, records: dict[str, dict]) -> list[str]:
    """The close records that the intake's comment does not name: admitted, or changed, since."""
    stated = re.search(r"^\*\*Store\*\*: .*", comment, re.MULTILINE)
    named = re.findall(r"`([^`]*)` \(", stated[0]) if stated else []
    return [name for name in close(record, records) if name not in named]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="the plugins of the store close to one another")
    parser.add_argument("--root", default=".", help="the repository root")
    parser.add_argument(
        "--submission",
        nargs=2,
        metavar=("DERIVED", "VALIDATION"),
        type=Path,
        help="derive.py's and validate.py's JSON: compare that one only",
    )
    parser.add_argument(
        "--admission",
        nargs=2,
        metavar=("RECORD", "COMMENT"),
        type=Path,
        help="the record to admit, the intake's comment: fail on a close record it does not name",
    )
    args = parser.parse_args(argv)
    records = store.load_store(Path(args.root))
    if args.submission:
        derived, validation = (json.loads(f.read_text(encoding="utf-8")) for f in args.submission)
        print(line(derived["record"], validation, records))
        return 0
    if args.admission:
        record, comment = (f.read_text(encoding="utf-8") for f in args.admission)
        new = unnamed(json.loads(record), comment, records)
        for name in new:
            print(f"{name}: close, and the intake's comment does not name it")
        return 1 if new else 0
    for (one, plugin), (other, record) in itertools.combinations(records.items(), 2):
        if why := reasons(plugin, record):
            print(f"{one} and {other}: {'; '.join(why)}")
    for name in filter(lambda name: unread(records[name]), records):
        print(f"{name}: its skills are not in the store yet")
    print(f"{len(records)} records compared two by two")
    return 0


if __name__ == "__main__":
    sys.exit(main())
