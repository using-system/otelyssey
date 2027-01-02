"""Validate a plugin at a commit: the manifest against its Agent Plugins schema, the layout."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from scripts import gitrepo, store

SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
SCHEMA_1_1_URL = "https://agent-plugins.org/schemas/1.1.0/plugin.schema.json"
# The 1.0.0 schema as published on 2026-09-19: $schema and name required, no other root key
# (additionalProperties false), name's pattern, the optional string fields, author's three
# string sub-fields, keywords a list of strings, extensions an object of objects.
ROOT_KEYS = {
    "$schema",
    "name",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}
# 1.1.0, as published on 2027-01-02, adds three strings and nothing else to the manifest
STRINGS_1_1 = ("displayName", "privacyPolicyUrl", "termsOfServiceUrl")
SCHEMA_KEYS = {SCHEMA_URL: ROOT_KEYS, SCHEMA_1_1_URL: ROOT_KEYS | set(STRINGS_1_1)}
# Codex refuses a manifest of these (verified on 0.155.1 and 0.180.0, openai/codex#68670)
CODEX_UNREAD = (SCHEMA_1_1_URL,)
OPTIONAL_STRINGS = ("version", "description", "homepage", "repository", "license", *STRINGS_1_1)
AUTHOR_KEYS = {"name", "email", "url"}
KNOWN_ENTRIES = {
    "plugin.json",
    "skills",
    "mcp.json",
    "assets",
    "README.md",
    "LICENSE",
    "CHANGELOG.md",
}
NAMESPACE_RE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$")  # a reverse-domain extension directory


def codex_reads(manifest: dict) -> bool:
    """Whether Codex reads the schema the manifest declares."""
    return manifest.get("$schema") not in CODEX_UNREAD


def check_manifest(
    plugin_dir: Path, expected_name: str, expected_version: str
) -> tuple[dict, list[str]]:
    """The manifest read and every error.

    An empty expected_name or expected_version skips that match; the manifest must still carry
    both, they are the name and the version the record takes.
    """
    errors: list[str] = []
    manifest_path = plugin_dir / "plugin.json"
    if not manifest_path.is_file():
        if (plugin_dir / ".claude-plugin" / "plugin.json").is_file():
            errors.append(
                "plugin.json: missing at the plugin's root; .claude-plugin/plugin.json is the "
                "pre-standard layout, the Agent Plugins format puts plugin.json at the root"
            )
        else:
            errors.append("plugin.json: missing at the plugin's root")
        return {}, errors
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as error:
        return {}, [f"plugin.json: not JSON ({error})"]
    if not isinstance(manifest, dict):
        return {}, ["plugin.json: not an object"]
    schema = manifest.get("$schema")
    known = isinstance(schema, str) and schema in SCHEMA_KEYS
    unknown = sorted(
        set(manifest) - (SCHEMA_KEYS[schema] if known else set().union(*SCHEMA_KEYS.values()))
    )
    if unknown:
        errors.append(f"plugin.json: unknown keys {', '.join(unknown)} (schema)")
    if not known:
        errors.append(f"plugin.json: $schema must be {' or '.join(SCHEMA_KEYS)} (schema)")
    name = manifest.get("name")
    if not isinstance(name, str) or not 1 <= len(name) <= 64 or not store.NAME_RE.match(name):
        errors.append("plugin.json: name does not match the Agent Plugins pattern (schema)")
    for field in OPTIONAL_STRINGS:
        if field in manifest and not isinstance(manifest[field], str):
            errors.append(f"plugin.json: {field} must be a string (schema)")
    author = manifest.get("author")
    if author is not None and (
        not isinstance(author, dict)
        or set(author) - AUTHOR_KEYS
        or not all(isinstance(v, str) for v in author.values())
    ):
        errors.append("plugin.json: author is an object of name, email, url strings (schema)")
    keywords = manifest.get("keywords")
    if keywords is not None and (
        not isinstance(keywords, list) or not all(isinstance(k, str) for k in keywords)
    ):
        errors.append("plugin.json: keywords must be a list of strings (schema)")
    extensions = manifest.get("extensions")
    if extensions is not None and (
        not isinstance(extensions, dict)
        or not all(isinstance(v, dict) for v in extensions.values())
    ):
        errors.append("plugin.json: extensions is an object whose values are objects (schema)")
    if expected_name and isinstance(name, str) and name != expected_name:
        errors.append(f"plugin.json: name is {name!r}, the submission says {expected_name!r}")
    version = manifest.get("version")
    if isinstance(version, str) and version and not store.PLAIN_RE.match(version):
        # the version stands in backticks on the line the review rules on
        errors.append(f"plugin.json: version: {store.PLAIN_RULE}")
    if not expected_version:
        if not version:
            errors.append("plugin.json: version missing")
    elif version != expected_version:
        errors.append(
            f"plugin.json: version is {version!r}, the submission says {expected_version!r}"
        )
    return manifest, errors


def check_layout(plugin_dir: Path) -> list[str]:
    """Notes: the directories the format does not define, and a `skills/` entry without
    SKILL.md, which is not a skill and which a client skips rather than refuses the plugin for.

    Known: plugin.json, skills/, mcp.json, assets/, README, LICENSE, CHANGELOG, dotfiles, and a
    reverse-domain directory (an extension namespace, `com.example.tool`). A plain file next
    to plugin.json is never a note: the format tolerates any file, and a plugin at its
    repository's root sits next to all of the repository's files.
    """
    notes: list[str] = []
    # a name is the contributor's and goes into a comment the pipeline signs: quoted through
    # repr(), a control character in it is escaped and the note stays on one line
    for entry in sorted(plugin_dir.iterdir()):
        if entry.name == ".claude-plugin":
            notes.append(".claude-plugin: pre-standard layout carried next to plugin.json")
        elif not entry.is_dir() or entry.name.startswith(".") or entry.name in KNOWN_ENTRIES:
            continue
        elif NAMESPACE_RE.match(entry.name):
            continue
        else:
            notes.append(f"{entry.name!r}: not an entry the Agent Plugins format defines")
    skills = plugin_dir / "skills"
    if skills.is_dir():
        for skill in sorted(skills.iterdir()):
            if skill.is_dir() and not (skill / "SKILL.md").is_file():
                notes.append(f"skills/{skill.name!r}: not a skill, no SKILL.md")
    return notes


def check_case_collisions(paths: list[str], prefix: str = "") -> list[str]:
    """Refuse two paths that differ only by case (e.g. `hooks/Run.sh` and `hooks/run.sh`,
    or `skills/` and `Skills/`): some systems open both as one file.

    When `prefix` is given (the plugin's own directory in its repository), also check the
    prefix's own path segments for case collisions against `paths`.
    """
    errors: list[str] = []
    # Map parent_casefold -> {child_casefold -> set of actual child names}
    children_by_parent: dict[str, dict[str, set[str]]] = {}

    def record(rel_path: str) -> None:
        parts = [p for p in rel_path.strip("/").split("/") if p]
        for i, part in enumerate(parts):
            parent = "/".join(parts[:i]).casefold()
            bucket = children_by_parent.setdefault(parent, {})
            bucket.setdefault(part.casefold(), set()).add(part)

    for p in paths:
        record(p)

    # Check the plugin directory's own segments if requested
    prefix_parts = [p for p in prefix.strip("/").split("/") if p]
    if prefix_parts:
        for i, part in enumerate(prefix_parts):
            parent = "/".join(prefix_parts[:i]).casefold()
            names = children_by_parent.get(parent, {}).get(part.casefold(), set())
            if len(names) > 1:
                ordered = sorted(names)
                base = "/".join(prefix_parts[:i])
                left = f"{base}/{ordered[0]}" if base else ordered[0]
                right = f"{base}/{ordered[1]}" if base else ordered[1]
                msg = f"case: {left!r} and {right!r} differ only by case"
                if msg not in errors:
                    errors.append(msg)
        # Also check entries inside the plugin directory
        target = "/".join(prefix_parts).casefold()
        for parent, bucket in sorted(children_by_parent.items()):
            if parent == target or parent.startswith(target + "/"):
                for names in bucket.values():
                    if len(names) > 1:
                        ordered = sorted(names)
                        left = f"{parent}/{ordered[0]}" if parent else ordered[0]
                        right = f"{parent}/{ordered[1]}" if parent else ordered[1]
                        msg = f"case: {left!r} and {right!r} differ only by case"
                        if msg not in errors:
                            errors.append(msg)
    else:
        for parent, bucket in sorted(children_by_parent.items()):
            for names in bucket.values():
                if len(names) > 1:
                    ordered = sorted(names)
                    left = f"{parent}/{ordered[0]}" if parent else ordered[0]
                    right = f"{parent}/{ordered[1]}" if parent else ordered[1]
                    msg = f"case: {left!r} and {right!r} differ only by case"
                    if msg not in errors:
                        errors.append(msg)
    return errors


def _repo_paths(checkout: Path) -> list[str]:
    """All tracked paths in a checkout (via git ls-tree so case-insensitive filesystems
    still see both entries), falling back to walking the directory when not a git repo."""
    if (checkout / ".git").exists():
        try:
            out = gitrepo._git(["ls-tree", "-r", "-z", "--name-only", "HEAD"], cwd=checkout)
            return [p for p in out.split("\0") if p]
        except gitrepo.RepositoryError:
            pass
    paths: list[str] = []
    for entry in checkout.rglob("*"):
        if ".git" in entry.parts:
            continue
        paths.append(entry.relative_to(checkout).as_posix())
    return paths


def check_hooks(plugin_dir: Path) -> list[str]:
    """A hooks.json at the plugin's root, which 1.1.0 makes a component: commands a client runs
    on its own during a session. Nothing in the intake, the review or the pages shows them yet
    (#190), so they are refused. Whatever the schema declared, Copilot CLI loads the file
    without reading it; whatever the case, a Mac opens Hooks.json as hooks.json."""
    if any(entry.name.casefold() == "hooks.json" for entry in plugin_dir.iterdir()):
        return ["hooks.json: the marketplace does not take a plugin with portable hooks yet"]
    return []


def check_components(plugin_dir: Path) -> tuple[bool, dict, list[str]]:
    """Whether the plugin has a skill, its MCP servers as mcp.json declares them, and every
    error in mcp.json's shape. A key the schema does not define is not carried."""
    skills = plugin_dir / "skills"
    has_skills = skills.is_dir() and any((s / "SKILL.md").is_file() for s in skills.iterdir())
    path = plugin_dir / "mcp.json"
    if path.is_symlink():
        # read on the runner and carried into the record: never a file outside the plugin
        return has_skills, {}, ["mcp.json: a symbolic link, not a file"]
    if not path.is_file():
        return has_skills, {}, []
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return has_skills, {}, [f"mcp.json: not JSON ({error})"]
    servers = document.get("mcpServers") if isinstance(document, dict) else None
    if not isinstance(servers, dict):
        return has_skills, {}, ["mcp.json: mcpServers is not an object (schema)"]
    mcp: dict = {}
    errors: list[str] = []
    for name, server in servers.items():
        entry = server
        if isinstance(server, dict):
            kind = server.get("type")
            keys = store.MCP_KEYS[kind] if kind in store.MCP_TYPES else set(server)
            entry = {k: v for k, v in server.items() if k in keys}
        if not store.mcp_server_shape_ok(entry):
            errors.append(
                f"mcp.json: server {name!r} is not a stdio, streamable-http or sse server (schema)"
            )
        else:
            mcp[name] = entry
    return has_skills, mcp, errors


def validate(
    repository: str,
    ref: str,
    path: str,
    expected_name: str,
    expected_version: str,
    workdir: Path,
) -> dict:
    """sha, manifest, skills, MCP servers, errors and notes of the plugin at the ref (a tag,
    a branch, a full sha); never raises on a bad input."""
    result: dict = {
        "sha": None,
        "manifest": {},
        "skills": False,
        "mcp": {},
        "errors": [],
        "notes": [],
    }
    if path.startswith("/") or ".." in path.split("/"):
        result["errors"].append("path: not a relative directory inside the repository")
        return result
    try:
        sha = gitrepo.resolve(repository, ref)
        result["sha"] = sha
        checkout = workdir / "checkout"
        gitrepo.clone_at(repository, sha, checkout)
    except (LookupError, gitrepo.RepositoryError) as error:
        result["errors"].append(f"repository: {error}")
        return result
    plugin_dir = checkout / path if path else checkout
    if not plugin_dir.is_dir():
        result["errors"].append(f"path {path!r}: no such directory at {ref}")
        return result
    manifest, errors = check_manifest(plugin_dir, expected_name, expected_version)
    skills, mcp, mcp_errors = check_components(plugin_dir)
    result["manifest"] = manifest
    result["skills"] = skills
    result["mcp"] = mcp
    result["errors"] = (
        errors
        + mcp_errors
        + check_hooks(plugin_dir)
        + check_case_collisions(_repo_paths(checkout), path)
    )
    result["notes"] = check_layout(plugin_dir)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="validate a plugin at a ref")
    parser.add_argument("--repository", required=True)
    parser.add_argument("--ref", required=True, help="a tag, a branch, or a full commit sha")
    parser.add_argument("--path", default="")
    parser.add_argument("--name", default="", help="empty skips the name match")
    parser.add_argument("--version", default="", help="empty skips the version match")
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    workdir = Path(args.workdir) if args.workdir else Path(tempfile.mkdtemp(prefix="otelyssey-"))
    result = validate(args.repository, args.ref, args.path, args.name, args.version, workdir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for error in result["errors"]:
            print(error)
        for note in result["notes"]:
            print(f"note: {note}")
        if not result["errors"]:
            print(f"valid at {result['sha']}")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
