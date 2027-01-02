"""The store: one JSON record per admitted plugin under .store/, the only source of truth."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

CATEGORIES = ("instrumentation", "collector", "backend", "observability")
NAME_RE = re.compile(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\Z")
REPO_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/[A-Za-z0-9._-]+\Z")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")
URL_RE = re.compile(r"^https://[^\s()<>\[\]]+\Z")  # no whitespace, no markdown link character
# plain characters only, in a version, a segment of the path, a segment of the ref
PLAIN = r"[A-Za-z0-9._@+-]+"
PLAIN_RE = re.compile(rf"^{PLAIN}\Z")
PLAIN_PATH_RE = re.compile(rf"^{PLAIN}(?:/{PLAIN})*\Z")
PLAIN_RULE = "only letters, digits and . _ @ + -"
MCP_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\Z")
MCP_KEYS = {
    "stdio": {"type", "command", "args", "env", "cwd"},
    "streamable-http": {"type", "url", "headers"},
    "sse": {"type", "url", "headers"},
}
MCP_TYPES = tuple(MCP_KEYS)  # a tuple: `in` compares, where a dict would hash a list
# the schema's cwd: plugin-relative, or rooted at the plugin's root or data directory
MCP_CWD_RE = re.compile(r"^(?:\./|\$\{PLUGIN_ROOT\}(?:/|\Z)|\$\{PLUGIN_DATA\}(?:/|\Z))")
# OpenCode substitutes these in its configuration, where the page puts the servers: a
# plugin's value must not make it read the user's environment or files beyond ${VAR}'s
OPENCODE_SUBSTITUTION_RE = re.compile(r"\{(?:env|file):")
FIELDS = (
    "name",
    "description",
    "categories",
    "repository",
    "path",
    "ref",
    "sha",
    "version",
    "codex",
    "author",
    "license",
    "homepage",
    "keywords",
    "skills",
    "skill_list",
    "mcp",
    "hooks",
    "submitted_in",
    "admitted_at",
    "stats",
)
# codex: present only when Codex does not read the release's schema: the last release it reads,
# which its catalog pins, or null when the store never had one
# hooks: absent until the pipeline looked for them in the release, null when it has none
# skill_list: absent until the pipeline read them, at the admission or the night after
OPTIONAL = ("codex", "skill_list", "hooks")
# how many of each, and how long: past it, what runs by itself is too much to show
HOOK_LIMITS = {"locations": (100, 300), "events": (100, 64)}
# how many skills, and how long each of their texts
SKILLS = 100
SKILL_LIMITS = {"name": 64, "description": 300, "compatibility": 500}
# how long the plugin's own texts are, which no format bounds: derive.py keeps to it, so a long
# one never holds a release back
TEXT_LIMITS = {
    "description": 1000,
    "license": 100,
    "homepage": 500,
    "author.name": 100,
    "author.email": 254,
    "author.url": 500,
}
KEYWORDS, KEYWORD_LENGTH = 50, 64
# what cannot be cut without changing what is installed: refused past it
VERSION_LENGTH = 100
MCP_LENGTH = 20_000  # the servers as JSON
PIN = ("ref", "sha", "version")
STATS = ("stars", "forks", "watchers", "refreshed_at")


def cut(line: str, limit: int) -> str:
    """The line, cut at a word when it is longer than the limit."""
    if len(line) <= limit:
        return line
    # the character at the cut too: a word that ends right there stays whole
    return (line[:limit].rpartition(" ")[0] or line[: limit - 1]).rstrip(" ,;:.") + "…"


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _clean(value: str) -> bool:
    """No control character: a value that fits one key=value line and one page line."""
    return not any(ord(c) < 32 or c == "\x7f" for c in value)


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _string_map(value: object) -> bool:
    return isinstance(value, dict) and all(isinstance(v, str) for v in value.values())


MCP_VALUE_CHECKS = {"args": _strings, "env": _string_map, "headers": _string_map}


def mcp_server_shape_ok(server: object) -> bool:
    """A stdio, streamable-http or sse server of the Agent Plugins MCP schema: its type's keys
    only, its command or url a non-empty string, args a list of strings, env and headers
    objects of strings, cwd a string relative to the plugin's root or data directory."""
    if not isinstance(server, dict) or server.get("type") not in MCP_TYPES:
        return False
    kind = server["type"]
    target = "command" if kind == "stdio" else "url"
    return (
        not set(server) - MCP_KEYS[kind]
        and _is_text(server.get(target))
        and ("cwd" not in server or bool(MCP_CWD_RE.match(str(server["cwd"]))))
        and all(MCP_VALUE_CHECKS.get(k, lambda v: isinstance(v, str))(v) for k, v in server.items())
    )


def _mcp_strings(server: dict) -> list[str]:
    """Every string a server carries, its env and header names among them."""
    strings: list[str] = []
    for value in server.values():
        if isinstance(value, str):
            strings.append(value)
        elif isinstance(value, list):
            strings += value
        else:
            strings += [s for pair in value.items() for s in pair]
    return strings


def validate_mcp(mcp: object) -> list[str]:
    """The MCP servers' rules: the schema's shape, and strings that fit a JSON code block on
    the pages (no backtick, no control character) and that OpenCode does not substitute."""
    if not isinstance(mcp, dict):
        return ["mcp: not an object"]
    errors: list[str] = []
    if len(json.dumps(mcp, ensure_ascii=False)) > MCP_LENGTH:
        errors.append(f"mcp: the servers are longer than {MCP_LENGTH} characters")
    for name, server in mcp.items():
        if not MCP_NAME_RE.match(name):
            errors.append(f"mcp: server name {name!r} is not letters, digits, . _ -")
        elif not mcp_server_shape_ok(server):
            errors.append(f"mcp.{name}: not a stdio, streamable-http or sse server")
        else:
            strings = _mcp_strings(server)
            if any("`" in v or not _clean(v) for v in strings):
                errors.append(f"mcp.{name}: a backtick or a control character")
            if any(OPENCODE_SUBSTITUTION_RE.search(v) for v in strings):
                errors.append(f"mcp.{name}: {{env: or {{file:, which OpenCode would substitute")
    return errors


def validate_hooks(hooks: object) -> list[str]:
    """What the plugin's author wrote, kept as bounded lines that fit a code span; a location is
    a path inside the plugin, which the page links."""
    if hooks is None:
        return []
    if not isinstance(hooks, dict) or set(hooks) != set(HOOK_LIMITS):
        return [f"hooks: null, or exactly {', '.join(HOOK_LIMITS)}"]
    errors: list[str] = []
    for field, (count, length) in HOOK_LIMITS.items():
        values = hooks[field]
        if not _strings(values) or len(set(values)) != len(values):
            errors.append(f"hooks.{field}: not a list of distinct strings")
        elif len(values) > count:
            errors.append(f"hooks.{field}: more than {count}")
        elif any(
            not v or len(v) > length or set(v) & set("`<>&") or not v.isprintable() for v in values
        ):
            errors.append(
                f"hooks.{field}: one is empty, longer than {length} characters, or carries a "
                "backtick, <, >, & or a character that does not print"
            )
        elif field == "locations" and (
            not values or any(v.startswith("/") or ".." in v.split("/") for v in values)
        ):
            errors.append("hooks.locations: not paths inside the plugin")
    return errors


def validate_skill_list(skills: object) -> list[str]:
    """What the skills' author wrote, kept as bounded lines; a name fits a code span."""
    if not isinstance(skills, list) or len(skills) > SKILLS:
        return [f"skill_list: not a list of at most {SKILLS}"]
    errors: list[str] = []
    names: set[str] = set()
    for skill in skills:
        if (
            not isinstance(skill, dict)
            or set(skill) | {"compatibility"} != set(SKILL_LIMITS)
            or not all(isinstance(value, str) for value in skill.values())
        ):
            errors.append("skill_list: one is not a name, a description and a compatibility, texts")
            continue
        if skill["name"] in names or "`" in skill["name"]:
            errors.append("skill_list: a name is there twice, or carries a backtick")
        names.add(skill["name"])
        for key, value in skill.items():
            if len(value) > SKILL_LIMITS[key] or not value.isprintable():
                errors.append(
                    f"skill_list.{key}: one is longer than {SKILL_LIMITS[key]} characters, or "
                    "carries one that does not print"
                )
            elif not value and key != "description":
                errors.append(f"skill_list.{key}: one is empty")
    return errors


def _pin_errors(pin: dict, prefix: str = "") -> list[str]:
    """ref, sha and version stand in code spans on the pages: plain characters."""
    errors: list[str] = []
    if not isinstance(pin["ref"], str) or not PLAIN_PATH_RE.match(pin["ref"]):
        errors.append(
            f"{prefix}ref: the release tag or the default branch, {PLAIN_RULE}, between slashes"
        )
    if not isinstance(pin["sha"], str) or not SHA_RE.match(pin["sha"]):
        errors.append(f"{prefix}sha: not a 40-hex commit")
    if not isinstance(pin["version"], str) or not PLAIN_RE.match(pin["version"]):
        errors.append(f"{prefix}version: {PLAIN_RULE}")
    elif len(pin["version"]) > VERSION_LENGTH:
        errors.append(f"{prefix}version: longer than {VERSION_LENGTH} characters")
    return errors


def validate_record(record: dict) -> list[str]:
    """Every rule the record breaks, one line each, empty when it is valid."""
    errors = [f"{field}: missing" for field in FIELDS if field not in (*record, *OPTIONAL)]
    unknown = sorted(set(record) - set(FIELDS))
    if unknown:
        errors.append(f"unknown fields: {', '.join(unknown)}")
    if errors:
        return errors
    if not isinstance(record["name"], str) or not NAME_RE.match(record["name"]):
        errors.append("name: not an Agent Plugins name (lowercase, digits, . and -)")
    if not isinstance(record["description"], str) or not record["description"].strip():
        errors.append("description: empty")
    categories = record["categories"]
    if (
        not isinstance(categories, list)
        or not categories
        or any(c not in CATEGORIES for c in categories)
        or len(set(categories)) != len(categories)
    ):
        errors.append(
            f"categories: a non-empty list of distinct values among {', '.join(CATEGORIES)}"
        )
    if not isinstance(record["repository"], str) or not REPO_RE.match(record["repository"]):
        errors.append("repository: not owner/repo")
    path = record["path"]
    if not isinstance(path, str) or ".." in path or (path and not PLAIN_PATH_RE.match(path)):
        errors.append(f"path: a relative directory inside the repository, {PLAIN_RULE}")
    errors += _pin_errors(record)
    codex = record.get("codex")
    if codex is not None:
        if isinstance(codex, dict) and set(codex) == set(PIN):
            errors += _pin_errors(codex, "codex.")
        else:
            errors.append(f"codex: null, or exactly {', '.join(PIN)}")
    author = record["author"]
    if not isinstance(author, dict) or not _is_text(author.get("name")):
        errors.append("author: needs a name")
    elif set(author) - {"name", "email", "url"}:
        errors.append("author: only name, email, url")
    else:
        url, email = author.get("url"), author.get("email")
        if "url" in author and (not isinstance(url, str) or not URL_RE.match(url)):
            errors.append("author.url: not an https URL without spaces or ()<>[]")
        if "email" in author and (not _is_text(email) or any(c.isspace() for c in email)):
            errors.append("author.email: empty or carries whitespace")
    if not _is_text(record["license"]):
        errors.append("license: empty")
    if not isinstance(record["homepage"], str) or (
        record["homepage"] and not URL_RE.match(record["homepage"])
    ):
        errors.append("homepage: not an https URL without spaces or ()<>[] (empty allowed)")
    keywords = record["keywords"]
    if not isinstance(keywords, list) or not all(isinstance(k, str) for k in keywords):
        errors.append("keywords: not a list of strings")
    elif any("`" in k for k in keywords):
        errors.append("keywords: a keyword carries a backtick")
    elif len(keywords) > KEYWORDS or any(len(k) > KEYWORD_LENGTH for k in keywords):
        errors.append(f"keywords: more than {KEYWORDS}, or one is over {KEYWORD_LENGTH} characters")
    if not isinstance(record["skills"], bool):
        errors.append("skills: not a boolean")
    errors += validate_skill_list(record.get("skill_list", []))
    errors += validate_mcp(record["mcp"])
    errors += validate_hooks(record.get("hooks"))
    if not isinstance(record["submitted_in"], int) or record["submitted_in"] <= 0:
        errors.append("submitted_in: not an issue number")
    if not isinstance(record["admitted_at"], str) or not DATE_RE.match(record["admitted_at"]):
        errors.append("admitted_at: not YYYY-MM-DD")
    stats = record["stats"]
    if not isinstance(stats, dict) or set(stats) != set(STATS):
        errors.append(f"stats: exactly {', '.join(STATS)}")
    else:
        for key in ("stars", "forks", "watchers"):
            if not isinstance(stats[key], int) or stats[key] < 0:
                errors.append(f"stats.{key}: not a count")
        if not isinstance(stats["refreshed_at"], str) or not STAMP_RE.match(stats["refreshed_at"]):
            errors.append("stats.refreshed_at: not an RFC3339 UTC stamp")
    texts = [(f, record[f]) for f in ("name", "description", "license")]
    texts.append(("homepage", record["homepage"]))
    if isinstance(keywords, list):
        texts.append(("keywords", "".join(k for k in keywords if isinstance(k, str))))
    if isinstance(author, dict):
        texts += [(f"author.{k}", v) for k, v in author.items() if k in ("name", "email", "url")]
    for field, value in texts:
        if isinstance(value, str) and not _clean(value):
            errors.append(f"{field}: control character")
        if isinstance(value, str) and len(value) > TEXT_LIMITS.get(field, len(value)):
            errors.append(f"{field}: longer than {TEXT_LIMITS[field]} characters")
    return errors


def canonical(record: dict) -> str:
    """The one serialization the store carries: field order fixed, 2-space indent, final newline."""
    ordered = {field: record[field] for field in FIELDS if field in record}
    if ordered.get("codex"):
        ordered["codex"] = {key: record["codex"][key] for key in PIN}
    if ordered.get("skill_list"):
        ordered["skill_list"] = [
            {key: skill[key] for key in SKILL_LIMITS if key in skill}
            for skill in record["skill_list"]
        ]
    if ordered.get("hooks"):
        ordered["hooks"] = {key: record["hooks"][key] for key in HOOK_LIMITS}
    ordered["stats"] = {key: record["stats"][key] for key in STATS}
    return json.dumps(ordered, indent=2, ensure_ascii=False) + "\n"


def write_record(root: Path, record: dict) -> Path:
    errors = validate_record(record)
    if errors:
        raise ValueError("; ".join(errors))
    directory = root / ".store"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{record['name']}.json"
    # a write that fails leaves the record as it was, and nothing beside it
    temporary = path.with_suffix(".tmp")
    try:
        temporary.write_bytes(canonical(record).encode("utf-8"))
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def load_store(root: Path) -> dict[str, dict]:
    """Every record, keyed and sorted by name. A file whose name and record disagree raises."""
    records: dict[str, dict] = {}
    for path in sorted((root / ".store").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if path.stem != record.get("name"):
            raise ValueError(f"{path.name}: file name and record name differ")
        records[record["name"]] = record
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="check, or rewrite in canonical form, the store")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="validate every record")
    mode.add_argument("--write", action="store_true", help="validate, then rewrite canonically")
    parser.add_argument("--root", default=".", help="the repository root")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not (root / ".store").is_dir():
        print(f"{root / '.store'}: no such directory", file=sys.stderr)
        return 2
    paths = sorted((root / ".store").glob("*.json"))
    failures = 0
    for path in paths:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            print(f"{path.name}: not JSON ({error})", file=sys.stderr)
            failures += 1
            continue
        errors = validate_record(record)
        if not errors and path.stem != record["name"]:
            errors.append("file name and record name differ")
        for error in errors:
            print(f"{path.name}: {error}", file=sys.stderr)
        if errors:
            failures += 1
        elif args.write and path.read_text(encoding="utf-8") != canonical(record):
            write_record(root, record)
            print(f"{path.name}: rewritten in canonical form")
    print(f"{len(paths)} record(s), {failures} failing")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
