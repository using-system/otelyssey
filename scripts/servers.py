"""The MCP servers a host loads from another file of the plugin than `mcp.json`, for the review.

The files are the ones the hosts document (read on 2027-01-02) for a plugin whose root
`plugin.json` is an Agent Plugins one:

- `.mcp.json`, and the `mcpServers` of `.claude-plugin/plugin.json`, a path, an inline map or an
  array of them: Claude Code, https://code.claude.com/docs/en/plugins/manifest-reference
- the `mcpServers` of `.cursor-plugin/plugin.json`, the same way: Grok Build,
  https://docs.grok.com/build/agents-window/reference/plugins (`.grok-plugin/plugin.json` too: no
  documentation names it, a listed plugin ships one)
- the `mcpServers` of `.codex-plugin/plugin.json`: Codex's compatibility manifest,
  https://developers.openai.com/plugins/build/plugins, which OpenClaw and Mistral Vibe read too
- the `mcp-servers` of an agent in `com.github.copilot/agents/`: Copilot CLI,
  https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference

Copilot CLI's other files (`.github/mcp.json`, `.plugin/plugin.json`) are for the plugins without
such a manifest. The plugin's author controls every file: a symbolic link is an error, and a path
is looked up entry by entry from the plugin's root, so nothing outside the plugin is read.
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath

MANIFESTS = tuple(f".{host}-plugin/plugin.json" for host in ("claude", "codex", "cursor", "grok"))
AGENTS = "com.github.copilot/agents"
SIZE = 256 * 1024
COUNT = 50  # above it, the comment is not something a review reads
NAME = 100
ROOT_RE = re.compile(r"^\$\{(?:CLAUDE_|CURSOR_)?PLUGIN_ROOT\}/")
HOST_VARIABLE_RE = re.compile(r"\$\{(?:CLAUDE|CURSOR)_(PLUGIN_(?:ROOT|DATA))\}")
AGENT_SERVERS_RE = re.compile(r"^[\"']?mcp-servers[\"']?[ \t]*:", re.MULTILINE)


def one_span(value: str) -> str:
    """A name that fits a code span on one line of the intake's comment."""
    line = "".join(c if c.isprintable() else "?" for c in " ".join(value.split()))
    return line.replace("`", "'")[:NAME] or "?"


def _comparable(server: object) -> object:
    """The server without what a host only spells differently: its type (`http` is
    `streamable-http`, a command needs none) and the prefix of the plugin's directories."""
    if not isinstance(server, dict):
        return server
    entry = {k: v for k, v in server.items() if k != "type"}
    return json.loads(HOST_VARIABLE_RE.sub(r"${\1}", json.dumps(entry)))


class _Reader:
    def __init__(self, root: Path, portable: dict) -> None:
        self.root = root
        self.portable = [_comparable(server) for server in portable.values()]
        self.found: list[dict[str, str]] = []
        self.errors: list[str] = []
        self.seen: set[Path] = set()

    def name(self, file: Path) -> str:
        return one_span(file.relative_to(self.root).as_posix())

    def entries(self, path: str) -> list[Path]:
        """What stands at a path of the plugin, whatever the case: a Mac opens .MCP.json as
        .mcp.json. A `..` is the name of no entry."""
        found = [self.root]
        for part in PurePosixPath(ROOT_RE.sub("", path)).parts:
            found = [
                entry
                for directory in found
                if directory.is_dir()
                for entry in sorted(directory.iterdir())
                if entry.name.casefold() == part.casefold()
            ]
            for link in [entry for entry in found if entry.is_symlink()]:
                self.errors.append(f"{self.name(link)}: a symbolic link, not a file")
                found.remove(link)
        return found

    def document(self, file: Path) -> object:
        """The file's JSON, None when it has none to give or was read already."""
        if file in self.seen:
            return None
        self.seen.add(file)
        if file.stat().st_size > SIZE:
            self.errors.append(f"{self.name(file)}: larger than {SIZE // 1024} KB")
            return None
        try:
            return json.loads(file.read_text(encoding="utf-8-sig"))
        except (ValueError, RecursionError):
            self.errors.append(f"{self.name(file)}: not JSON")
            return None

    def add(self, file: Path, name: str, server: object) -> None:
        if _comparable(server) not in self.portable:
            self.found.append({"name": one_span(name), "file": self.name(file)})

    def server_file(self, file: Path) -> None:
        """A file of servers, under `mcpServers` or as the map itself."""
        if file.parent == self.root and file.name.casefold() == "mcp.json":
            return  # the portable one, which the validation reads
        document = self.document(file)
        if document is None:
            return
        named = document.get("mcpServers", document) if isinstance(document, dict) else None
        if not isinstance(named, dict):
            self.errors.append(f"{self.name(file)}: mcpServers is not an object")
            return
        for name, server in named.items():
            if name != "$schema":
                self.add(file, name, server)

    def declaration(self, manifest: Path, value: object) -> None:
        """A manifest's `mcpServers`. What it names and is not a JSON file of the plugin (a
        bundle, a url, a missing file) is for the review to look at, under that name."""
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, dict):
                for name, server in item.items():
                    self.add(manifest, name, server)
            elif item:
                path = str(item)
                files = [f for f in self.entries(path) if f.is_file()]
                if files and path.casefold().endswith(".json"):
                    for file in files:
                        self.server_file(file)
                else:
                    self.add(manifest, path, path)

    def agents(self) -> None:
        for directory in self.entries(AGENTS):
            for file in sorted(directory.rglob("*")):
                if file.is_symlink():
                    self.errors.append(f"{self.name(file)}: a symbolic link, not a file")
                elif file.name.casefold().endswith(".md") and file.is_file():
                    with open(file, "rb") as stream:
                        text = stream.read(SIZE).decode("utf-8-sig", "replace")
                    start, *front = text.replace("\r\n", "\n").split("\n---", 1)[0].split("\n", 1)
                    if start.rstrip() == "---" and front and AGENT_SERVERS_RE.search(front[0]):
                        self.add(file, "mcp-servers", "mcp-servers")


def read(plugin_dir: Path, portable: dict) -> tuple[list[dict[str, str]], list[str]]:
    """The name and the file of each server that is not one of `mcp.json`'s, and what makes a
    file impossible to show to the review."""
    reader = _Reader(plugin_dir, portable)
    for file in reader.entries(".mcp.json"):
        if file.is_file():
            reader.server_file(file)
    for path in MANIFESTS:
        for manifest in reader.entries(path):
            document = reader.document(manifest) if manifest.is_file() else None
            if isinstance(document, dict):
                reader.declaration(manifest, document.get("mcpServers"))
    reader.agents()
    if len(reader.found) > COUNT:
        reader.errors.append(f"more than {COUNT} MCP servers outside mcp.json")
    return reader.found, list(dict.fromkeys(reader.errors))
