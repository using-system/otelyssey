"""Whether a listed plugin loads its skills on Claude Code, installed from the generated catalog.

An install that succeeds says nothing of what it installed (#192), and the smoke installs a local
copy: this one goes through the catalog's own source, over the network.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

from scripts import build, smoke, store

SKILLS_RE = re.compile(r"^\s*Skills \((\d+)\)", re.MULTILINE)


def candidate(records: dict[str, dict]) -> str | None:
    """The first plugin with a skill in a subdirectory, the source the hosts disagree on."""
    return next((n for n, r in records.items() if r["path"] and r["skills"]), None)


def skills_loaded(root: Path, name: str, home: Path) -> tuple[int, str]:
    """The number of skills Claude Code lists for the plugin once installed from the root's
    catalog, 0 when a command fails; with the last output."""
    plugin = f"{name}@{build.MARKETPLACE_NAME}"
    output = ""
    for args in (["marketplace", "add", str(root.resolve())], ["install", plugin]):
        code, output = smoke._run(["claude", "plugin", *args], home)
        if code != 0:
            return 0, output
    code, output = smoke._run(["claude", "plugin", "details", plugin], home)
    found = SKILLS_RE.search(output)
    return (int(found[1]) if code == 0 and found else 0), output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="install a listed plugin, count its skills")
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    name = candidate(store.load_store(Path(args.root)))
    if name is None:
        print("no listed plugin has a skill in a subdirectory")
        return 0
    if shutil.which("claude") is None:
        print("the claude CLI is not on this machine", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="otelyssey-") as home:
        count, output = skills_loaded(Path(args.root), name, Path(home))
    if not count:
        print(f"{name}: no skill loaded on Claude Code\n{output}")
        return 1
    print(f"{name}: {count} skill(s) loaded on Claude Code")
    return 0


if __name__ == "__main__":
    sys.exit(main())
