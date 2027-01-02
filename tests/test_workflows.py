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


def report(tmp_path: Path, releases: dict, stats: dict, issues: list[dict]) -> list[list[str]]:
    """The gh commands of the nightly's issue step, `issues` being the open ones."""
    text = (WORKFLOWS / "nightly.yml").read_text()
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", text, re.DOTALL).group(1))
    (tmp_path / "work-releases.json").write_text(json.dumps(releases))
    (tmp_path / "work-stats.json").write_text(json.dumps(stats))
    (tmp_path / "issues").write_text("".join(json.dumps(issue) + "\n" for issue in issues))
    gh = tmp_path / "gh"
    gh.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        "print(json.dumps(sys.argv[1:]), file=open('calls', 'a'))\n"
        "if sys.argv[1] == 'api':\n"
        "    print(open('issues').read(), end='')\n"
    )
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env, check=True)
    return [json.loads(line) for line in (tmp_path / "calls").read_text().splitlines()]


def test_the_nightly_issue_quotes_each_error_as_code(tmp_path: Path):
    failed = {"status": "failed", "ref": "v2", "errors": ["plugin.json: `a` [b](https://c)"]}
    calls = report(tmp_path, {"x": failed}, {"x": "no answer"}, [])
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
    ]
    releases = {
        "otel": {"status": "updated", "ref": "v1.1.0", "errors": []},
        "bad": {"status": "failed", "ref": "v2", "errors": ["no"]},
        "silent": {"status": "unchanged", "ref": "main", "errors": []},
    }
    issues = [{"number": n, "login": login, "title": title} for n, login, title in titles]
    calls = report(tmp_path, releases, {"silent": "no answer"}, issues)
    assert [call[2] for call in calls if call[:2] == ["issue", "close"]] == ["1", "2"]
