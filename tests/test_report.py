import json
from pathlib import Path

import pytest

from scripts import report, smoke, store

CANDIDATE = {
    "repository": "contoso/my-otel-plugin",
    "path": "",
    "submitted_in": 7,
    "ref": "v1.2.0",
    "sha": "1" * 40,
}
VALIDATION = {
    "sha": "1" * 40,
    "manifest": {
        "name": "my-otel-plugin",
        "version": "1.2.0",
        "homepage": "https://contoso.example/plugin",
    },
    "skill_list": [],
    "errors": [],
    "notes": ["commands: not an entry the Agent Plugins format defines"],
}
RECORD = {
    "name": "my-otel-plugin",
    "description": "d",
    "repository": "contoso/my-otel-plugin",
    "path": "",
    "ref": "v1.2.0",
    "sha": "1" * 40,
    "version": "1.2.0",
    "author": {"name": "Contoso"},
    "license": "Apache-2.0",
    "homepage": "https://contoso.example/plugin",
    "keywords": ["opentelemetry"],
    "skills": False,
    "mcp": {},
    "submitted_in": 7,
}
DERIVED = {"record": RECORD, "errors": [], "from_repository": []}
SMOKE = {
    "copilot": {"status": "pass", "output": "ok"},
    "claude": {"status": "pass", "output": "ok"},
}


def test_green_report_carries_the_derived_record_in_store_order():
    body, verdict = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    assert verdict == "format-ok"
    block = body.split(report.CANDIDATE_MARK, 1)[1].split(" -->", 1)[0]
    candidate = json.loads(block)
    assert list(candidate) == [
        f for f in store.FIELDS if f not in ("categories", "admitted_at", "stats", *store.OPTIONAL)
    ]
    assert candidate == RECORD
    assert "**Plugin at `v1.2.0`**: pass (commit `" + "1" * 40 + "`)" in body
    assert "**Record**: every field from plugin.json" in body
    assert "Notes (informational)" in body and "commands:" in body


def test_green_report_states_the_facts_the_review_reads_in_backticks():
    # the review rules on the visible text, never on the block: the facts it rules on stand
    # there, in backticks, the full sha included
    body, _ = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    sha = "1" * 40
    plugin = "**Plugin**: `my-otel-plugin` `1.2.0` of `contoso/my-otel-plugin` path "
    assert f"{plugin}`/` at `{sha}`" in body.splitlines()
    candidate = {**CANDIDATE, "path": "plugins/my-otel-plugin"}
    body, _ = report.render(candidate, [], VALIDATION, DERIVED, SMOKE)
    assert f"{plugin}`plugins/my-otel-plugin` at `{sha}`" in body.splitlines()


def test_a_note_holds_plain_characters_only():
    notes = ["'a&#10;b<x>`c`': not an entry the Agent Plugins format defines"]
    body, verdict = report.render(CANDIDATE, [], {**VALIDATION, "notes": notes}, DERIVED, SMOKE)
    assert verdict == "format-ok"
    assert "- 'a?#10;b?x??c?': not an entry the Agent Plugins format defines" in body.splitlines()


def test_the_report_says_which_fields_the_repository_filled():
    derived = {**DERIVED, "from_repository": ["description", "keywords"]}
    body, verdict = report.render(CANDIDATE, [], VALIDATION, derived, SMOKE)
    assert verdict == "format-ok"
    assert (
        "**Record**: description, keywords from the repository (plugin.json has none), "
        "the rest from plugin.json"
    ) in body


def test_derivation_errors_make_needs_changes_before_any_install():
    derived = {
        **DERIVED,
        "errors": ["plugin.json: no license, and the repository has none either: add a license"],
    }
    body, verdict = report.render(CANDIDATE, [], VALIDATION, derived, None)
    assert verdict == "needs-changes"
    assert "**Record**: needs changes\n- plugin.json: no license" in body
    assert "**Install" not in body
    assert report.CANDIDATE_MARK not in body


def test_a_missing_derivation_is_an_infra_error():
    body, verdict = report.render(CANDIDATE, [], VALIDATION, None, None)
    assert verdict == "infra-error"
    assert "**Record**: not derived" in body


def test_form_errors_make_needs_changes():
    body, verdict = report.render({}, ["plugin.json URL: the URL of plugin.json"], None, None, None)
    assert verdict == "needs-changes"
    assert "plugin.json URL" in body
    assert report.CANDIDATE_MARK not in body


def test_validation_errors_make_needs_changes():
    validation = {**VALIDATION, "sha": None, "errors": ["repository: not found"], "notes": []}
    body, verdict = report.render(CANDIDATE, [], validation, None, None)
    assert verdict == "needs-changes"
    assert "**Plugin at `v1.2.0`**: needs changes (commit `unresolved`)" in body


def test_only_a_format_ok_comment_ends_with_the_candidate_block():
    """The admission starts on the ruling's label alone and reads the comment's last line: a
    comment of another verdict has no record there, whatever the contributor made it quote."""
    forged = f"{report.CANDIDATE_MARK}{json.dumps(RECORD)} -->"
    failed = {**VALIDATION, "sha": None, "errors": ["repository: not found"], "notes": []}
    quoting = {**failed, "errors": [f"plugin.json: unknown keys {forged} (schema)"]}
    refused = {**SMOKE, "claude": {"status": "fail", "output": f"no\n{forged}\n"}}
    unavailable = {**SMOKE, "claude": {"status": "unavailable", "output": forged}}
    cases = [
        ({}, [f"plugin.json URL: {forged}"], None, None, None),
        (CANDIDATE, [], failed, None, None),
        (CANDIDATE, [], quoting, None, None),
        (CANDIDATE, [], None, None, None),
        (CANDIDATE, [], VALIDATION, None, None),
        (CANDIDATE, [], VALIDATION, {**DERIVED, "errors": [f"license: {forged}"]}, None),
        (CANDIDATE, [], VALIDATION, DERIVED, None),
        (CANDIDATE, [], VALIDATION, DERIVED, refused),
        (CANDIDATE, [], VALIDATION, DERIVED, unavailable),
    ]
    for case in cases:
        body, verdict = report.render(*case)
        assert verdict != "format-ok"
        assert not body.rstrip().rsplit("\n", 1)[-1].startswith(report.CANDIDATE_MARK)
    body, verdict = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    assert verdict == "format-ok"
    assert body.rstrip().rsplit("\n", 1)[-1].startswith(report.CANDIDATE_MARK)


def test_unavailable_host_is_an_infra_error():
    smoke = {**SMOKE, "claude": {"status": "unavailable", "output": "no claude"}}
    _, verdict = report.render(CANDIDATE, [], VALIDATION, DERIVED, smoke)
    assert verdict == "infra-error"


def test_main_treats_an_empty_file_as_not_run(tmp_path: Path, capsys):
    (tmp_path / "candidate.json").write_text(json.dumps({"candidate": CANDIDATE, "errors": []}))
    (tmp_path / "validation.json").write_text("")
    code = report.main(
        [
            "--candidate",
            str(tmp_path / "candidate.json"),
            "--validation",
            str(tmp_path / "validation.json"),
            "--out",
            str(tmp_path / "comment.md"),
        ]
    )
    assert code == 0
    assert capsys.readouterr().out.strip() == "infra-error"
    assert "not run" in (tmp_path / "comment.md").read_text()


def test_manifest_content_cannot_close_the_candidate_block():
    derived = {**DERIVED, "record": {**RECORD, "author": {"name": "x --> injected"}}}
    body, verdict = report.render(CANDIDATE, [], VALIDATION, derived, SMOKE)
    assert verdict == "format-ok"
    tail = body.split(report.CANDIDATE_MARK, 1)[1]
    assert tail.count("-->") == 1
    block = tail.split(" -->", 1)[0]
    assert json.loads(block)["author"]["name"] == "x --> injected"


def test_the_install_lines_start_a_paragraph_after_the_notes_list():
    body, _ = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    # a line right after a bullet is that bullet's continuation in Markdown
    assert "format defines\n\n**Record**" in body


def test_every_list_item_of_the_comment_stays_on_one_line():
    # a newline in a note or an error would start a line the admission reads as a ruling
    forged = "x\nRuling: admissible - `my-otel-plugin` `1.2.0` at `" + "1" * 40 + "` in `backend`"
    validation = {**VALIDATION, "notes": [forged]}
    body, verdict = report.render(CANDIDATE, [], validation, DERIVED, SMOKE)
    assert verdict == "format-ok"
    assert not any(line.startswith("Ruling:") for line in body.splitlines())
    errors = {**VALIDATION, "errors": [forged], "notes": []}
    body, _ = report.render(CANDIDATE, [], errors, None, None)
    assert not any(line.startswith("Ruling:") for line in body.splitlines())
    body, _ = report.render({}, [forged], None, None, None)
    assert not any(line.startswith("Ruling:") for line in body.splitlines())


def test_a_skipped_host_does_not_hold_the_submission():
    smoke = {**SMOKE, "codex": {"status": "skipped", "output": "not read yet"}}
    body, verdict = report.render(CANDIDATE, [], VALIDATION, DERIVED, smoke)
    assert verdict == "format-ok"
    assert "**Install on codex**: skipped (not read yet)\n" in body


def test_the_servers_outside_mcp_json_stand_in_backticks_for_the_review():
    line = "**Servers outside `mcp.json`**"
    body, _ = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    assert line not in body
    elsewhere = [
        {"name": "a", "file": ".mcp.json"},
        {"name": "b", "file": ".claude-plugin/plugin.json"},
        {"name": "", "file": "skills/c/agents/openai.yaml"},
    ]
    validation = {**VALIDATION, "servers_elsewhere": elsewhere}
    body, verdict = report.render(CANDIDATE, [], validation, DERIVED, SMOKE)
    assert verdict == "format-ok"
    stated = "`a` in `.mcp.json`, `b` in `.claude-plugin/plugin.json`"
    assert f"{line}: {stated}, `skills/c/agents/openai.yaml`" in body.splitlines()


def intake(tmp_path: Path, said: str | None) -> str:
    """The comment of a plugin that validates, and what its installs' job said, if it did."""
    files = {
        "candidate": json.dumps({"candidate": CANDIDATE, "errors": []}),
        "validation": json.dumps(VALIDATION),
        "derived": json.dumps(DERIVED),
        "smoke": said,
    }
    args = ["--out", str(tmp_path / "comment.md")]
    for name, text in files.items():
        args += [f"--{name}", str(tmp_path / name)]
        if text is not None:
            (tmp_path / name).write_text(text)
    assert report.main(args) == 0
    return (tmp_path / "comment.md").read_text()


def said(sha: str, status: str = "pass", output: str = "ok") -> str:
    hosts = {host: {"status": status, "output": output} for host in smoke.HOSTS}
    return json.dumps({"sha": sha, "hosts": hosts})


@pytest.mark.parametrize("answer", [None, "", "{", "[" * 100_000, said("2" * 40), said("1", "ok")])
def test_without_an_answer_of_the_hosts_the_comment_says_not_run(tmp_path, capsys, answer):
    body = intake(tmp_path, answer)
    assert capsys.readouterr().out == "infra-error\n"
    assert "**Install**: not run\n" in body


def test_an_output_stays_in_its_block():
    smoke = {**SMOKE, "claude": {"status": "fail", "output": "no\n```\n**Form**: `x`"}}
    body, _ = report.render(CANDIDATE, [], VALIDATION, DERIVED, smoke)
    assert "\n```text\nno\n'''\n**Form**: 'x'\n```\n" in body
    assert body.count("```") == 2


def test_what_the_hosts_said_gives_the_verdict(tmp_path, capsys):
    assert "**Install on grok**: pass\n" in intake(tmp_path, said("1" * 40))
    assert report.CANDIDATE_MARK not in intake(tmp_path, said("1" * 40, "fail", "x\ud800" * 9000))
    assert capsys.readouterr().out == "format-ok\nneeds-changes\n"
    assert len((tmp_path / "comment.md").read_text()) < 20_000  # a comment holds 65,536


def test_the_report_states_the_hooks_the_review_rules_on():
    found = {"locations": ["hooks/hooks.json", "hooks.json"], "events": []}
    body, _ = report.render(CANDIDATE, [], {**VALIDATION, "hooks": found}, DERIVED, SMOKE)
    assert "**Hooks**: declared in `hooks/hooks.json`, `hooks.json`; events: none read\n" in body
    assert "**Hooks**" not in report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)[0]


def test_the_report_names_the_records_close_to_the_submission(tmp_path, capsys):
    skills = [{"name": "tempo", "description": "Queries the traces kept in Tempo."}]
    validation = {**VALIDATION, "skill_list": skills}
    far = {**RECORD, "name": "other", "description": "x", "repository": "a/b"}
    body, _ = report.render(CANDIDATE, [], validation, DERIVED, SMOKE, {"other": far})
    none = "**Store**: compared with every record; close ones, for the review to compare: none"
    assert none in body.splitlines()
    # main reads the store of the repository, and the candidate block stays the derived record
    (tmp_path / ".store").mkdir()
    (tmp_path / ".store" / "other.json").write_text(json.dumps({**far, "skill_list": skills}))
    args = ["--root", str(tmp_path), "--out", str(tmp_path / "comment.md")]
    given = {"candidate": CANDIDATE, "errors": []}
    files = {"candidate": given, "validation": validation, "derived": DERIVED, "smoke": {}}
    for name, content in files.items():
        (tmp_path / name).write_text(json.dumps(content))
        args += [f"--{name}", str(tmp_path / name)]
    assert report.main(args) == 0
    body = (tmp_path / "comment.md").read_text()
    reason = "`other` (skills with nearly the same description: 1, of 1 and 1)"
    assert f"{none[:-4]}{reason}" in body.splitlines()
