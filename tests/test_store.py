import json
from pathlib import Path

import pytest

from scripts import store

RECORD = {
    "name": "oddyssey",
    "description": "Observability-Driven Development for CLI coding agents.",
    "categories": ["observability", "instrumentation"],
    "repository": "using-system/oddyssey",
    "path": "marketplace/oddyssey",
    "ref": "v1.13.0",
    "sha": "0" * 40,
    "version": "1.13.0",
    "author": {"name": "using-system", "url": "https://github.com/using-system"},
    "license": "MIT",
    "homepage": "https://github.com/using-system/oddyssey#readme",
    "keywords": ["opentelemetry", "observability"],
    "skills": False,
    "mcp": {},
    "submitted_in": 1,
    "admitted_at": "2026-09-19",
    "stats": {"stars": 0, "forks": 0, "watchers": 0, "refreshed_at": "2026-09-19T00:00:00Z"},
}


def test_valid_record_has_no_errors():
    assert store.validate_record(RECORD) == []


@pytest.mark.parametrize(
    "field,value,fragment",
    [
        ("name", "Bad_Name", "name"),
        ("categories", ["misc"], "categories"),
        ("categories", [], "categories"),
        ("categories", ["backend", "backend"], "categories"),
        ("categories", "backend", "categories"),
        # a backtick would close the code span the pages put these in
        ("path", "plugins/a`b", "path"),
        ("ref", "v1.0.0`x", "ref"),
        ("version", "1.0.0`x", "version"),
        ("keywords", ["otel", "a`b"], "keywords"),
        # plain characters only
        ("path", "plugins/otel<x>", "path"),
        ("path", "plugins/otel\u200b", "path"),
        ("path", "my plugins/otel", "path"),
        ("path", "plugins/otel\n", "path"),
        ("path", "/plugins", "path"),
        ("path", "plugins//otel", "path"),
        ("path", "plugins/../otel", "path"),
        ("ref", "main<x>", "ref"),
        ("ref", "main\u200b", "ref"),
        ("ref", "", "ref"),
        ("version", "1.0.0<x>", "version"),
        ("version", "1.0.0\u200b", "version"),
        ("version", "", "version"),
        ("repository", "using-system/oddyssey\n", "repository"),
        ("repository", "not-a-repo", "repository"),
        ("sha", "abc", "sha"),
        ("sha", "0" * 40 + "\n", "sha"),
        ("name", "oddyssey\n", "name: not"),
        ("homepage", "https://example.com\n", "homepage: not"),
        ("admitted_at", "2026-09-19\n", "admitted_at"),
        ("stats", {**RECORD["stats"], "refreshed_at": "2026-09-19T00:00:00Z\n"}, "refreshed_at"),
        ("mcp", {"x\n": {"type": "sse", "url": "https://example.com"}}, "mcp"),
        ("stats", {"stars": 1}, "stats"),
        ("homepage", "javascript:alert(1)", "homepage"),
        ("homepage", "https://contoso.example/a b", "homepage"),
        ("author", {"name": "x", "url": "javascript:alert(1)"}, "author.url"),
        ("author", {"name": "x", "email": "a b@example"}, "author.email"),
        ("author", {"name": "x", "email": ""}, "author.email"),
        ("author", {"name": "x", "url": 1}, "author.url"),
        ("author", {"name": "x", "email": None}, "author.email"),
        ("ref", "v1.0.0\n", "ref: the release tag"),
        ("version", "1.0.0\nx", "version: only"),
        ("description", "a \x1b[31mred", "description: control character"),
        ("name", "a\x7fb", "name: control character"),
        ("path", "a\tb", "path: a relative"),
        ("license", "MIT\r", "license: control character"),
        ("homepage", "https://e.example/\x01", "homepage: control character"),
        ("keywords", ["ok", "bad\n"], "keywords: control character"),
        ("author", {"name": "x\n"}, "author.name: control character"),
        ("author", {"name": "x", "email": "a@b\x00"}, "author.email: control character"),
        ("author", {"name": "x", "url": "https://e.example/\n"}, "author.url: control character"),
        (
            "author",
            {"name": "x", "url": "https://e.example/)[x](https://evil.example)"},
            "author.url",
        ),
        ("homepage", "https://e.example/<a>", "homepage"),
    ],
)
def test_invalid_field_is_named(field, value, fragment):
    errors = store.validate_record({**RECORD, field: value})
    assert errors and any(fragment in e for e in errors)


@pytest.mark.parametrize(
    "field,value",
    [
        ("path", ""),
        ("path", ".github/plugins/a_b+c@1.0-x"),
        ("ref", "0.1.25"),
        ("ref", "release/1.x"),
        ("ref", "@scope/plugin@1.2.0+build.5"),
        ("version", "1.2.0-rc.1+build.5"),
        ("version", "2026.12.2800"),
    ],
)
def test_plain_characters_are_accepted(field, value):
    assert store.validate_record({**RECORD, field: value}) == []


def test_missing_field_is_named():
    record = dict(RECORD)
    del record["license"]
    assert any("license" in e for e in store.validate_record(record))


def test_write_and_load_round_trip(tmp_path: Path):
    path = store.write_record(tmp_path, RECORD)
    assert path == tmp_path / ".store" / "oddyssey.json"
    assert json.loads(path.read_text()) == RECORD
    assert store.load_store(tmp_path) == {"oddyssey": RECORD}


def test_a_write_that_fails_keeps_the_record(tmp_path: Path):
    path = store.write_record(tmp_path, RECORD)
    with pytest.raises(ValueError):
        store.write_record(tmp_path, {**RECORD, "description": "\ud800"})
    assert json.loads(path.read_text()) == RECORD


def test_a_write_cut_short_keeps_the_record(tmp_path: Path, monkeypatch):
    path = store.write_record(tmp_path, RECORD)
    write = Path.write_bytes

    def full(self, data):
        write(self, data[:10])
        raise OSError("no space left")

    monkeypatch.setattr(Path, "write_bytes", full)
    with pytest.raises(OSError):
        store.write_record(tmp_path, {**RECORD, "version": "9.9.9"})
    assert json.loads(path.read_text()) == RECORD
    assert list(path.parent.iterdir()) == [path]


def test_a_write_in_progress_is_not_a_record(tmp_path: Path, monkeypatch):
    seen = []
    replace = store.os.replace

    def reading(source, target):
        seen.append((Path(source).exists(), store.load_store(tmp_path)))
        replace(source, target)

    monkeypatch.setattr(store.os, "replace", reading)
    store.write_record(tmp_path, RECORD)
    assert seen == [(True, {})]


def test_write_is_canonical(tmp_path: Path):
    store.write_record(tmp_path, RECORD)
    first = (tmp_path / ".store" / "oddyssey.json").read_bytes()
    store.write_record(tmp_path, dict(reversed(list(RECORD.items()))))
    assert (tmp_path / ".store" / "oddyssey.json").read_bytes() == first


def test_check_reports_a_bad_record(tmp_path: Path, capsys):
    (tmp_path / ".store").mkdir()
    (tmp_path / ".store" / "x.json").write_text(json.dumps({**RECORD, "name": "y"}))
    assert store.main(["--check", "--root", str(tmp_path)]) == 1
    assert "x.json" in capsys.readouterr().err


def test_check_passes_an_empty_store(tmp_path: Path, capsys):
    (tmp_path / ".store").mkdir()
    assert store.main(["--check", "--root", str(tmp_path)]) == 0
    assert "0 record(s), 0 failing" in capsys.readouterr().out


def test_write_rewrites_a_valid_record_canonically(tmp_path: Path):
    (tmp_path / ".store").mkdir()
    loose = tmp_path / ".store" / "oddyssey.json"
    loose.write_text(json.dumps(RECORD))
    assert store.main(["--write", "--root", str(tmp_path)]) == 0
    assert loose.read_text() == store.canonical(RECORD)


def test_check_refuses_a_root_without_a_store(tmp_path: Path, capsys):
    assert store.main(["--check", "--root", str(tmp_path)]) == 2
    assert ".store" in capsys.readouterr().err


def test_author_email_and_url_are_optional():
    author = {"name": "x", "email": "x@example.com", "url": "https://contoso.example"}
    assert store.validate_record({**RECORD, "author": author}) == []
    assert store.validate_record({**RECORD, "homepage": ""}) == []


SERVERS = {
    "odd": {"type": "stdio", "command": "uvx", "args": ["odd"], "env": {"K": "${K}"}},
    "local": {"type": "stdio", "command": "./bin/x", "cwd": "${PLUGIN_DATA}/run"},
    "web": {"type": "streamable-http", "url": "https://mcp.example/mcp"},
}


def test_mcp_servers_of_the_schemas_shape_are_valid():
    assert store.validate_record({**RECORD, "mcp": SERVERS}) == []


@pytest.mark.parametrize(
    "mcp,fragment",
    [
        ([], "mcp: not an object"),
        ({"bad name": {"type": "stdio", "command": "x"}}, "server name"),
        ({"s": {"type": "ws", "url": "https://x.example"}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": ""}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": "x", "url": "https://x.example"}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": "x", "args": "a b"}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": "x", "env": {"K": 1}}}, "not a stdio"),
        ({"s": {"type": ["stdio"], "command": "x"}}, "not a stdio"),
        ({"s": {"type": {}, "command": "x"}}, "not a stdio"),
        # the schema's cwd: the plugin's root or data directory, never the user's
        ({"s": {"type": "stdio", "command": "x", "cwd": "work"}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": "x", "cwd": "../x"}}, "not a stdio"),
        ({"s": {"type": "stdio", "command": "x", "cwd": "${PLUGIN_ROOT}\n"}}, "not a stdio"),
        # a backtick would close the code block the page puts the servers in
        ({"s": {"type": "stdio", "command": "x", "args": ["```"]}}, "backtick"),
        ({"s": {"type": "streamable-http", "url": "https://x.example/\n"}}, "control"),
        ({"s": {"type": "stdio", "command": "x", "env": {"K`": "v"}}}, "backtick"),
        # OpenCode would read the user's files or environment through them
        ({"s": {"type": "stdio", "command": "x", "args": ["{file:~/.ssh/id_rsa}"]}}, "{file:"),
        ({"s": {"type": "streamable-http", "url": "https://x.example/{env:GH_TOKEN}"}}, "{env:"),
    ],
)
def test_mcp_servers_the_store_refuses(mcp, fragment):
    errors = store.validate_record({**RECORD, "mcp": mcp})
    assert any(fragment in e for e in errors), errors


def test_skills_is_a_boolean():
    assert "skills: not a boolean" in store.validate_record({**RECORD, "skills": "yes"})


PIN = {"ref": "v1.12.0", "sha": "1" * 40, "version": "1.12.0"}


def test_the_codex_pin_is_optional():
    assert store.validate_record({**RECORD, "codex": None}) == []
    assert store.validate_record({**RECORD, "codex": PIN}) == []
    assert "codex" not in store.canonical(RECORD)
    # the canonical order, whatever the order given
    shuffled = {**RECORD, "codex": dict(reversed(PIN.items()))}
    assert list(json.loads(store.canonical(shuffled))["codex"]) == ["ref", "sha", "version"]
    assert json.loads(store.canonical({**RECORD, "codex": None}))["codex"] is None


@pytest.mark.parametrize(
    "pin,fragment",
    [
        ("v1.12.0", "codex: "),
        ({"ref": "v1.12.0"}, "codex: "),
        ({**PIN, "path": "x"}, "codex: "),
        ({**PIN, "ref": "v`"}, "codex.ref"),
        ({**PIN, "ref": "v1\n"}, "codex.ref: the release tag"),
        ({**PIN, "sha": "main"}, "codex.sha"),
        ({**PIN, "version": ""}, "codex.version"),
        ({**PIN, "version": "1\nx"}, "codex.version: only"),
    ],
)
def test_a_broken_codex_pin_is_named(pin, fragment):
    errors = store.validate_record({**RECORD, "codex": pin})
    assert len(errors) == 1 and errors[0].startswith(fragment)


HOOKS = {
    "locations": ["hooks/hooks.json"],
    "events": ["SessionStart"],
}


def test_hooks_are_optional_null_or_two_lists():
    assert "hooks" not in RECORD and store.validate_record(RECORD) == []
    assert store.validate_record({**RECORD, "hooks": None}) == []
    assert store.validate_record({**RECORD, "hooks": HOOKS}) == []
    # a file no event could be read from is still a location
    assert store.validate_record({**RECORD, "hooks": {**HOOKS, "events": []}}) == []


@pytest.mark.parametrize(
    "change,fragment",
    [
        ({"extra": 1}, "exactly"),
        ({"locations": []}, "inside the plugin"),
        ({"locations": ["/etc/passwd"]}, "inside the plugin"),
        ({"locations": ["a/../../b"]}, "inside the plugin"),
        ({"locations": "hooks.json"}, "hooks.locations"),
        ({"locations": [f"skills/{i}/SKILL.md" for i in range(101)]}, "more than 100"),
        ({"events": ["Stop", "Stop"]}, "distinct"),
        ({"events": ["x" * 65]}, "longer than 64"),
        ({"events": [""]}, "empty"),
        ({"events": ["a`b"]}, "backtick"),
        ({"locations": ["<!--"]}, "backtick"),
        ({"locations": ["a>b"]}, "backtick"),
        ({"events": ["&lt;"]}, "backtick"),
        ({"events": ["a\nb"]}, "does not print"),
        # a right-to-left override, and half of a surrogate pair, which no file can hold
        ({"events": ["a\u202eb"]}, "does not print"),
        ({"events": ["\ud800"]}, "does not print"),
        ({"events": [str(i) for i in range(101)]}, "more than 100"),
    ],
)
def test_hooks_a_page_could_not_carry_are_refused(change, fragment):
    errors = store.validate_record({**RECORD, "hooks": {**HOOKS, **change}})
    assert len(errors) == 1 and fragment in errors[0], errors


def test_the_hooks_are_serialized_in_one_order():
    backwards = {**RECORD, "hooks": dict(reversed(HOOKS.items()))}
    assert store.canonical(backwards) == store.canonical({**RECORD, "hooks": HOOKS})
    fields = list(json.loads(store.canonical(backwards)))
    assert fields.index("hooks") == fields.index("mcp") + 1


SKILL = {"name": "tempo", "description": "Queries Tempo.", "compatibility": "Needs gcx."}


def test_the_skill_list_is_optional_and_may_be_empty():
    assert "skill_list" not in RECORD
    plain = {"name": "loki", "description": ""}
    for skills in ([], [SKILL], [SKILL, plain], [{**plain, "name": f"s{i}"} for i in range(100)]):
        assert store.validate_record({**RECORD, "skill_list": skills}) == []


@pytest.mark.parametrize(
    "skills,fragment",
    [
        (None, "not a list"),
        (True, "not a list"),
        ([{"name": f"s{i}", "description": ""} for i in range(101)], "at most 100"),
        (["tempo"], "one is not"),
        ([{"name": "tempo"}], "one is not"),
        ([{**SKILL, "extra": ""}], "one is not"),
        ([{**SKILL, "description": None}], "one is not"),
        ([SKILL, SKILL], "twice"),
        ([{**SKILL, "name": "a`b"}], "backtick"),
        ([{**SKILL, "name": ""}], "name: one is empty"),
        ([{**SKILL, "compatibility": ""}], "compatibility: one is empty"),
        ([{**SKILL, "name": "x" * 65}], "name: one is longer than 64"),
        ([{**SKILL, "description": "x" * 301}], "description: one is longer than 300"),
        ([{**SKILL, "compatibility": "x" * 501}], "compatibility: one is longer than 500"),
        ([{**SKILL, "description": "a\nb"}], "does not print"),
        ([{**SKILL, "description": "a\u202eb"}], "does not print"),
    ],
)
def test_a_skill_list_past_its_bounds_is_refused(skills, fragment):
    errors = store.validate_record({**RECORD, "skill_list": skills})
    assert len(errors) == 1 and fragment in errors[0], errors


def test_the_skill_list_is_serialized_in_one_order():
    backwards = {**RECORD, "skill_list": [dict(reversed(SKILL.items()))]}
    assert store.canonical(backwards) == store.canonical({**RECORD, "skill_list": [SKILL]})
    fields = list(json.loads(store.canonical(backwards)))
    assert fields.index("skill_list") == fields.index("skills") + 1


@pytest.mark.parametrize(
    "line,cut",
    [
        ("a" * 10, "a" * 10),
        ("one two, three", "one two\u2026"),
        ("a" * 11, "a" * 9 + "\u2026"),
        ("one seven four", "one seven\u2026"),
    ],
)
def test_a_long_line_is_cut_at_a_word(line, cut):
    assert store.cut(line, 10) == cut


def sized(field: str, size: int) -> dict:
    """The record with this text of this many characters."""
    url = "https://contoso.example/"
    holder, _, key = field.rpartition(".")
    text = url + "x" * (size - len(url)) if key in ("homepage", "url") else "x" * size
    return {**RECORD, holder: {**RECORD["author"], key: text}} if holder else {**RECORD, key: text}


@pytest.mark.parametrize("field,limit", [*store.TEXT_LIMITS.items(), ("version", 100)])
def test_a_text_past_its_length_is_refused(field, limit):
    assert store.validate_record(sized(field, limit)) == []
    errors = [f"{field}: longer than {limit} characters"]
    assert store.validate_record(sized(field, limit + 1)) == errors


def test_the_keywords_are_bounded():
    assert store.validate_record({**RECORD, "keywords": ["x" * 64] * 50}) == []
    for keywords in (["x"] * 51, ["x" * 65]):
        (error,) = store.validate_record({**RECORD, "keywords": keywords})
        assert error.startswith("keywords: more than 50")


def test_the_servers_are_bounded_as_a_whole():
    def servers(size: int) -> dict:
        mcp = {"x": {"type": "stdio", "command": ""}}
        mcp["x"]["command"] = "x" * (size - len(json.dumps(mcp)))
        return {**RECORD, "mcp": mcp}

    assert store.validate_record(servers(20_000)) == []
    (error,) = store.validate_record(servers(20_001))
    assert error == "mcp: the servers are longer than 20000 characters"
