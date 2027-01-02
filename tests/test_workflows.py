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


def jobs(name: str) -> dict[str, str]:
    """The text of each job of a workflow."""
    text = (WORKFLOWS / name).read_text().split("\njobs:\n")[1]
    parts = re.split(r"^  ([a-z]+):\n", text, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


INSTALLING = pytest.mark.parametrize(
    ("name", "writes"), [("intake.yml", "gates"), ("nightly.yml", "refresh")]
)


@INSTALLING
def test_each_job_has_a_time_limit(name, writes):
    assert list(jobs(name)) == ["installs", writes]
    for job in jobs(name).values():
        assert re.search(r"^    timeout-minutes: \d+", job, re.MULTILINE)


@INSTALLING
def test_the_job_that_installs_gets_only_what_it_uses(name, writes):
    installs, other = jobs(name).values()
    assert "npm install -g" in installs and "npm install -g" not in other
    assert not re.search(r"secrets\.|app-token|permissions:", installs)
    # the nightly's reads the review's rulings, which are public
    assert installs.count("github.token") == (name == "nightly.yml")
    assert "\n    cache-mode: none\n" in installs
    permissions = re.search(r"\npermissions:\n((?:  .+\n)+)", (WORKFLOWS / name).read_text())
    assert "write" not in permissions.group(1)


@INSTALLING
def test_the_job_that_writes_runs_whatever_the_installs_gave(name, writes):
    installs, other = jobs(name).values()
    # a step over its limit fails the job; a job over its own is cancelled
    steps = re.findall(r"^        timeout-minutes: (\d+)", installs, re.MULTILINE)
    limit = re.search(r"^    timeout-minutes: (\d+)", installs, re.MULTILINE).group(1)
    assert len(steps) == 2 and sum(map(int, steps)) < int(limit)
    assert re.match(r"    needs: installs\n    if: \$\{\{ !cancelled\(\) (&& contains|\}\})", other)
    # an output too long for the environment fails its own step, and is not run
    heard = re.search(r"- name: What the hosts said\n(.*?)      - ", other, re.DOTALL).group(1)
    assert "continue-on-error: true" in heard and "needs.installs.outputs." in heard


@INSTALLING
def test_the_app_token_is_minted_after_the_plugins_checks(name, writes):
    job = jobs(name)[writes]
    # an alias is a step of the first job, a plugin's check
    checks = [m.start() for m in re.finditer(r"scripts\.(?!build|hooks_review)|- \*", job)]
    assert checks and max(checks) < job.index("actions/create-github-app-token")


def test_the_log_of_the_nightly_says_why_an_install_failed():
    installs = jobs("nightly.yml")["installs"]
    assert re.search(r"scripts\.releases .*--smoke .*--json\n", installs)


def test_the_nightly_commits_no_working_file():
    job = jobs("nightly.yml")["refresh"]
    removed = re.search(r"rm -rf work (.+)", job).group(1).split()
    assert sorted(removed) == sorted(set(re.findall(r"work-[a-z]+\.json", job)))


def test_the_intake_hands_over_what_the_hosts_said(tmp_path: Path):
    step = jobs("intake.yml")["installs"].split("- name: Install on the hosts\n")[1]
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", step, re.DOTALL).group(1))
    hosts = {"claude": {"status": "fail", "output": "é\u2028\r\nsmoke=x"}}
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "smoke.py").write_text(
        "import sys\nassert sys.argv[2:5] == ['a', '--plugin-dir', 'work/validate/checkout/b']\n"
        f"print({json.dumps(json.dumps(hosts))})\nsys.exit(1)\n"
    )
    (tmp_path / "work").mkdir()
    validation = {"sha": "1" * 40, "errors": [], "manifest": {"name": "a"}}
    (tmp_path / "work" / "candidate.json").write_text('{"candidate": {"path": "b"}}')
    env = {**os.environ, "GITHUB_OUTPUT": str(tmp_path / "output")}
    for errors in ([], ["no"]):
        (tmp_path / "work" / "validation.json").write_text(
            json.dumps({**validation, "errors": errors})
        )
        subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env, check=True)
    name, _, answer = (tmp_path / "output").read_bytes().decode().partition("=")
    assert (name, answer.count("\n"), "\r" in answer) == ("smoke", 1, False)
    assert json.loads(answer) == {"sha": "1" * 40, "hosts": hosts}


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
        (6, bot, "release-follow: gone at main does not validate"),  # held, not followed
        (7, bot, "release-follow: bad at v1 does not validate"),
        (8, bot, "release-follow: silent repository statistics unreadable"),
        (9, bot, "release-follow: otel at a\x85b\u2028c does not validate"),
    ]
    releases = {
        "otel": {"status": "updated", "ref": "v1.1.0", "errors": []},
        "bad": {"status": "failed", "ref": "v2", "errors": ["no"]},
        "silent": {"status": "unchanged", "ref": "main", "errors": []},
        "gone": {"status": "held", "ref": "main", "errors": []},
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


def skills_step() -> str:
    text = (WORKFLOWS / "admission.yml").read_text()
    return text.split("- name: What its skills say, for its page\n")[1].split("      - ")[0]


@pytest.mark.parametrize("path", ["", "plugins/otel"])
def test_the_admission_reads_the_skills_from_the_checkout_it_validated(tmp_path: Path, path):
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", skills_step(), re.DOTALL).group(1))
    root = WORKFLOWS.parent.parent
    source = root / "tests" / "fixtures" / "store-root" / ".store" / "oddyssey.json"
    record = {**json.loads(source.read_text()), "path": path}
    skill = tmp_path / "work" / "validate" / "checkout" / path / "skills" / "tempo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\ndescription: Queries Tempo.\n---\n")
    file = tmp_path / "record.json"
    file.write_text(json.dumps(record))
    env = {**os.environ, "RUNNER_TEMP": str(tmp_path), "PYTHONPATH": str(root)}
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env, check=True)
    skills = [{"name": "tempo", "description": "Queries Tempo."}]
    assert json.loads(file.read_text()) == {**record, "skill_list": skills}


def test_skills_that_cannot_be_read_never_stop_an_admission():
    step = skills_step()
    assert "\n        continue-on-error: true\n" in "\n" + step
    # the plugin's files are there: no token is
    assert "token" not in step.casefold() and "secrets" not in step


def test_the_weekly_audit_gets_its_pairs_from_the_script():
    text = (WORKFLOWS / "duplicates.md").read_text()
    step, prompt = re.search(
        r"\nsteps:\n(.*?)\nsafe-outputs:.*?\n---\n(.*)", text, re.DOTALL
    ).groups()
    written = re.search(r"scripts\.compare > (\S+)", step).group(1)
    assert f"`{written}`" in prompt


def test_the_admission_compares_again_before_it_writes_to_the_store():
    """A refusal there, as one of the ruling, starts the checks again."""
    steps = re.split(r"\n      - ", jobs("admission.yml")["admit"])
    names = [step.partition("\n")[0] for step in steps]
    again = next(i for i, step in enumerate(steps) if "scripts.compare --admission" in step)
    restart = next(i for i, step in enumerate(steps) if "gh issue reopen" in step)
    write = names.index("name: The admission pull request")
    assert "ref: main" in steps[again - 1] and again < restart < write
    condition = re.search(r"if: failure\(\) && \((.*)\)\n", steps[restart]).group(1)
    watched = re.findall(r"steps\.(\w+)\.outcome == 'failure'", condition)
    assert watched == ["record", "close"] and "id: close\n" in steps[again]


@pytest.mark.parametrize(
    ("ci", "refusals", "code", "tries"),
    [(0, 0, 0, 1), (0, 2, 0, 3), (0, 9, 1, 6), (1, 0, 1, 0)],
)
def test_the_admission_tries_a_refused_merge_again(tmp_path: Path, ci, refusals, code, tries):
    """A few times, always for the same commit, and never without ci."""
    step = jobs("admission.yml")["admit"].split("- name: Wait for the required checks")[1]
    script = textwrap.dedent(step.split("        run: |\n")[1].split("      - name: ")[0])
    log = tmp_path / "log"
    gh = f"""#!/bin/sh
        [ "$2" = checks ] && exit {ci}
        echo "gh $*" >> "{log}"
        [ "$(grep -c '^gh' "{log}")" -gt {refusals} ]
        """
    sleep = f"""#!/bin/sh
        echo sleep >> "{log}"
        """
    for name, text in {"gh": gh, "sleep": sleep if not ci else "#!/bin/sh\n"}.items():
        (tmp_path / name).write_text(textwrap.dedent(text))
        (tmp_path / name).chmod(0o755)
    log.touch()
    path = f"{tmp_path}{os.pathsep}{os.environ['PATH']}"
    env = {**os.environ, "PATH": path, "PR_URL": "the-pr", "HEAD_SHA": "a" * 40}
    assert subprocess.run(["bash", "-e", "-c", script], env=env).returncode == code
    merge = f"gh pr merge the-pr --squash --delete-branch --match-head-commit {'a' * 40}"
    assert log.read_text().splitlines() == ([merge, "sleep"] * tries)[:-1]
