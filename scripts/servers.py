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
- the `mcp` tools of a skill's `agents/openai.yaml`: Codex,
  https://developers.openai.com/codex/skills

The last two are YAML, which is not parsed here: a file whose text may declare a server is named,
without the server, for the review to read.

Copilot CLI's other files (`.github/mcp.json`, `.plugin/plugin.json`) are for the plugins without
such a manifest. The plugin's author controls every file: a path is looked up entry by entry from
the plugin's root, a symbolic link is followed inside the plugin only, and a path the comment
cannot show as it is stops the submission.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path, PurePosixPath

MANIFESTS = tuple(f".{host}-plugin/plugin.json" for host in ("claude", "codex", "cursor", "grok"))
AGENTS = "com.github.copilot/agents"
SKILL_TOOLS = "agents/openai.yaml"
SIZE = 256 * 1024
COUNT = 50  # above it, the comment is not something a review reads
NAME = 100
ROOT_RE = re.compile(r"^\$\{(?:CLAUDE_|CURSOR_)?PLUGIN_ROOT\}/")
HOST_VARIABLE_RE = re.compile(r"\$\{(?:CLAUDE|CURSOR)_(PLUGIN_(?:ROOT|DATA))\}")
# in the text of a YAML file, loose on purpose: one named for nothing costs the review one read,
# and an escape, or a quoted value cut at a line's end, can spell the word another way
AGENT_RE = re.compile(r"mcp-servers|\\[xuU\r\n]", re.IGNORECASE)  # the key Copilot reads
TOOLS_RE = re.compile(r"mcp|\\[xuU\r\n\x85\u2028\u2029]", re.IGNORECASE)  # a skill's tool's type


def one_span(value: str) -> str:
    """A name that fits a code span on one line of the intake's comment."""
    line = "".join(c if c.isprintable() else "?" for c in " ".join(value.split()))
    return re.sub("[<>]", "?", line.replace("`", "'"))[:NAME] or "?"


def _comparable(server: object) -> str:
    """The server without what a host only spells differently: its type (`http` is
    `streamable-http`, a command needs none) and the prefix of the plugin's directories. Empty,
    like no server, for a value nested too deep to be one."""
    if isinstance(server, dict):
        server = {k: v for k, v in server.items() if k != "type"}
    try:
        return HOST_VARIABLE_RE.sub(r"${\1}", json.dumps(server, sort_keys=True))
    except RecursionError:
        return ""


def _may_have_tools(skill: Path) -> bool:
    """Whether a file stands where Codex reads a skill's tools, a linked skill's included: the
    names are listed, nothing is opened. One that cannot be listed may have it."""
    try:
        return os.path.isdir(skill) and any(
            file.name.casefold() == "openai.yaml"
            for directory in skill.iterdir()
            if directory.name.casefold() == "agents" and directory.is_dir()
            for file in directory.iterdir()
        )
    except OSError:
        return True


class _Reader:
    def __init__(self, root: Path, portable: dict) -> None:
        self.root = Path(os.path.realpath(root))
        self.portable = {_comparable(server) for server in portable.values()}
        self.found: dict[tuple[str, str], None] = {}  # a name and a file, once, in order
        self.errors: list[str] = []
        self.seen: set[tuple[str, Path]] = set()  # a file is read once in each role

    def name(self, file: Path) -> str:
        return one_span(file.relative_to(self.root).as_posix())

    def inside(self, entry: Path) -> Path | None:
        """The entry, or what a link leads to in the plugin, which a host reads there."""
        target = Path(os.path.realpath(entry))
        if target.is_relative_to(self.root) and target.exists():
            return target
        self.errors.append(
            f"{self.name(entry)}: a symbolic link that leads to no file of the plugin"
        )
        return None

    def entries(self, path: str, start: Path | None = None) -> list[Path]:
        """What stands at a path of the plugin, whatever the case: a Mac opens .MCP.json as
        .mcp.json. A `..` is the name of no entry."""
        found = [start or self.root]
        for part in PurePosixPath(ROOT_RE.sub("", path)).parts:
            named = [
                entry
                for directory in found
                if directory.is_dir()
                for entry in sorted(directory.iterdir())
                if entry.name.casefold() == part.casefold()
            ]
            found = [target for entry in named if (target := self.inside(entry))]
        return found

    def text(self, role: str, file: Path) -> str | None:
        """The file's text, None when it is too large or was read already in that role."""
        if (role, file) in self.seen:
            return None
        self.seen.add((role, file))
        if file.stat().st_size > SIZE:
            self.errors.append(f"{self.name(file)}: larger than {SIZE // 1024} KB")
            return None
        return file.read_text(encoding="utf-8-sig", errors="replace")

    def document(self, role: str, file: Path) -> object:
        text = self.text(role, file)
        try:
            return None if text is None else json.loads(text)
        except (ValueError, RecursionError):
            self.errors.append(f"{self.name(file)}: not JSON")
            return None

    def add(self, file: Path, name: str, server: object) -> None:
        if _comparable(server) not in self.portable:
            self.show(file, one_span(name))

    def show(self, file: Path, name: str = "") -> None:
        """A server and its file, or a file alone: under its exact path, or not at all."""
        path = file.relative_to(self.root).as_posix()
        if not path.isascii() or path != one_span(path):
            self.errors.append(f"{self.name(file)}: a path the review cannot be shown as it is")
        else:
            self.found[name, path] = None

    def server_file(self, file: Path) -> None:
        """A file of servers, under `mcpServers` or as the map itself."""
        if file.parent == self.root and file.name == "mcp.json":
            return  # the portable one, which the validation reads
        document = self.document("servers", file)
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
        items = value if isinstance(value, list) else [value]
        if len(items) > COUNT:
            self.errors.append(f"{self.name(manifest)}: more than {COUNT} mcpServers entries")
            return
        for item in items:
            if isinstance(item, dict):
                for name, server in item.items():
                    self.add(manifest, name, server)
            elif item:
                path = item if isinstance(item, str) else "mcpServers"
                files = [f for f in self.entries(path) if f.is_file()]
                if files and path.casefold().endswith(".json"):
                    for file in files:
                        self.server_file(file)
                else:
                    self.add(manifest, path, path)

    def scoped(self) -> None:
        """The files that may give a server to one agent or one skill."""
        self.search(AGENT_RE, self.entries(AGENTS))
        # a skill, or all of them, linked out of the plugin is no error of this reading, unless
        # a file it reads stands there
        for directory in sorted(self.root.iterdir()):
            named = directory.name.casefold() == "skills" and os.path.isdir(directory)
            for skill in filter(_may_have_tools, sorted(directory.iterdir()) if named else ()):
                if target := self.inside(skill):
                    self.search(TOOLS_RE, self.entries(SKILL_TOOLS, target))

    def search(self, pattern: re.Pattern[str], pending: list[Path]) -> None:
        for file in pending:  # grows while it is read: a directory adds what it holds
            if not file.is_dir():
                text = self.text(pattern.pattern, file)
                if text is not None and pattern.search(text):
                    self.show(file)
            elif (pattern.pattern, file) not in self.seen:
                self.seen.add((pattern.pattern, file))
                pending += filter(None, map(self.inside, sorted(file.iterdir())))


def read(plugin_dir: Path, portable: dict) -> tuple[list[dict[str, str]], list[str]]:
    """The name and the file of each server that is not one of `mcp.json`'s, the name empty for a
    file that may declare one, and what makes a file impossible to show to the review."""
    reader = _Reader(plugin_dir, portable)
    for file in (*reader.entries(".mcp.json"), *reader.entries("mcp.json")):
        if file.is_file():
            reader.server_file(file)
    for path in MANIFESTS:
        for manifest in reader.entries(path):
            document = reader.document("manifest", manifest) if manifest.is_file() else None
            if isinstance(document, dict):
                reader.declaration(manifest, document.get("mcpServers"))
    reader.scoped()
    if len(reader.found) > COUNT:
        reader.errors.append(f"more than {COUNT} MCP servers outside mcp.json")
    found = [{"name": name, "file": file} for name, file in reader.found]
    return found, list(dict.fromkeys(reader.errors))
