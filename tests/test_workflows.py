"""The hand-written workflows that handle a plugin: their time limit, the issues they open."""

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).parent.parent / ".github" / "workflows"


@pytest.mark.parametrize("name", ["intake.yml", "nightly.yml"])
def test_the_job_has_a_time_limit(name):
    assert re.search(r"^    timeout-minutes: \d+", (WORKFLOWS / name).read_text(), re.MULTILINE)


def report(tmp_path: Path, releases: dict, stats: dict, issues: str, code: int = 0) -> list:
    """The gh commands of the nightly's issue step; `issues` is what the listing of the open
    ones prints, one JSON object per line, and `code` its exit code."""
    text = (WORKFLOWS / "nightly.yml").read_text()
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", text, re.DOTALL).group(1))
    (tmp_path / "work-releases.json").write_text(json.dumps(releases))
    (tmp_path / "work-stats.json").write_text(json.dumps(stats))
    (tmp_path / "issues").write_bytes(issues.encode())
    gh = tmp_path / "gh"
    gh.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        "print(json.dumps(sys.argv[1:]), file=open('calls', 'a'))\n"
        "if sys.argv[1] == 'api':\n"
        "    sys.stdout.buffer.write(open('issues', 'rb').read())\n"
        f"    sys.exit({code})\n"
    )
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env, check=True)
    return [json.loads(line) for line in (tmp_path / "calls").read_text().splitlines()]


def issue_line(number: int, login: str, title: str) -> str:
    # as gh prints it: nothing beyond ASCII is escaped
    issue = {"number": number, "login": login, "title": title}
    return json.dumps(issue, ensure_ascii=False) + "\n"


def test_the_nightly_issue_quotes_each_error_as_code(tmp_path: Path):
    failed = {"status": "failed", "ref": "v2", "errors": ["plugin.json: `a` [b](https://c)"]}
    calls = report(tmp_path, {"x": failed}, {"x": "no answer"}, "")
    created = next(call for call in calls if call[:2] == ["issue", "create"])
    lines = created[created.index("--body") + 1].splitlines()
    assert "- `plugin.json: 'a' [b](https://c)`" in lines
    assert "- `no answer`" in lines


def test_the_nightly_closes_its_issues_of_a_plugin_followed_again(tmp_path: Path):
    bot = "otelyssey-bot[bot]"
    titles = [
        (1, bot, "release-follow: otel at v1.0.0 does not validate"),
        (2, bot, "release-follow: otel repository statistics unreadable"),
        # another author, another title, another plugin, one that still fails
        (3, "someone", "release-follow: otel at v1.0.0 does not validate"),
        (4, bot, "release-follow: otel at v1.0.0 does not validate: notes"),
        (5, bot, "release-follow: otel-x at main does not validate"),
        (6, bot, "release-follow: gone at main does not validate"),
        (7, bot, "release-follow: bad at v1 does not validate"),
        (8, bot, "release-follow: silent repository statistics unreadable"),
        (9, bot, "release-follow: otel at a\x85b\u2028c does not validate"),
    ]
    releases = {
        "otel": {"status": "updated", "ref": "v1.1.0", "errors": []},
        "bad": {"status": "failed", "ref": "v2", "errors": ["no"]},
        "silent": {"status": "unchanged", "ref": "main", "errors": []},
    }
    issues = "".join(issue_line(*title) for title in titles)
    calls = report(tmp_path, releases, {"silent": "no answer"}, issues)
    assert [call[2] for call in calls if call[:2] == ["issue", "close"]] == ["1", "2", "9"]


def test_the_nightly_opens_an_issue_once(tmp_path: Path):
    releases = {
        name: {"status": "failed", "ref": "main", "errors": ["no"]} for name in ("known", "new")
    }
    known = "release-follow: known at main does not validate"
    calls = report(tmp_path, releases, {}, issue_line(1, "otelyssey-bot[bot]", known))
    created = [call[call.index("--title") + 1] for call in calls if call[:2] == ["issue", "create"]]
    assert created == ["release-follow: new at main does not validate"]


def test_the_title_of_a_long_ref_is_opened_once_and_closed(tmp_path: Path):
    ref = "é" + "b" * 239
    failed = {"otel": {"status": "failed", "ref": ref, "errors": ["no"]}}
    calls = report(tmp_path, failed, {}, "")
    title = next(call[call.index("--title") + 1] for call in calls if "--title" in call)
    assert title == f"release-follow: otel at ?{'b' * 99} does not validate"
    opened = issue_line(1, "otelyssey-bot[bot]", title)
    (tmp_path / "calls").unlink()
    assert not [call for call in report(tmp_path, failed, {}, opened) if call[0] == "issue"]
    (tmp_path / "calls").unlink()
    followed = {"otel": {"status": "updated", "ref": "v1", "errors": []}}
    calls = report(tmp_path, followed, {}, opened)
    assert [call[:3] for call in calls if call[0] == "issue"] == [["issue", "close", "1"]]


def test_the_nightly_says_when_it_cannot_list_its_issues(tmp_path: Path, capfd):
    releases = {
        "bad": {"status": "failed", "ref": "main", "errors": ["no"]},
        "otel": {"status": "updated", "ref": "v1", "errors": []},
    }
    # on an error, gh prints the answer's body as it is
    calls = report(tmp_path, releases, {}, '{"message": "Server Error"}', code=1)
    assert not [call for call in calls if call[0] == "issue"]
    assert "::warning::" in capfd.readouterr().out
