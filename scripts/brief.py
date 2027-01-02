"""What waits in the repository, in one screen: `python3 -m scripts.brief`. Read-only.

A line that starts with `!` has nobody on it or is overdue. Titles are written by anyone: they
are data, printed in quotes."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from scripts import store

ROOT = Path(__file__).parent.parent
UPSTREAM = 62  # the issue that follows what we sent to the plugins' own repositories
SILENT = 14  # days without a trace after which nobody is on an issue or a pull request
SEARCH = 30  # days between two plugin searches
PIPELINE = {"submission", "release-follow", "hooks-review", "duplicate-review"}
PIN = re.compile(r"(?:(@[a-z-]+/[a-z-]+)|(ruff))@([0-9.]+)|github/(gh-aw) --pin v([0-9.]+)")
DATE = r"(\d{4}-\d\d-\d\d)"


class Failed(Exception):
    """gh did not answer."""


def gh(*args: str):
    done = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise Failed(done.stderr.strip() or f"gh {args[0]} exited {done.returncode}")
    return json.loads(done.stdout)


def quoted(text: str) -> str:
    plain = "".join(c if c.isprintable() else " " for c in text[:90])
    return '"' + plain.replace('"', "'") + '"'


def days(since: str, today: dt.date) -> int:
    return (today - dt.date.fromisoformat(since[:10])).days


def line(wants: bool, text: str) -> str:
    return f"{'!' if wants else ' '} {text}"


def issues(found: list[dict], today: dt.date) -> list[str]:
    out = []
    for i in found:
        labels = {label["name"] for label in i["labels"]}
        who = ", ".join(a["login"] for a in i["assignees"])
        quiet = days(i["updatedAt"], today)
        if labels & PIPELINE or i["author"]["is_bot"]:
            wants, state = quiet >= 1, "the pipeline's"
        elif "follow-up" in labels:
            wants, state = False, "follow-up"
        else:
            wants, state = not who or quiet >= SILENT, f"on it: {who}" if who else "nobody on it"
        state += f", {quiet} days quiet" if quiet else ""
        out.append(line(wants, f"#{i['number']} {quoted(i['title'])} {state}"))
    return out


def pulls(found: list[dict], me: str, today: dt.date) -> list[str]:
    out = []
    for p in found:
        author, quiet = p["author"]["login"], days(p["updatedAt"], today)
        bad = [
            quoted(c.get("name") or c.get("context"))
            for c in p["statusCheckRollup"]
            if (c.get("conclusion") or c.get("state")) in ("FAILURE", "TIMED_OUT", "ERROR")
        ]
        state = f"by {author}" + (f", failed: {', '.join(bad)}" if bad else "")
        state += f", {quiet} days quiet" if quiet else ""
        wants = author != me or bool(bad) or quiet >= SILENT
        out.append(line(wants, f"#{p['number']} {quoted(p['title'])} {state}"))
    return out


def main_runs(status: str, *more: str) -> list[dict]:
    """By status: most runs are skipped ones, 200 of them can be an hour."""
    fields = "workflowName,workflowDatabaseId,createdAt,databaseId,event"
    runs = gh(
        "run",
        "list",
        "--branch",
        "main",
        "--limit",
        "100",
        "--status",
        status,
        "--json",
        fields,
        *more,
    )
    # a fork's branch can also be called main
    return [run for run in runs if not run["event"].startswith("pull_request")]


def last_success(workflow: int) -> str:
    runs = main_runs("success", "--workflow", str(workflow))
    return runs[0]["createdAt"] if runs else ""


def failed_runs(today: dt.date) -> list[str]:
    """The workflows that have not succeeded on main since their last failure."""
    recent = ("--created", f">={today - dt.timedelta(days=SEARCH)}")
    bad = ("failure", "timed_out", "startup_failure")
    last: dict[int, dict] = {}
    for run in (run for status in bad for run in main_runs(status, *recent)):
        seen = last.setdefault(run["workflowDatabaseId"], run)
        if run["createdAt"] > seen["createdAt"]:
            last[run["workflowDatabaseId"]] = run
    return [
        line(
            True, f"{quoted(run['workflowName'])} run {run['databaseId']}, {run['createdAt'][:10]}"
        )
        for workflow, run in last.items()
        if last_success(workflow) < run["createdAt"]
    ]


def pins(texts: list[str]) -> dict[str, str]:
    """Each tool our own workflows pin, with its version. Dependabot has the actions."""
    found = {}
    for match in PIN.finditer("\n".join(texts)):
        npm, ruff, version, aw, aw_version = match.groups()
        found[npm or ruff or aw] = version or aw_version
    return found


def latest(tool: str) -> tuple[str, str]:
    """The release a pin should be at, after its tag: npm's `stable` where a package has one."""
    if tool == "gh-aw":
        found = gh("api", "repos/github/gh-aw/releases/latest")
        return "latest", found["tag_name"].lstrip("v")
    pypi = tool == "ruff"
    url = f"https://registry.npmjs.org/-/package/{tool}/dist-tags"
    if pypi:
        url = f"https://pypi.org/pypi/{tool}/json"
    with urllib.request.urlopen(url, timeout=20) as response:
        found = json.load(response)
    if pypi:
        return "latest", found["info"]["version"]
    tag = "stable" if "stable" in found else "latest"
    return tag, found[tag]


def outdated(pinned: dict[str, str]) -> list[str]:
    out = []
    for tool, version in pinned.items():
        try:
            tag, now = latest(tool)
        except (OSError, ValueError, KeyError, Failed) as error:
            out.append(line(True, f"{tool} {version}, release not read: {quoted(str(error))}"))
            continue
        if now != version:
            out.append(line(True, f"{tool} {version}, {tag} {quoted(now)}"))
    return out


def untested(records: list[dict], reviews: Path) -> list[str]:
    """A review names the commit it read: without the listed one, it is stale."""
    never, stale = [], []
    for record in records:
        path = reviews / f"{record['name']}.json"
        if not path.is_file():
            never.append(record["name"])
        elif record["sha"] not in path.read_text():
            stale.append(record["name"])
    return [
        line(True, f"{len(names)} {what}: {', '.join(names[:8])}{'...' if len(names) > 8 else ''}")
        for what, names in (("never tested", never), ("review of another commit", stale))
        if names
    ]


def due(what: str, text: str, pattern: str, limit: int, today: dt.date) -> str:
    match = re.search(pattern + DATE, text)
    if match is None:
        return line(True, f"{what}: no date")
    age = days(match[1], today)
    return line(age >= limit, f"{what}: {match[1]}, {age} days ago")


def promotion(journal: str, today: dt.date) -> list[str]:
    """Nothing is late before the maintainer has said that the campaigns start."""
    match = re.search(r"^Campaigns: (.+)$", journal, re.M)
    state = match[1] if match else "no state"
    if not state.startswith("started"):
        return [line(False, f"promotion: {state}")]
    waiting = journal.partition("\n## To tell\n")[2].partition("\n## ")[0]
    return [
        due("promotion pass", journal, "Last pass: ", SILENT, today),
        *(line(True, f"to tell: {i}") for i in re.findall(r"^- \*\*(.+?)\*\*", waiting, re.M)),
    ]


def brief(today: dt.date) -> str:
    me = gh("api", "user")["login"]
    fields = "number,title,author,updatedAt"
    opened = gh(
        *("issue", "list", "--state", "open", "--limit", "1000"),
        *("--json", f"{fields},labels,assignees"),
    )
    requests = gh(
        *("pr", "list", "--state", "open", "--limit", "100"),
        *("--json", f"{fields},statusCheckRollup"),
    )
    upstream = gh("issue", "view", str(UPSTREAM), "--json", "body")["body"]
    journal = (ROOT / "skills" / "find-plugins" / "journal.md").read_text()
    campaigns = (ROOT / "skills" / "promote" / "journal.md").read_text()
    workflows = [p.read_text() for p in sorted((ROOT / ".github" / "workflows").glob("*.yml"))]
    records = list(store.load_store(ROOT).values())
    ideas = (ROOT / "skills" / "innovate" / "ideas.md").read_text()
    sections = {
        "Issues": issues(opened, today),
        "Pull requests": pulls(requests, me, today),
        "Workflows whose last run on main failed": failed_runs(today),
        "Outdated pins": outdated(pins(workflows)),
        "Plugins": untested(records, ROOT / "reviews"),
        "Regular work": [
            due("plugin search", journal, "Last search: ", SEARCH, today),
            due(f"upstream pass (#{UPSTREAM})", upstream, "Last pass: ", SILENT, today),
            *promotion(campaigns, today),
        ],
        "Ideas not tried": [f"  {i}" for i in re.findall(r"^- \*\*(.+?)\*\*", ideas, re.M)],
    }
    out = [f"{len(records)} plugins listed, {today}"]
    for title, lines in sections.items():
        out += ["", f"{title}:", *(lines or ["  nothing"])]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    try:
        print(brief(dt.datetime.now(dt.UTC).date()))
    except (Failed, OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"brief: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
