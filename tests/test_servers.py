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


AGENT = "com.github.copilot/agents/a.agent.md"
SKILL = "skills/one/agents/openai.yaml"


@pytest.mark.parametrize("path", [AGENT, "com.github.copilot/agents/more/b.md", SKILL])
@pytest.mark.parametrize(
    "text",
    [
        "---\nmcp-servers:\n  s:\n    command: node\n---\n",
        "\ufeff--- \r\nname: a\r\n'mcp-servers' : {}\r\n---\r\n",
        'dependencies:\n  tools:\n    - type: "mcp"\n      url: https://x.example\n',
        "dependencies: {tools: [{'type': 'mcp'}]}",
        "- type:\n    mcp\n",
        "- type: !!str mcp\n",
        '"mcp\\x2dservers": {}\n',
    ],
)
def test_a_file_that_may_give_servers_to_an_agent_or_a_skill_is_named(tmp_path, path, text):
    write(tmp_path, path, text)
    assert found(tmp_path) == [("", path)]


def test_an_agent_and_a_skill_without_a_server_are_not_named(tmp_path: Path):
    write(tmp_path, AGENT, "---\nname: a\n---\nRead the traces; the type of MCP is yours.\n")
    write(tmp_path, SKILL, "interface:\n  display_name: One\n")
    write(tmp_path, "skills/one/SKILL.md", "---\nname: one\n---\nmcp-servers: in the text\n")
    write(tmp_path, "agents/a.md", "mcp-servers:\n")  # no host reads it in this format
    assert found(tmp_path) == []


def test_a_server_name_fits_a_code_span_on_one_line(tmp_path: Path):
    odd = {"a`\n## <b>Ruling": OTHER, "": OTHER, "x" * 200: 1}
    write(tmp_path, ".mcp.json", {"mcpServers": odd})
    names = [name for name, _ in found(tmp_path)]
    assert names == ["a' ## ?b?Ruling", "?", "x" * servers.NAME]


@pytest.mark.parametrize("name", ["a`b", "a\nb", "a  b", "<b>", "é", "x" * servers.NAME])
def test_a_path_is_shown_as_it_is_or_refused(tmp_path: Path, name):
    write(tmp_path, f"{name}.json", {"mcpServers": {"s": OTHER}})
    write(tmp_path, ".claude-plugin/plugin.json", {"mcpServers": f"./{name}.json"})
    elsewhere, errors = servers.read(tmp_path, {})
    assert elsewhere == []
    assert len(errors) == 1 and "a path the review cannot be shown as it is" in errors[0]
    assert "\n" not in errors[0] and "`" not in errors[0]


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
        (AGENT, " " * (servers.SIZE + 1), "a.agent.md: larger than"),
        (SKILL, " " * (servers.SIZE + 1), "openai.yaml: larger than"),
    ],
)
def test_what_cannot_be_shown_to_the_review_is_an_error(tmp_path: Path, path, value, fragment):
    write(tmp_path, path, value)
    _, errors = servers.read(tmp_path, {})
    assert len(errors) == 1 and fragment in errors[0], errors


def test_a_link_that_stays_in_the_plugin_is_followed(tmp_path: Path):
    write(tmp_path, "mcp.json", {"mcpServers": {"vendor": REMOTE}})
    (tmp_path / ".mcp.json").symlink_to("mcp.json")
    assert found(tmp_path, {"vendor": REMOTE}) == []
    write(tmp_path, "shared/plugin.json", {"mcpServers": {"s": OTHER}})
    (tmp_path / ".claude-plugin").symlink_to("shared")
    write(tmp_path, "shared/agents/a.md", "mcp-servers:\n")
    (tmp_path / "shared/agents/loop").symlink_to(".")
    (tmp_path / "com.github.copilot").mkdir()
    (tmp_path / "com.github.copilot/agents").symlink_to("../shared/agents")
    # under the path that holds the text, the one the review can read
    assert found(tmp_path, {"vendor": REMOTE}) == [
        ("s", "shared/plugin.json"),
        ("", "shared/agents/a.md"),
    ]


def test_a_link_that_leaves_the_plugin_is_an_error_and_is_not_read(tmp_path: Path):
    plugin = tmp_path / "plugin"
    write(tmp_path, "out/plugin.json", {"mcpServers": {"outside": OTHER}})
    write(tmp_path, "out/agents/openai.yaml", "type: mcp")
    write(plugin, "skills/README.md", "")
    (plugin / ".claude-plugin").symlink_to(tmp_path / "out")
    (plugin / ".mcp.json").symlink_to("../out/plugin.json")
    (plugin / "skills/one").symlink_to("../../out")
    (plugin / "skills/NOTES.md").symlink_to("../../out/plugin.json")  # no skill, no server
    (plugin / ".codex-plugin").symlink_to("absent")
    elsewhere, errors = servers.read(plugin, {})
    assert elsewhere == []
    said = "a symbolic link that leads to no file of the plugin"
    links = (".mcp.json", ".claude-plugin", ".codex-plugin", "skills/one")
    assert errors == [f"{link}: {said}" for link in links]


def test_the_plugin_directory_reached_through_a_link(tmp_path: Path):
    write(tmp_path, "real/.mcp.json", {"mcpServers": {"s": OTHER}})
    (tmp_path / "linked").symlink_to("real")
    assert found(tmp_path / "linked") == [("s", ".mcp.json")]


def test_the_portable_file_is_the_one_of_that_exact_name(tmp_path: Path):
    write(tmp_path, "MCP.json", {"mcpServers": {"s": OTHER}})
    assert found(tmp_path) == [("s", "MCP.json")]
