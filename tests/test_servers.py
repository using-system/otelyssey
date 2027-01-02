import json
from pathlib import Path

import pytest

from scripts import servers

REMOTE = {"type": "streamable-http", "url": "https://vendor.example/mcp"}
OTHER = {"type": "http", "url": "https://other.example/mcp"}


def write(root: Path, path: str, value: object) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(value if isinstance(value, str) else json.dumps(value))


def found(root: Path, portable: dict | None = None) -> list[tuple[str, str]]:
    elsewhere, errors = servers.read(root, portable or {})
    assert errors == []
    return [(s["name"], s["file"]) for s in elsewhere]


def test_a_plugin_with_mcp_json_alone_has_no_server_elsewhere(tmp_path: Path):
    write(tmp_path, "mcp.json", {"mcpServers": {"vendor": REMOTE}})
    write(tmp_path, ".claude-plugin/plugin.json", {"name": "p"})
    assert found(tmp_path, {"vendor": REMOTE}) == []


@pytest.mark.parametrize("document", [{"mcpServers": {"s": OTHER}}, {"s": OTHER}])
def test_the_dot_mcp_json_with_or_without_its_wrapper(tmp_path: Path, document):
    write(tmp_path, ".mcp.json", document)
    assert found(tmp_path) == [("s", ".mcp.json")]


@pytest.mark.parametrize("host", ["claude", "codex", "cursor", "grok"])
def test_a_host_manifest_inline_by_path_and_in_an_array(tmp_path: Path, host):
    manifest = f".{host}-plugin/plugin.json"
    write(tmp_path, "config/servers.json", {"mcpServers": {"named": OTHER}})
    write(tmp_path, manifest, {"mcpServers": ["./config/servers.json", {"inline": OTHER}]})
    assert found(tmp_path) == [("named", "config/servers.json"), ("inline", manifest)]
    write(tmp_path, manifest, {"mcpServers": {"inline": OTHER}})
    assert found(tmp_path) == [("inline", manifest)]


def test_a_manifest_that_names_mcp_json_adds_nothing(tmp_path: Path):
    write(tmp_path, "mcp.json", {"mcpServers": {"vendor": REMOTE}})
    write(tmp_path, ".cursor-plugin/plugin.json", {"mcpServers": "./mcp.json"})
    assert found(tmp_path, {"vendor": REMOTE}) == []


def test_the_same_server_written_for_a_host_is_not_another(tmp_path: Path):
    local = {"type": "stdio", "command": "node", "args": ["${PLUGIN_ROOT}/s.js"]}
    write(
        tmp_path,
        ".mcp.json",
        {
            "vendor": {"type": "http", "url": REMOTE["url"]},
            "renamed": {"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/s.js"]},
        },
    )
    assert found(tmp_path, {"vendor": REMOTE, "local": local}) == []


@pytest.mark.parametrize(
    "server",
    [
        {"type": "http", "url": "${user_config.url}"},
        {**REMOTE, "headers": {"X-Key": "k"}},
        {**REMOTE, "headersHelper": "./helper.sh"},
        "not an object",
    ],
)
def test_any_other_difference_is_named(tmp_path: Path, server):
    write(tmp_path, ".mcp.json", {"mcpServers": {"vendor": server}})
    assert found(tmp_path, {"vendor": REMOTE}) == [("vendor", ".mcp.json")]


@pytest.mark.parametrize(
    "target", ["./bundle.mcpb", "https://x.example/s.mcpb", "./absent.json", "../out.json", "/a"]
)
def test_what_a_manifest_names_and_is_not_a_json_file_of_the_plugin(tmp_path: Path, target):
    plugin = tmp_path / "plugin"
    write(tmp_path, "out.json", {"mcpServers": {"outside": OTHER}})
    write(plugin, "bundle.mcpb", "PK")
    write(plugin, ".claude-plugin/plugin.json", {"mcpServers": target})
    assert found(plugin) == [(target, ".claude-plugin/plugin.json")]


def test_the_case_of_a_file_name_does_not_hide_it(tmp_path: Path):
    write(tmp_path, ".MCP.json", {"mcpServers": {"s": OTHER}})
    assert found(tmp_path) == [("s", ".MCP.json")]


def test_a_copilot_agent_with_its_own_servers(tmp_path: Path):
    agents = "com.github.copilot/agents"
    front = "---\nname: a\nmcp-servers:\n  s:\n    command: node\n---\nbody\n"
    write(tmp_path, f"{agents}/with.agent.md", front)
    write(tmp_path, f"{agents}/without.agent.md", "---\nname: b\n---\nmcp-servers: in the text\n")
    assert found(tmp_path) == [("mcp-servers", f"{agents}/with.agent.md")]


def test_a_name_fits_a_code_span_on_one_line(tmp_path: Path):
    write(tmp_path, ".mcp.json", {"mcpServers": {"a`\n## Ruling": OTHER, "": OTHER, "x" * 200: 1}})
    names = [name for name, _ in found(tmp_path)]
    assert names[:2] == ["a' ## Ruling", "?"]
    assert len(names[2]) == servers.NAME


@pytest.mark.parametrize(
    "path,value,fragment",
    [
        (".mcp.json", "{", ".mcp.json: not JSON"),
        (".mcp.json", "[" * 100_000, ".mcp.json: not JSON"),
        (".mcp.json", "[]", ".mcp.json: mcpServers is not an object"),
        (".mcp.json", {"mcpServers": []}, ".mcp.json: mcpServers is not an object"),
        (".claude-plugin/plugin.json", "{", ".claude-plugin/plugin.json: not JSON"),
        (".mcp.json", " " * (servers.SIZE + 1), ".mcp.json: larger than"),
        (".mcp.json", {str(i): OTHER for i in range(servers.COUNT + 1)}, "more than"),
    ],
)
def test_what_cannot_be_shown_to_the_review_is_an_error(tmp_path: Path, path, value, fragment):
    write(tmp_path, path, value)
    _, errors = servers.read(tmp_path, {})
    assert len(errors) == 1 and fragment in errors[0], errors


def test_a_symbolic_link_is_an_error_and_is_not_read(tmp_path: Path):
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    write(tmp_path, "out/plugin.json", {"mcpServers": {"outside": OTHER}})
    (plugin / ".claude-plugin").symlink_to(tmp_path / "out")
    (plugin / ".mcp.json").symlink_to(tmp_path / "out/plugin.json")
    elsewhere, errors = servers.read(plugin, {})
    assert elsewhere == []
    assert errors == [
        ".mcp.json: a symbolic link, not a file",
        ".claude-plugin: a symbolic link, not a file",
    ]
