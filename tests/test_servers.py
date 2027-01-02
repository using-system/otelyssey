import json
import time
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


@pytest.mark.parametrize("path", [AGENT, "com.github.copilot/agents/more/b.md"])
@pytest.mark.parametrize(
    "text",
    [
        "---\nmcp-servers:\n  s:\n    command: node\n---\n",
        "\ufeff--- \r\nname: a\r\n'mcp-servers' : {}\r\n---\r\n",
        '---\n"mcp\\x2dservers": {}\n---\n',
        '---\n? "mcp-\\\n  servers"\n: {}\n---\n',
        '---\r\n? "mcp-\\\r\n  servers"\r\n: {}\r\n---\r\n',
    ],
)
def test_an_agent_that_may_declare_servers_is_named(tmp_path: Path, path, text):
    write(tmp_path, path, text)
    assert found(tmp_path) == [("", path)]


@pytest.mark.parametrize(
    "text",
    [
        'dependencies:\n  tools:\n    - type: "mcp"\n      url: https://x.example\n',
        "dependencies: {tools: [{'type': 'mcp'}]}",
        "- type: MCP\n",
        "- type:\n    mcp\n",
        "- type: !!str mcp\n",
        "- type: !<tag:yaml.org,2002:str> mcp\n",
        "- type: # the kind\n    mcp\n",
        "- type: |2-\n    mcp\n",
        "x: &t type\ntools:\n  - *t : mcp\n",
        '- type: "m\\\n    cp"\n',
        '- type: "m\\\r\n    cp"\r\n',
        '- type: "\\x6dcp"\n',
        # the line breaks YAML 1.1 adds
        '- type: "m\\\x85    cp"\n',
        '- type: "m\\\u2028    cp"\n',
        '- type: "m\\\u2029    cp"\n',
    ],
)
def test_a_skill_whose_tools_may_be_servers_is_named(tmp_path: Path, text):
    write(tmp_path, SKILL, text)
    assert found(tmp_path) == [("", SKILL)]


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
    write(tmp_path, "shared/SKILL.md", "---\nname: two\n---\n")
    write(tmp_path, "shared/more/agents/openai.yaml", "type: mcp")  # not where Codex reads it
    (plugin / "skills/two").symlink_to("../../shared")  # nothing there declares a server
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


@pytest.mark.parametrize("place", ["agents/openai.yaml", "Agents/OpenAI.yaml"])
def test_a_linked_skill_out_of_the_plugin_with_its_tools_is_an_error(tmp_path: Path, place):
    write(tmp_path, f"shared/{place}", "interface: {}\n")
    (tmp_path / "plugin/skills").mkdir(parents=True)
    (tmp_path / "plugin/skills/one").symlink_to("../../shared")
    said = "skills/one: a symbolic link that leads to no file of the plugin"
    assert servers.read(tmp_path / "plugin", {}) == ([], [said])


def test_the_skills_directory_linked_out_of_the_plugin(tmp_path: Path):
    write(tmp_path, "shared/one/SKILL.md", "---\nname: one\n---\n")
    (tmp_path / "plugin").mkdir()
    (tmp_path / "plugin/skills").symlink_to("../shared")
    assert found(tmp_path / "plugin") == []
    write(tmp_path, "shared/one/agents/openai.yaml", "type: mcp")
    said = "skills/one: a symbolic link that leads to no file of the plugin"
    assert servers.read(tmp_path / "plugin", {}) == ([], [said])


def test_a_linked_skill_of_the_plugin_is_read_where_it_is(tmp_path: Path):
    write(tmp_path, "shared/agents/openai.yaml", "type: mcp")
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills/one").symlink_to("../shared")
    assert found(tmp_path) == [("", "shared/agents/openai.yaml")]


def test_a_skill_linked_to_a_directory_that_cannot_be_listed(tmp_path: Path):
    closed = tmp_path / "closed"
    closed.mkdir(mode=0)
    (tmp_path / "plugin/skills").mkdir(parents=True)
    (tmp_path / "plugin/skills/one").symlink_to("../../closed")
    (tmp_path / "plugin/skills/two").symlink_to("../../closed/below")
    try:
        elsewhere, errors = servers.read(tmp_path / "plugin", {})  # never an exception
    finally:
        closed.chmod(0o700)
    assert elsewhere == [] and len(errors) <= 1


def test_a_manifest_named_as_a_server_file_is_read_in_both_roles(tmp_path: Path):
    write(tmp_path, ".claude-plugin/plugin.json", {"mcpServers": "./.codex-plugin/plugin.json"})
    write(tmp_path, ".codex-plugin/plugin.json", {"mcpServers": {"s": OTHER}})
    assert found(tmp_path) == [("s", ".codex-plugin/plugin.json")]
    write(tmp_path, ".codex-plugin/plugin.json", {"s": OTHER, "mcpServers": {"t": OTHER}})
    write(tmp_path, ".grok-plugin/plugin.json", {"mcpServers": "./.cursor-plugin/plugin.json"})
    write(tmp_path, ".cursor-plugin/plugin.json", {"mcpServers": {"u": OTHER}})
    assert found(tmp_path) == [
        ("t", ".codex-plugin/plugin.json"),
        ("u", ".cursor-plugin/plugin.json"),
    ]
    # one that is a server file first is still read as the manifest it is
    write(tmp_path, "more.json", {"mcpServers": {"v": OTHER}})
    write(tmp_path, ".mcp.json", {"mcpServers": {}})
    write(tmp_path, ".claude-plugin/plugin.json", {"mcpServers": ["./.codex-plugin/plugin.json"]})
    write(tmp_path, ".codex-plugin/plugin.json", {"mcpServers": [{"t": OTHER}, "./more.json"]})
    elsewhere, errors = servers.read(tmp_path, {})
    assert errors == [".codex-plugin/plugin.json: mcpServers is not an object"]
    assert {"name": "v", "file": "more.json"} in elsewhere


def test_a_value_nested_too_deep_is_named_or_refused_never_an_exception(tmp_path: Path):
    for depth in (500, 900, 2_000, 20_000):
        deep = "[" * depth + "]" * depth
        write(tmp_path, ".mcp.json", f'{{"s": {deep}}}')
        write(tmp_path, ".claude-plugin/plugin.json", f'{{"mcpServers": {deep}}}')
        elsewhere, errors = servers.read(tmp_path, {"s": REMOTE})
        assert elsewhere or errors


def test_a_hostile_file_is_read_in_linear_time(tmp_path: Path):
    size = servers.SIZE - 100
    for unit in ("mcp-", "\\", "type ", "type: ", " ", "\\ \n", "m\\c"):
        write(tmp_path, AGENT, unit * (size // len(unit)))
        write(tmp_path, SKILL, unit * (size // len(unit)))
        start = time.monotonic()
        servers.read(tmp_path, {})
        assert time.monotonic() - start < 1, unit
    many = {str(i): i for i in range(20_000)}
    write(tmp_path, ".mcp.json", {"mcpServers": many})
    write(tmp_path, ".claude-plugin/plugin.json", {"mcpServers": ["./mcp.json"] * 15_000})
    start = time.monotonic()
    _, errors = servers.read(tmp_path, {str(i): {"url": str(i)} for i in range(20_000)})
    assert errors and time.monotonic() - start < 2
