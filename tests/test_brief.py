import datetime as dt
import io
import json

import pytest

from scripts import brief

TODAY = dt.date(2027, 1, 20)


def issue(**changes) -> dict:
    return {
        "number": 1,
        "title": "fix: x",
        "author": {"login": "me", "is_bot": False},
        "assignees": [{"login": "me"}],
        "labels": [{"name": "bug"}],
        "updatedAt": "2027-01-20T01:00:00Z",
    } | changes


@pytest.mark.parametrize(
    ("changes", "marked"),
    [
        ({}, False),
        ({"assignees": []}, True),
        ({"updatedAt": "2027-01-06T00:00:00Z"}, True),
        ({"assignees": [], "labels": [{"name": "follow-up"}]}, False),
        ({"assignees": [], "labels": [{"name": "submission"}]}, False),
        ({"labels": [{"name": "submission"}], "updatedAt": "2027-01-19T00:00:00Z"}, True),
    ],
)
def test_an_issue_nobody_is_on_is_marked(changes, marked):
    assert brief.issues([issue(**changes)], TODAY)[0].startswith("!") is marked


def test_a_title_is_one_quoted_line():
    (line,) = brief.issues([issue(title="a\n! #2 \x1b[31m" + "b" * 200)], TODAY)
    assert "\n" not in line and "\x1b" not in line
    assert line.startswith('  #1 "a ! #2  [31m') and len(line) < 130


def test_a_pull_request_of_someone_else_or_that_fails_is_marked():
    mine = issue(statusCheckRollup=[{"name": "ci", "conclusion": "SUCCESS"}])
    red = issue(statusCheckRollup=[{"name": "ci", "conclusion": "FAILURE"}])
    theirs = mine | {"author": {"login": "them"}}
    lines = brief.pulls([mine, red, theirs], "me", TODAY)
    assert [line[0] for line in lines] == [" ", "!", "!"]
    assert 'failed: "ci"' in lines[1] and "by them" in lines[2]


def test_the_name_of_a_check_is_one_quoted_text():
    checks = [{"name": 'a"\n! #2 \x1b[31m', "conclusion": "FAILURE"}]
    (line,) = brief.pulls([issue(statusCheckRollup=checks)], "me", TODAY)
    assert line.endswith('failed: "a\' ! #2  [31m"')


def test_a_workflow_without_a_success_since_its_last_failure_is_listed(monkeypatch):
    def run(name, day, event="push"):
        ids = {"workflowName": name, "workflowDatabaseId": name, "databaseId": day, "event": event}
        return ids | {"createdAt": f"2027-01-{day}T00:00:00Z"}

    runs = {
        "failure": [run("a", 17), run("b", 18), run("a", 12), run("fork", 19, "pull_request")]
        + [run("fork", 19, "pull_request_review")],
        "timed_out": [run("c", 11)],
        "success": [run("a", 19, "pull_request"), run("a", 15), run("b", 19)],
    }

    def gh(*args):
        found = runs.get(args[args.index("--status") + 1], [])
        one = args[args.index("--workflow") + 1] if "--workflow" in args else None
        return [r for r in found if one in (None, r["workflowName"])]

    monkeypatch.setattr(brief, "gh", gh)
    assert brief.failed_runs(TODAY) == ['! "a" run 17, 2027-01-17', '! "c" run 11, 2027-01-11']


def test_the_pins_of_our_workflows_are_found_and_compared(monkeypatch):
    text = (brief.ROOT / ".github" / "workflows" / "ci.yml").read_text()
    found = brief.pins([text])
    assert set(found) == {"ruff", "@anthropic-ai/claude-code", "gh-aw"}

    def latest(tool):
        if tool == "gh-aw":
            raise OSError("no network")
        return "latest", found["ruff"] if tool == "ruff" else "99.0.0"

    monkeypatch.setattr(brief, "latest", latest)
    lines = brief.outdated(found)
    assert len(lines) == 2 and not any("ruff" in line for line in lines)


def test_a_pin_is_compared_with_the_stable_release_of_a_package_that_has_one(monkeypatch):
    tags = {
        "@a/current": {"stable": "1.0.0", "latest": "1.1.0"},
        "@a/behind": {"stable": "1.0.1", "latest": "1.1.0"},
        "@a/plain": {"latest": "1.1.0", "alpha": "1.2.0"},
    }

    def urlopen(url, timeout):
        package = url.removeprefix("https://registry.npmjs.org/-/package/")
        return io.BytesIO(json.dumps(tags[package.removesuffix("/dist-tags")]).encode())

    monkeypatch.setattr(brief.urllib.request, "urlopen", urlopen)
    assert brief.outdated(dict.fromkeys(tags, "1.0.0")) == [
        '! @a/behind 1.0.0, stable "1.0.1"',
        '! @a/plain 1.0.0, latest "1.1.0"',
    ]


def test_a_plugin_without_a_review_of_its_commit_is_named(tmp_path):
    records = [{"name": n, "sha": "a" * 40} for n in ("fresh", "stale", "never")]
    (tmp_path / "fresh.json").write_text(json.dumps({"sha": "a" * 40}))
    (tmp_path / "stale.json").write_text(json.dumps({"sha": "b" * 40}))
    assert brief.untested(records, tmp_path) == [
        "! 1 never tested: never",
        "! 1 review of another commit: stale",
    ]


def test_regular_work_is_due_after_its_delay():
    due = lambda text: brief.due("search", text, "Last search: ", 30, TODAY)  # noqa: E731
    assert due("Last search: 2026-12-21").startswith("! ") and due("nothing") == "! search: no date"
    assert due("Last search: 2026-12-22") == "  search: 2026-12-22, 29 days ago"


def test_gh_without_an_answer_is_an_infrastructure_error(monkeypatch, capsys):
    def gh(*args):
        raise brief.Failed("not logged in")

    monkeypatch.setattr(brief, "gh", gh)
    assert brief.main([]) == 2
    assert "not logged in" in capsys.readouterr().err
