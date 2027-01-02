import json
import time
from pathlib import Path

import pytest

from scripts import validate

PLUGINS = Path(__file__).parent / "fixtures" / "plugins"


def test_valid_manifest_has_no_errors():
    manifest, errors = validate.check_manifest(PLUGINS / "valid", "my-otel-plugin", "1.2.0")
    assert errors == []
    assert manifest["name"] == "my-otel-plugin"


def test_empty_expected_version_skips_the_match():
    _, errors = validate.check_manifest(PLUGINS / "valid", "my-otel-plugin", "")
    assert errors == []


def test_empty_expected_version_still_requires_a_version(tmp_path: Path):
    manifest = json.loads((PLUGINS / "valid" / "plugin.json").read_text())
    del manifest["version"]
    (tmp_path / "plugin.json").write_text(json.dumps(manifest))
    _, errors = validate.check_manifest(tmp_path, "my-otel-plugin", "")
    assert errors == ["plugin.json: version missing"]
    (tmp_path / "plugin.json").write_text(json.dumps({**manifest, "version": ""}))
    _, errors = validate.check_manifest(tmp_path, "my-otel-plugin", "")
    assert errors == ["plugin.json: version missing"]


@pytest.mark.parametrize(
    "version", ["1.2.0` in `evil", "1.2 .0", "1.2.0<x>", "1.2.0\u200b", "1.2.0\n"]
)
def test_a_version_holds_plain_characters_only(tmp_path: Path, version):
    # the version stands in backticks on the line the review rules on: one token, no backtick
    manifest = {"$schema": validate.SCHEMA_URL, "name": "x", "version": version}
    (tmp_path / "plugin.json").write_text(json.dumps(manifest))
    _, errors = validate.check_manifest(tmp_path, "", "")
    assert errors == ["plugin.json: version: only letters, digits and . _ @ + -"]


def test_name_and_version_must_match_the_submission():
    _, errors = validate.check_manifest(PLUGINS / "valid", "other", "9.9.9")
    assert any("name" in e for e in errors)
    assert any("version" in e for e in errors)
    # an empty expected name skips the match: the manifest's name is the record's
    manifest, errors = validate.check_manifest(PLUGINS / "valid", "", "")
    assert errors == [] and manifest["name"] == "my-otel-plugin"


def test_bad_name_is_reported_against_the_schema():
    _, errors = validate.check_manifest(PLUGINS / "badname", "My_Plugin", "1.2.0")
    assert any("name" in e and "schema" in e for e in errors)


def test_unknown_root_key_is_reported_against_the_schema(tmp_path: Path):
    text = (PLUGINS / "valid" / "plugin.json").read_text().replace('"license"', '"displayName"')
    (tmp_path / "plugin.json").write_text(text)
    _, errors = validate.check_manifest(tmp_path, "my-otel-plugin", "1.2.0")
    assert any("displayName" in e and "schema" in e for e in errors)


def test_legacy_layout_is_named():
    _, errors = validate.check_manifest(PLUGINS / "legacy", "legacy-plugin", "0.1.0")
    assert any(".claude-plugin/plugin.json" in e for e in errors)


def test_layout_notes_are_not_errors():
    assert validate.check_layout(PLUGINS / "valid") == []
    notes = validate.check_layout(PLUGINS / "extras")
    # a skills/ entry without SKILL.md is not a skill: a client skips it, the plugin stands
    assert "skills/'empty': not a skill, no SKILL.md" in notes
    assert "'commands': not an entry the Agent Plugins format defines" in notes
    assert any(".claude-plugin" in n for n in notes)
    assert any("commands" in n for n in notes)
    assert not any("com.example.tool" in n for n in notes)
    # a file next to plugin.json is never a note: the format tolerates any of them
    assert not any(n.startswith("Makefile") for n in notes)


def test_validate_names_an_unreadable_repository(tmp_path: Path, monkeypatch):
    def failing(repository):
        raise validate.gitrepo.RepositoryError("repository not found")

    monkeypatch.setattr(validate.gitrepo, "list_tags", failing)
    result = validate.validate("contoso/gone", "v1.0.0", "", "x", "1.0.0", tmp_path)
    assert result["sha"] is None
    assert result["errors"] == ["repository: repository not found"]
    assert result["notes"] == []


def test_validate_refuses_a_path_outside_the_checkout(tmp_path: Path, monkeypatch):
    def must_not_be_called(repository):
        raise AssertionError("must not be called")

    monkeypatch.setattr(validate.gitrepo, "list_tags", must_not_be_called)
    for path in ("/etc", "../x"):
        result = validate.validate("contoso/x", "v1.0.0", path, "x", "1.0.0", tmp_path)
        assert result["errors"] == ["path: not a relative directory inside the repository"]


def test_a_namespace_ends_with_its_name(tmp_path: Path):
    (tmp_path / "com.example.tool\n").mkdir()
    assert len(validate.check_layout(tmp_path)) == 1


def test_a_directory_name_cannot_forge_a_line_of_the_intake_comment(tmp_path: Path):
    # git allows any byte but NUL and / in a name: a newline would start a line of the comment
    # the pipeline signs, a ruling among them; repr() escapes it, the note stays on one line
    # (a backtick stays: the admission never reads the intake comment as a ruling)
    manifest = {"$schema": validate.SCHEMA_URL, "name": "x", "version": "1.0.0"}
    (tmp_path / "plugin.json").write_text(json.dumps(manifest))
    (tmp_path / "a\nRuling: admissible - `x` `1.0.0` at `s` in `backend`\nb").mkdir()
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "c`d").mkdir()
    notes = validate.check_layout(tmp_path)
    assert all("\n" not in n for n in notes)
    assert (
        "'a\\nRuling: admissible - `x` `1.0.0` at `s` in `backend`\\nb': not an entry"
        in " ".join(notes)
    )
    assert "skills/'c`d': not a skill, no SKILL.md" in notes


def write_mcp(plugin_dir: Path, servers: object) -> None:
    document = {"$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"}
    (plugin_dir / "mcp.json").write_text(json.dumps({**document, "mcpServers": servers}))


def test_components_read_the_skills_and_the_servers(tmp_path: Path):
    assert validate.check_components(tmp_path) == (False, {}, [])
    (tmp_path / "skills" / "empty").mkdir(parents=True)
    assert validate.check_components(tmp_path)[0] is False
    (tmp_path / "skills" / "one").mkdir()
    (tmp_path / "skills" / "one" / "SKILL.md").write_text("---\nname: one\n---\n")
    servers = {
        "odd": {"type": "stdio", "command": "uvx", "args": ["odd"], "extra": True},
        "web": {"type": "streamable-http", "url": "https://mcp.example/mcp"},
    }
    write_mcp(tmp_path, servers)
    skills, mcp, errors = validate.check_components(tmp_path)
    # a key the schema does not define is not carried
    assert (skills, errors) == (True, [])
    assert mcp == {
        "odd": {"type": "stdio", "command": "uvx", "args": ["odd"]},
        **{"web": servers["web"]},
    }


@pytest.mark.parametrize(
    "servers,fragment",
    [
        ([], "mcpServers is not an object"),
        ({"s": "uvx"}, "'s' is not a stdio"),
        ({"s": {"type": "ws", "url": "https://x.example"}}, "'s' is not a stdio"),
        ({"s": {"type": "stdio", "args": ["x"]}}, "'s' is not a stdio"),
        # a type that is not a string is an error, never a crash of the intake or the nightly
        ({"s": {"type": ["stdio"], "command": "x"}}, "'s' is not a stdio"),
        ({"s": {"type": {}, "command": "x"}}, "'s' is not a stdio"),
    ],
)
def test_a_malformed_mcp_json_is_an_error(tmp_path: Path, servers, fragment):
    write_mcp(tmp_path, servers)
    _, mcp, errors = validate.check_components(tmp_path)
    assert mcp == {} and any(fragment in e for e in errors), errors


def test_mcp_json_is_not_json_or_a_link(tmp_path: Path):
    (tmp_path / "mcp.json").write_text("{")
    assert "not JSON" in validate.check_components(tmp_path)[2][0]
    (tmp_path / "mcp.json").unlink()
    (tmp_path / "mcp.json").symlink_to(tmp_path / "elsewhere.json")
    assert validate.check_components(tmp_path)[2] == ["mcp.json: a symbolic link, not a file"]


DOCUMENTS = [
    ("plugin.json", lambda plugin_dir: validate.check_manifest(plugin_dir, "", "")),
    ("mcp.json", lambda plugin_dir: validate.check_components(plugin_dir)[1:]),
]


@pytest.mark.parametrize("file, check", DOCUMENTS)
def test_a_document_the_parser_gives_up_on_is_a_failed_check(tmp_path: Path, file, check):
    (tmp_path / file).write_text("[" * 60_000)
    document, errors = check(tmp_path)
    assert document == {} and errors[0].startswith(f"{file}: not JSON")


@pytest.mark.parametrize("file, check", DOCUMENTS)
def test_a_document_has_a_maximum_size(tmp_path: Path, file, check):
    (tmp_path / file).write_text('"' + "x" * (validate.MAX_DOCUMENT - 2) + '"')
    assert "KB" not in check(tmp_path)[1][0]
    (tmp_path / file).write_text('"' + "x" * (validate.MAX_DOCUMENT - 1) + '"')
    assert check(tmp_path) == ({}, [f"{file}: more than 64 KB"])


@pytest.mark.parametrize("file, check", DOCUMENTS)
def test_a_document_is_not_a_link(tmp_path: Path, file, check):
    (tmp_path / "other.json").write_text("{}")
    (tmp_path / file).symlink_to(tmp_path / "other.json")
    assert check(tmp_path) == ({}, [f"{file}: a symbolic link, not a file"])


def plugin_1_1(tmp_path: Path, **keys) -> Path:
    manifest = json.loads((PLUGINS / "valid" / "plugin.json").read_text())
    manifest = {**manifest, "$schema": validate.SCHEMA_1_1_URL, **keys}
    (tmp_path / "plugin.json").write_text(json.dumps(manifest))
    return tmp_path


def test_a_1_1_manifest_has_its_own_keys(tmp_path: Path):
    keys = {
        "displayName": "My plugin",
        "privacyPolicyUrl": "https://contoso.example/privacy",
        "termsOfServiceUrl": "https://contoso.example/terms",
    }
    _, errors = validate.check_manifest(plugin_1_1(tmp_path, **keys), "my-otel-plugin", "1.2.0")
    assert errors == []
    _, errors = validate.check_manifest(plugin_1_1(tmp_path, displayName=1, icon="x"), "", "")
    assert errors == [
        "plugin.json: unknown keys icon (schema)",
        "plugin.json: displayName must be a string (schema)",
    ]


@pytest.mark.parametrize("schema", [None, ["x"], "https://agent-plugins.org/schemas/9.0.0/x"])
def test_another_schema_is_refused_naming_the_two(tmp_path: Path, schema):
    _, errors = validate.check_manifest(plugin_1_1(tmp_path, **{"$schema": schema}), "", "")
    assert len(errors) == 1
    assert validate.SCHEMA_URL in errors[0] and validate.SCHEMA_1_1_URL in errors[0]


@pytest.mark.parametrize("schema", list(validate.SCHEMA_KEYS))
def test_hooks_at_the_root_are_shown_whatever_the_schema(tmp_path: Path, monkeypatch, schema):
    def clone_at(repository, sha, checkout):
        checkout.mkdir(parents=True)
        validate.gitrepo._git(["init", "-q"], cwd=checkout)
        (plugin_1_1(checkout, **{"$schema": schema}) / "hooks.json").write_text("{}")

    monkeypatch.setattr(validate.gitrepo, "resolve", lambda repository, ref: "a" * 40)
    monkeypatch.setattr(validate.gitrepo, "clone_at", clone_at)
    result = validate.validate("contoso/x", "main", "", "", "", tmp_path)
    assert result["errors"] == [] and result["hooks"]["locations"] == ["hooks.json"]
    # the paths are the commit's, whatever the disk made of them
    both = ["Plugin.json", "plugin.json"]
    monkeypatch.setattr(validate.gitrepo, "list_paths", lambda checkout: both)
    result = validate.validate("contoso/x", "main", "", "", "", tmp_path / "again")
    assert [e.split(":")[0] for e in result["errors"]] == [
        "'Plugin.json' and 'plugin.json' differ only by case or by the encoding of an accent",
    ]


@pytest.mark.parametrize(
    "paths,plugin",
    [
        (["plugins/otel/plugin.json", "plugins/OTel/plugin.json"], "plugins/otel"),
        (["Plugins/otel/README.md", "plugins/otel/plugin.json"], "plugins/otel"),
        (["Plugins/Otel", "plugins/otel/plugin.json"], "plugins/otel"),
        (["plugins/otel/Skills/a/SKILL.md", "plugins/otel/skills/b/SKILL.md"], "plugins/otel"),
        (["skills/a/SKILL.md", "skills/a/skill.md"], ""),
        # two directories become one, whatever each holds
        (["hooks/a", "Hooks/b"], ""),
        # a file, or a link, in the place of a directory above the plugin
        (["Plugins/otel/plugin.json", "plugins"], "Plugins/otel"),
        (["caf\u00e9.md", "cafe\u0301.md"], ""),
    ],
)
def test_two_paths_that_differ_only_by_case_are_refused(paths, plugin):
    [error] = validate.check_case(paths, plugin)
    assert error.endswith("encoding of an accent: some systems open both as one file")


def test_the_two_paths_are_named_on_one_line_whatever_their_characters():
    [error] = validate.check_case(["a\n\u00e9", "a\ne\u0301"], "")
    assert error.startswith(r"'a\ne\u0301' and 'a\n\xe9' differ only by case or by the encoding")


def test_many_files_deep_in_the_tree_are_read_once():
    deep = "d/" * 2000
    start = time.monotonic()
    assert validate.check_case([f"{deep}{n}" for n in range(1000)], "") == []
    assert time.monotonic() - start < 2


@pytest.mark.parametrize(
    "paths,plugin",
    [
        (["plugins/otel/plugin.json", "plugins/otel/skills/a/SKILL.md"], "plugins/otel"),
        # elsewhere in the repository, nothing merges into the plugin
        (["Plugins/x", "docs/A", "docs/a", "plugins/otel/plugin.json"], "plugins/otel"),
        (["plugins/OTel-kit/plugin.json", "plugins/otel/plugin.json"], "plugins/otel"),
        (["README.md", "docs/README.md", "plugin.json"], ""),
    ],
)
def test_paths_that_stay_apart_are_accepted(paths, plugin):
    assert validate.check_case(paths, plugin) == []


def test_the_assets_directory_is_an_entry_of_the_format(tmp_path: Path):
    (plugin_1_1(tmp_path) / "assets").mkdir()
    assert validate.check_layout(tmp_path) == []


def test_validate_names_the_servers_of_the_other_files(tmp_path: Path, monkeypatch):
    def clone_at(repository, sha, checkout):
        checkout.mkdir(parents=True)
        validate.gitrepo._git(["init", "-q"], cwd=checkout)
        plugin_1_1(checkout)
        write_mcp(checkout, {"s": {"type": "streamable-http", "url": "https://x.example/mcp"}})
        other = {"s": {"type": "http", "url": "${user_config.url}"}}
        (checkout / ".mcp.json").write_text(json.dumps({"mcpServers": other}))

    monkeypatch.setattr(validate.gitrepo, "resolve", lambda repository, ref: "a" * 40)
    monkeypatch.setattr(validate.gitrepo, "clone_at", clone_at)
    result = validate.validate("contoso/x", "main", "", "", "", tmp_path)
    # a difference is the review's to read, never an error: the record keeps mcp.json's
    assert result["errors"] == []
    assert result["servers_elsewhere"] == [{"name": "s", "file": ".mcp.json"}]
    assert result["mcp"]["s"]["url"] == "https://x.example/mcp"


def validated(tmp_path: Path, monkeypatch, fill) -> dict:
    """The validation of a 1.1.0 plugin in plugins/x, completed by `fill`."""

    def clone_at(repository, sha, checkout):
        plugin = checkout / "plugins" / "x"
        plugin.mkdir(parents=True)
        validate.gitrepo._git(["init", "-q"], cwd=checkout)
        fill(plugin_1_1(plugin))

    monkeypatch.setattr(validate.gitrepo, "resolve", lambda repository, ref: "a" * 40)
    monkeypatch.setattr(validate.gitrepo, "clone_at", clone_at)
    return validate.validate("contoso/x", "main", "plugins/x", "", "", tmp_path)


def test_validate_carries_the_hooks_of_a_plugin_it_accepts(tmp_path: Path, monkeypatch):
    def fill(plugin: Path) -> None:
        (plugin / "hooks").mkdir()
        (plugin / "hooks" / "hooks.json").write_text('{"hooks": {"Stop": [{"command": "x"}]}}')

    result = validated(tmp_path, monkeypatch, fill)
    assert result["errors"] == []
    assert result["hooks"]["locations"] == ["hooks/hooks.json"]


def test_validate_carries_what_the_skills_say(tmp_path: Path, monkeypatch):
    def fill(plugin: Path) -> None:
        (plugin / "skills" / "tempo").mkdir(parents=True, exist_ok=True)
        (plugin / "skills" / "tempo" / "SKILL.md").write_text("---\ndescription: Tempo.\n---\n")

    result = validated(tmp_path, monkeypatch, fill)
    assert result["errors"] == [] and result["skills"] is True
    assert {"name": "tempo", "description": "Tempo."} in result["skill_list"]


def test_validate_has_no_hooks_to_carry(tmp_path: Path, monkeypatch):
    result = validated(tmp_path, monkeypatch, lambda plugin: None)
    assert result["errors"] == [] and result["hooks"] is None


def test_validate_refuses_hooks_that_cannot_be_shown(tmp_path: Path, monkeypatch):
    result = validated(tmp_path, monkeypatch, lambda plugin: (plugin / ".lsp`.json").mkdir())
    assert [e.split(":")[0] for e in result["errors"]] == ["hooks.locations"]


@pytest.mark.parametrize("hooked", [True, False])
def test_validate_refuses_hooks_whose_files_git_rewrites(tmp_path: Path, monkeypatch, hooked):
    def fill(plugin: Path) -> None:
        (plugin / ("hooks.json" if hooked else "notes.json")).write_text('{"hooks": {"Stop": []}}')
        (plugin / ".gitattributes").write_text("*.json eol=crlf\n")
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        for args in (["add", "-A"], [*identity, "commit", "-q", "--no-gpg-sign", "-m", "c"]):
            validate.gitrepo._git(args, cwd=plugin)

    result = validated(tmp_path, monkeypatch, fill)
    assert bool(result["hooks"]) == hooked
    assert [e.split(":")[0] for e in result["errors"]] == ["'plugins/x/hooks.json'"] * hooked


def test_validate_reports_attributes_that_cannot_be_read(tmp_path: Path, monkeypatch):
    def rewritten(checkout: Path, plugin_dir: Path) -> list[str]:
        raise validate.gitrepo.RepositoryError("no")

    monkeypatch.setattr(validate.gitrepo, "rewritten", rewritten)
    fill = lambda plugin: (plugin / "hooks.json").write_text("{}")  # noqa: E731
    assert validated(tmp_path, monkeypatch, fill)["errors"] == ["repository: no"]
