"""Where a plugin declares what a host starts by itself, read as text and never run.

In doubt a file counts: the pages link it and the review reads it.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path

from scripts import servers, store

SIZE = 256 * 1024  # what is read of a file
TEXT = (".md", ".mdc", ".markdown", ".txt")  # a skill, a command, an agent: read wherever it is
# all matched on casefolded paths: a Mac opens Hooks.json as hooks.json
_SPACE = r"[a-z0-9-]+(?:\.[a-z0-9-]+)+"  # a reverse-domain extension directory
# a location by being there
FILE_RE = re.compile(
    rf"(?:{_SPACE}/)?(?:hooks/[^/]+|hooks|lsp)\.json|{_SPACE}/(?:hooks\.toml|extensions/.+)|"
    r"\.apm/hooks/[^/]+\.json|hooks/[^/]+/hook\.md|settings\.json|monitors/monitors\.json|"
    r"\.lsp\.json|\.github/lsp\.json|lsp-config/servers\.json|"
    # another host's own plugin format: its code runs in the host, its dependencies come along
    r"openclaw\.plugin\.json|plugin\.ya?ml|apm\.yml"
)
MANIFEST_RE = re.compile(r"(?:(?:\.(?:[a-z0-9-]+-)?|\.github/)plugin/)?plugin\.json|package\.json")
# the word as a key with a value, or a letter written as an escape: nobody does without a reason
MANIFEST_KEY_RE = re.compile(
    rb'"(?:hooks|monitors|lspServers|openclaw|content)"\s*:(?!\s*(?:\{\s*\}|\[\s*\]|null|""))'
    rb"|\\u00[4-7]|\0",
    re.IGNORECASE,
)
# a directory a host looks for one of them in, a location when it is a link; skills, commands
# and agents are not here: a Markdown file is read wherever it is
PARENT_RE = re.compile(
    rf"(?:{_SPACE}/)?(?:hooks|extensions)|hooks/[^/]+|{_SPACE}|\.apm(?:/hooks)?|monitors|"
    r"lsp-config|\.(?:[a-z0-9-]+-)?plugin|\.github(?:/plugin)?"
)
FRONT_RE = re.compile(rb"[\s\xef\xbb\xbf]*---(.*?)(?:\n---[ \t]*(?:\n|\Z)|\Z)", re.DOTALL)
# the key, or a spelling of YAML that can hide it
FRONT_HOOKS_RE = re.compile(
    rb"""(?<![\w-])hooks["']?\s*:|(?:^|[{,])[ \t]{0,99}(?:\?\s|\*[^\s*]{1,99}\s+:)|"""
    rb"""\\(?:[xuU]|\s)[^"':]{0,99}["']\s*:""",
    re.MULTILINE,
)
# not the text the user's host reads: an LFS pointer, UTF-16
OTHER_TEXT = (b"version https://git-lfs", b"\xff\xfe", b"\xfe\xff")
EVENT_RE = re.compile(rb"""^[ \t]+["']?([A-Z][A-Za-z]+)["']?[ \t]*:""", re.MULTILINE)


def _events(raw: bytes) -> set[str]:
    """The events of a hook file or of a manifest: the keys of its `hooks` objects whose value
    is a list."""
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        return set()
    events: set[str] = set()
    holders = [document]
    while holders:
        holder = holders.pop()
        if isinstance(holder, dict):
            inner = holder.get("hooks")
            if isinstance(inner, dict):
                events |= {k for k, v in inner.items() if v and isinstance(v, list)}
            holders += [v for v in holder.values() if isinstance(v, dict)]
    return events


def _entries(root: Path) -> Iterator[tuple[str, str]]:
    """Every file, link and submodule of the plugin (an empty directory: git keeps no other)."""
    for base, dirs, files in os.walk(root):
        inside = os.path.relpath(base, root).replace(os.sep, "/")
        if not dirs and not files:
            yield inside, "submodule"
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in (*dirs, *sorted(files)):
            full = os.path.join(base, name)
            path = name if inside == "." else f"{inside}/{name}"
            if os.path.islink(full):
                yield path, "link"
            elif name in files:
                yield path, "file"


def _declared(file: Path, name: str) -> set[str] | None:
    """The events of the file, were it at this path of the plugin; None when it declares
    nothing."""
    key = name.casefold()
    place, manifest = FILE_RE.fullmatch(key), MANIFEST_RE.fullmatch(key)
    if not (place or manifest or key.endswith(TEXT)):
        return None
    with open(file, "rb") as opened:
        raw = opened.read(SIZE + 1)
    unread = raw.startswith(OTHER_TEXT)
    if place or manifest:
        counts = place or unread or len(raw) > SIZE or MANIFEST_KEY_RE.search(raw)
        return _events(raw) if counts else None
    front = FRONT_RE.match(raw.replace(b"\r", b"\n"))
    if front and (front.end() > SIZE or FRONT_HOOKS_RE.search(front[1])):
        return {event.decode() for event in EVENT_RE.findall(front[1])}
    return set() if unread else None


def _linked(checkout: Path, plugin_dir: Path, name: str) -> set[str] | None:
    """What a link brings at its own path of the plugin; None when nothing. A directory of the
    plugin is read where it is, one elsewhere in the repository here, as a host would; what
    cannot be read, out of the repository or behind a second link, counts."""
    target = Path(os.path.realpath(plugin_dir / name))
    if not target.is_relative_to(checkout) or not os.path.exists(target):
        return set()
    if os.path.isfile(target):
        return _declared(target, name)
    if PARENT_RE.fullmatch(name.casefold()) or FILE_RE.fullmatch(name.casefold()):
        return set()
    if target.is_relative_to(plugin_dir):
        return None
    found = [
        _declared(target / inside, f"{name}/{inside}") if kind == "file" else set()
        for inside, kind in _entries(target)
    ]
    declared = [events for events in found if events is not None]
    return set().union(*declared) if declared else None


def read(checkout: Path, path: str) -> tuple[dict | None, list[str]]:
    """The record's `hooks` field of the plugin at this path of the checkout, None when nothing
    was found; and what makes it impossible to show."""
    checkout = plugin_dir = Path(os.path.realpath(checkout))
    for part in [p for p in path.split("/") if p]:
        plugin_dir = plugin_dir / part
        if plugin_dir.is_symlink():
            return None, [f"path {path!r}: goes through a symbolic link"]
    found: dict[str, set[str]] = {}
    for name, kind in _entries(plugin_dir):
        if kind == "file":
            events = _declared(plugin_dir / name, name)
        else:
            events = _linked(checkout, plugin_dir, name) if kind == "link" else set()
        if events is not None:
            # an extension is a program of many files: its directory is the location
            extension = re.match(rf"{_SPACE}/extensions(?=/)", name, re.IGNORECASE)
            found.setdefault(extension[0] if extension else name, set()).update(events)
    if not found:
        return None, []
    length = store.HOOK_LIMITS["events"][1]
    names = [servers.one_span(event).replace("&", "?") for some in found.values() for event in some]
    events = {name[:length] for name in names}
    field = {"locations": sorted(found), "events": sorted(events)}
    return field, store.validate_hooks(field)
