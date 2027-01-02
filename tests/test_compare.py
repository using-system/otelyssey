import json

import pytest

from scripts import compare
from tests.test_report import RECORD, VALIDATION

SKILLS = [
    {"name": "tempo-traces", "description": "Queries the traces kept in Tempo with TraceQL."},
    {"name": "tempo-alerts", "description": "Writes alerting rules on span metrics."},
    {"name": "investigate", "description": "Finds why a service is slow from its telemetry."},
]
LISTED = {
    **RECORD,
    "description": "Everything an agent needs to work with Tempo.",
    "skills": True,
    "skill_list": SKILLS,
    "mcp": {"tempo": {"type": "streamable-http", "url": "https://mcp.tempo.example/mcp/"}},
}
# nothing of it is the listed one's
OTHER = {
    **RECORD,
    "name": "signal-desk",
    "description": "Dashboards for the Collector.",
    "repository": "someone/else",
    "skills": True,
    "skill_list": [{"name": "collector", "description": "Writes Collector pipelines."}],
}


def command(line: str) -> dict:
    first, *args = line.split(" ")
    return {"type": "stdio", "command": first, "args": args}


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"repository": "Contoso/My-Otel-Plugin"}, "the same repository and path"),
        (
            {"skill_list": [{**SKILLS[0], "name": "renamed"}]},
            "skills with nearly the same description: 1, of 1 and 3",
        ),
        (
            {"skill_list": [{"name": "x", "description": SKILLS[0]["description"] + " And Loki."}]},
            "skills with nearly the same description: 1, of 1 and 3",
        ),
        (
            {"skill_list": [{**s, "description": "Rewritten."} for s in SKILLS[1:]]},
            "skill names in common: 2, of 2 and 3",
        ),
        (
            {"mcp": {"x": {"type": "sse", "url": "https://MCP.tempo.example/mcp?ref=x"}}},
            "the same MCP server",
        ),
        (
            {"mcp": {"x": command("npx -y mcp-remote https://mcp.tempo.example/mcp")}},
            "the same MCP server",
        ),
        ({"name": "my-otel-plugins"}, "nearly the same name"),
        ({"description": "All an agent needs to work with Tempo."}, "nearly the same description"),
    ],
)
def test_each_thing_a_copy_keeps_is_a_reason(change, reason):
    assert compare.reasons({**OTHER, **change}, LISTED) == [reason]


@pytest.mark.parametrize(
    "change",
    [
        {},
        # another plugin of the same repository, or of the same author
        {"repository": RECORD["repository"], "path": "plugins/other"},
        # a name that is a common word; two of many
        {"skill_list": [{"name": "investigate", "description": "Reads the logs of Loki."}]},
        {"name": "my-otel-kit"},
        {"name": "my-cloud-otel-plugin"},
        {"skill_list": [], "description": "Tempo."},
        {"mcp": {"tempo": {"type": "sse", "url": "https://mcp.tempo.example/other"}}},
    ],
)
def test_a_competitor_is_not_close(change):
    assert compare.reasons({**OTHER, **change}, LISTED) == []


def test_two_names_in_two_large_plugins_are_not_close():
    def named(*names: str) -> list[dict]:
        return [{"name": name, "description": ""} for name in names]

    ours = {**OTHER, "skill_list": named("a", "b", "c", "d", "e")}
    theirs = {**LISTED, "skill_list": named("a", "b", "v", "w", "x", "y")}
    assert compare.reasons(ours, theirs) == []


@pytest.mark.parametrize(
    "line,names",
    [
        ("acme-mcp serve --log-level info", {"acme-mcp"}),
        ("./bin/acme-mcp", {"acme-mcp"}),
        ("${PLUGIN_ROOT}/bin/acme-mcp.sh", {"acme-mcp"}),
        ("npx -y @acme/mcp-server@^1.2 --transport stdio", {"@acme/mcp-server"}),
        ("npx acme@latest dashboards", {"acme"}),
        ("uvx --from acme-tools==0.2 acme-mcp --port 80", {"acme-tools", "acme-mcp"}),
        (
            "uvx --from=git+https://github.com/Acme/tools@v1 acme-mcp",
            {"github.com/acme/tools", "acme-mcp"},
        ),
        ("docker run --rm -i -e ACME_URL --network host acme/mcp:1.0@sha256:ab", {"acme/mcp"}),
        ("python3 -m acme_mcp", {"acme_mcp"}),
        ("sh -c npx -y acme", {"acme"}),
        ("npx -y mcp-remote@1 https://mcp.acme.example/mcp/ --header x", {"mcp.acme.example/mcp"}),
        # a file that any plugin can have
        ("node ${PLUGIN_ROOT}/dist/index.js", set()),
        ("uv run --directory ${PLUGIN_ROOT} server.py", set()),
        ("npx -y", set()),
        ("cmd /c npx -y @acme/mcp", {"@acme/mcp"}),
        ("go run github.com/acme/mcp@latest", {"github.com/acme/mcp"}),
        ("java -jar /opt/acme.jar", {"acme"}),
        ("docker run -p 127.0.0.1:80:80 -p 8080:8080 acme/mcp", {"acme/mcp"}),
        ("uvx --isolated acme", {"acme"}),
        ("npx -- @acme/mcp", {"@acme/mcp"}),
        ("npx mcp-remote --allow-http http://mcp.acme.example/mcp", {"mcp.acme.example/mcp"}),
    ],
)
def test_a_command_names_what_it_starts(line, names):
    assert compare.server_names(command(line)) == names


@pytest.mark.parametrize(
    "url",
    [
        "https://not-setup/mcp",
        "http://localhost:3000/mcp",
        "http://127.0.0.1/mcp",
        "http://0.0.0.0:80/mcp",
        "http://[::1]/mcp",
        "https://[bad/mcp",
        "${ACME_URL}",
        "https://${user_config.mcp_url}/mcp",
        "https://${HOST:-localhost}/mcp",
    ],
)
def test_an_address_each_user_sets_names_no_server(url):
    assert compare.server_names({"type": "sse", "url": url}) == set()


def test_a_vendor_s_address_with_a_variable_names_its_server():
    one, other = ("https://${TENANT}.acme.example/mcp", "https://${ENV}.acme.example/mcp/")
    assert compare.address(one) == compare.address(other) == "$.acme.example/mcp"


UNREAD = {key: value for key, value in LISTED.items() if key != "skill_list"}


def test_a_record_without_its_skills_is_named_for_the_review():
    line = compare.line(OTHER, VALIDATION, {"tempo": UNREAD, "far": {**UNREAD, "skills": False}})
    end = "compare: `tempo` (its skills are not in the store yet)"
    assert line.endswith(end)


def test_the_pairs_of_the_store_are_printed(tmp_path, capsys):
    (tmp_path / ".store").mkdir()
    records = [LISTED, {**OTHER, "mcp": LISTED["mcp"]}, {**UNREAD, "name": "a-third", "path": "x"}]
    for record in records:
        (tmp_path / ".store" / f"{record['name']}.json").write_text(json.dumps(record))
    assert compare.main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "a-third and my-otel-plugin: the same MCP server; nearly the same description",
        "a-third and signal-desk: the same MCP server",
        "my-otel-plugin and signal-desk: the same MCP server",
        "a-third: its skills are not in the store yet",
        "3 records compared two by two",
    ]
    for name, content in (("derived", {"record": OTHER}), ("validation", VALIDATION)):
        (tmp_path / name).write_text(json.dumps(content))
    files = [str(tmp_path / "derived"), str(tmp_path / "validation")]
    assert compare.main(["--root", str(tmp_path), "--submission", *files]) == 0
    assert capsys.readouterr().out.startswith("compared with every record; close ones, ")


def test_skills_without_a_description_are_not_silent():
    validation = {**VALIDATION, "skill_list": [{"name": "x", "description": ""}, SKILLS[0]]}
    line = compare.line(OTHER, validation, {})
    assert line.endswith("compare: none; not compared, no description read: 1 of its 2 skills")


def test_the_admission_stops_on_a_close_record_the_comment_does_not_name(tmp_path, capsys):
    copy = {**OTHER, "skill_list": SKILLS}
    records = {
        "tempo": LISTED,
        "far": {**LISTED, "name": "far", "description": "x", "skill_list": [], "mcp": {}},
    }
    named = f"## Intake\n**Store**: {compare.line(copy, copy, records)}\n"
    empty = f"## Intake\n**Store**: {compare.line(copy, copy, {})}\n"
    assert compare.unnamed(copy, named, records) == []
    assert compare.unnamed(copy, empty, records) == ["tempo"]
    # an older comment has no such line; a note of the plugin's that looks like it is not it
    assert compare.unnamed(copy, "- **Store**: `tempo` (x)", records) == ["tempo"]
    assert compare.unnamed(OTHER, "", {"tempo": LISTED}) == []

    (tmp_path / ".store").mkdir()
    (tmp_path / ".store" / "my-otel-plugin.json").write_text(json.dumps(LISTED))
    (tmp_path / "record").write_text(json.dumps(copy))
    args = ["--root", str(tmp_path), "--admission", str(tmp_path / "record"), str(tmp_path / "c")]
    for comment, code in ((empty, 1), (named.replace("tempo", "my-otel-plugin"), 0)):
        (tmp_path / "c").write_text(comment)
        assert compare.main(args) == code
        assert ("does not name it" in capsys.readouterr().out) == bool(code)
