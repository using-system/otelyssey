"""Whether a listed plugin loads its skills and MCP servers on Claude Code, from the catalog.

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

INVENTORY_RE = re.compile(r"^\s*(Skills|MCP servers) \((\d+)\)", re.MULTILINE)


def candidate(records: dict[str, dict]) -> str | None:
    """The first plugin with a skill in a subdirectory, the source the hosts disagree on."""
    return next((n for n, r in records.items() if r["path"] and r["skills"]), None)


def loaded(root: Path, name: str, home: Path) -> tuple[dict[str, int], str]:
    """The number of skills and of MCP servers Claude Code lists for the plugin once installed
    from the root's catalog, none when a command fails; with the last output."""
    plugin = f"{name}@{build.MARKETPLACE_NAME}"
    output = ""
    for args in (["marketplace", "add", str(root.resolve())], ["install", plugin]):
        code, output = smoke._run(["claude", "plugin", *args], home)
        if code != 0:
            return {}, output
    code, output = smoke._run(["claude", "plugin", "details", plugin], home)
    found = INVENTORY_RE.findall(output) if code == 0 else []
    return {kind: int(count) for kind, count in found}, output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="install a listed plugin, count what it loads")
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    records = store.load_store(Path(args.root))
    name = candidate(records)
    if name is None:
        print("no listed plugin has a skill in a subdirectory")
        return 0
    if shutil.which("claude") is None:
        print("the claude CLI is not on this machine", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="otelyssey-") as home:
        counts, output = loaded(Path(args.root), name, Path(home))
    expected = ["Skills"] + (["MCP servers"] if records[name]["mcp"] else [])
    missing = [kind for kind in expected if not counts.get(kind)]
    if missing:
        print(f"{name}: not loaded on Claude Code: {', '.join(missing)}\n{output}")
        return 1
    print(f"{name} on Claude Code: " + ", ".join(f"{k} ({counts[k]})" for k in expected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
