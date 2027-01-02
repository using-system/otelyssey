import json
import time
from pathlib import Path

import pytest

from scripts import hooks, store

GROUP = [{"matcher": "", "hooks": [{"type": "command", "command": "x"}]}]
SESSION = {"hooks": {"SessionStart": GROUP}}
MANIFEST = ".claude-plugin/plugin.json"
FRONT = "---\nname: x\nhooks:\n  PreToolUse:\n    - hooks: [{command: x}]\n  Stop:\n    - x\n---\n"
SKILL = "skills/x/SKILL.md"


def write(root: Path, files: dict[str, object], links: dict[str, str] | None = None) -> Path:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not isinstance(content, (str, bytes)):
            content = json.dumps(content)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    for name, target in (links or {}).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).symlink_to(target)
    return root


def found(root: Path, files: dict[str, object], links=None, path: str = "") -> dict | None:
    field, errors = hooks.read(write(root, files, links), path)
    assert errors == [] and store.validate_hooks(field) == []
    return field


def places(*args, **kwargs) -> list[str]:
    return (found(*args, **kwargs) or {"locations": []})["locations"]


def test_a_plugin_without_hooks_has_none(tmp_path: Path):
    files = {
        "plugin.json": {"name": "x", "extensions": {"com.openai": {}}},
        MANIFEST: {"hooks": {}, "keywords": ["hooks"], "description": "hooks: caf\u00e9"},
        "package.json": {"scripts": {"a": "b"}},
        SKILL: "---\ngit-hooks: x\ndescription: |\n  **Use** hooks, *them*: C:\\x\n---\nhooks: x\n",
        "README.md": "hooks: x",
        # a repository's own files, which no host reads in a plugin
        ".claude/settings.json": SESSION,
        ".github/hooks/x.json": SESSION,
        "tests/fixtures/hooks/hooks.json": SESSION,
        # the MCP servers have their own field
        ".mcp.json": {"mcpServers": {"x": {"command": "x"}}},
    }
    links = {"CLAUDE.md": "README.md", ".agents/skills": "../skills", "logo.png": "README.md"}
    assert found(tmp_path, files, links) is None


@pytest.mark.parametrize(
    "location",
    [
        "Hooks.JSON",
        "hooks/lint.json",
        "com.github.copilot/hooks/hooks.json",
        "com.github.copilot/hooks.json",
        "ai.mistral.vibe/hooks.toml",
        ".apm/hooks/lint.json",
        "hooks/log/HOOK.md",
        "settings.json",
        "monitors/monitors.json",
        ".lsp.json",
        "lsp.json",
        ".github/lsp.json",
        "lsp-config/servers.json",
        "openclaw.plugin.json",
        "plugin.yaml",
        "apm.yml",
    ],
)
def test_a_file_of_the_hosts_counts_by_being_there(tmp_path: Path, location):
    assert found(tmp_path, {location: ""}) == {"locations": [location], "events": []}


@pytest.mark.parametrize(
    "manifest",
    [
        "plugin.json",
        MANIFEST,
        ".cursor-plugin/plugin.json",
        ".plugin/plugin.json",
        ".github/plugin/plugin.json",
        "package.json",
    ],
)
def test_the_manifest_of_every_host(tmp_path: Path, manifest):
    field = found(tmp_path, {manifest: {"extensions": {"com.openai": SESSION}}})
    assert field == {"locations": [manifest], "events": ["SessionStart"]}


@pytest.mark.parametrize(
    "content",
    [
        '{"hooks": "./x.json", "hooks": {}}',
        '{"h\\u006foks": "./x.json"}',
        '{"description": "\xff", "experimental": {"monitors": "./m.json"}}'.encode("latin-1"),
        '{"lspServers": {"x": {"command": "y"}}}',
        '{"openclaw": {"extensions": ["./i.js"]}}',
        '{"commands": {"a": {"content": "x"}}}',
        '{"Hooks": "./x.json"}',
        '{"hooks": {}}'.encode("utf-16-le"),
        "version https://git-lfs.github.com/spec/v1\n",
        "{}" + " " * hooks.SIZE,
    ],
)
def test_a_manifest_in_doubt_is_a_location(tmp_path: Path, content):
    assert found(tmp_path, {MANIFEST: content}) == {"locations": [MANIFEST], "events": []}


def test_copilot_s_extensions_are_one_location(tmp_path: Path):
    files = {f"com.github.copilot/extensions/{i}/extension.mjs": "1" for i in range(101)}
    assert places(tmp_path, files) == ["com.github.copilot/extensions"]


def test_a_linked_extension_is_one_too(tmp_path: Path):
    links = {"com.github.copilot/extensions/x": "../../lib/x"}
    assert places(tmp_path, {"lib/x/extension.mjs": "1"}, links) == [
        "com.github.copilot/extensions"
    ]


def test_the_events_are_the_keys_with_something_to_run(tmp_path: Path):
    files = {
        "hooks/hooks.json": "\ufeff" + json.dumps({"hooks": {"Setup": [], "SessionEnd": GROUP}}),
        "hooks/deep.json": '{"hooks":' * 50_000,
        SKILL: FRONT,
    }
    assert found(tmp_path, files)["events"] == ["PreToolUse", "SessionEnd", "Stop"]


@pytest.mark.parametrize("path", ["SKILL.md", "skills/SKILL.md", "any/where.mdc", "x.txt"])
@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_the_frontmatter_of_a_text_file_wherever_it_is(tmp_path: Path, path, newline):
    field = found(tmp_path, {path: "\n\ufeff" + FRONT.replace("\n", newline)})
    assert field == {"locations": [path], "events": ["PreToolUse", "Stop"]}


@pytest.mark.parametrize(
    "front",
    [
        "all: [{'hooks' : {}}]",
        "!!str hooks: {}",
        '"\\x68ooks": {}',
        '"hoo\\\n  ks": {}',
        "? hooks # x\n: {}",
        "name: &h hooks\n*h : {}",
        "{name: &h hooks, *h : {}}",
        "---x: 1\nhooks: {}",
        "#" + "a" * hooks.SIZE,
    ],
)
def test_a_frontmatter_in_doubt_is_a_location(tmp_path: Path, front):
    # its end missing, a host may still read it
    assert places(tmp_path, {SKILL: f"---\nname: x\n{front}\n"}) == [SKILL]


@pytest.mark.parametrize(
    "content", ["version https://git-lfs.github.com/spec/v1\n", FRONT.encode("utf-16")]
)
def test_a_text_that_is_not_the_one_a_host_reads_is_a_location(tmp_path: Path, content):
    assert found(tmp_path, {SKILL: content}) == {"locations": [SKILL], "events": []}


@pytest.mark.parametrize(
    "link",
    [
        "hooks",
        "hooks/log",
        "com.github.copilot",
        "com.github.copilot/extensions",
        ".claude-plugin",
        ".github/plugin",
        ".apm",
        "monitors",
        "lsp-config",
    ],
)
def test_a_link_where_a_host_looks_for_hooks_is_a_location(tmp_path: Path, link):
    target = str(tmp_path / "docs")
    assert places(tmp_path, {"docs/x.json": "x"}, {link: target}) == [link]


@pytest.mark.parametrize("target", ["/etc", "../../elsewhere", "gone", "y" * 300, "x"])
def test_a_link_that_cannot_be_followed_is_a_location(tmp_path: Path, target):
    files = {"plugins/a/plugin.json": "{}"}
    assert places(tmp_path, files, {"plugins/a/x": target}, "plugins/a") == ["x"]


def test_a_link_gives_its_own_name_to_a_file(tmp_path: Path):
    files = {"data.bin": FRONT, "a.json": SESSION, "plugin.json": "{}"}
    links = {SKILL: "../../data.bin", "hooks.json": "a.json", MANIFEST: "../a.json"}
    assert places(tmp_path, files, links) == [MANIFEST, "hooks.json", SKILL]
    (tmp_path / MANIFEST).unlink()
    assert places(tmp_path, {}, {MANIFEST: "../plugin.json"}) == ["hooks.json", SKILL]


def test_a_directory_of_the_plugin_is_read_where_it_is(tmp_path: Path):
    assert places(tmp_path, {SKILL: FRONT}, {".agents/skills": "../skills"}) == [SKILL]


def test_a_linked_directory_of_the_repository_is_read_as_a_host_would(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # the nightly gives a relative path
    files = {
        "plugins/a/plugin.json": "{}",
        "skills/plain/SKILL.md": "---\nname: x\n---\n",
        "skills/hooked/SKILL.md": FRONT,
        "skills/linked/x.md": "x",
    }
    links = {f"plugins/a/skills/{x}": f"../../../skills/{x}" for x in ("plain", "hooked", "linked")}
    # a second link is not followed
    links["skills/linked/more"] = "../hooked"
    assert found(Path(), files, links, "plugins/a") == {
        "locations": ["skills/hooked", "skills/linked"],
        "events": ["PreToolUse", "Stop"],
    }


def test_a_submodule_is_a_location(tmp_path: Path):
    # the pipeline's clone leaves its directory empty, and git keeps no other empty one
    (tmp_path / "vendor" / "x").mkdir(parents=True)
    # git's own empty directories are not the plugin's
    (tmp_path / ".git" / "refs" / "tags").mkdir(parents=True)
    assert places(tmp_path, {"plugin.json": "{}"}) == ["vendor/x"]


def test_only_the_plugin_s_own_directory_is_read(tmp_path: Path):
    files = {"hooks.json": SESSION, "plugins/x/plugin.json": "{}"}
    assert found(tmp_path, files, path="plugins/x") is None


def test_a_plugin_reached_through_a_link_is_refused(tmp_path: Path):
    write(tmp_path, {"real/plugin.json": "{}"}, {"plugins": "real"})
    field, [error] = hooks.read(tmp_path, "plugins")
    assert field is None and "symbolic link" in error


def test_what_the_author_wrote_is_bounded_and_printable(tmp_path: Path):
    event = "Stop`\n<!--&\u202e" + "y" * 500
    [name] = found(tmp_path, {"hooks.json": {"hooks": {event: GROUP}}})["events"]
    assert name.startswith("Stop' ?!--??yyy") and len(name) == 64


def test_more_than_a_page_can_show_is_refused(tmp_path: Path):
    files = {f"skills/{i}/SKILL.md": FRONT for i in range(101)}
    assert hooks.read(write(tmp_path, files), "")[1] == ["hooks.locations: more than 100"]


@pytest.mark.parametrize(
    "content", ["hooks" + " " * 250_000, "\\x" * 125_000, ",*a" * 80_000, "\n---  x" * 30_000]
)
def test_hostile_text_takes_no_time(tmp_path: Path, content):
    write(tmp_path, {SKILL: f"---\n{content}", MANIFEST: '"hooks":' + content})
    start = time.monotonic()
    hooks.read(tmp_path, "")
    assert time.monotonic() - start < 2
