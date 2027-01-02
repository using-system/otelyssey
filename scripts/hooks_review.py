"""The `hooks-review` issues, where the review rules on a listed plugin's new release with hooks.

One open issue per plugin, opened by the nightly, is the only state: it names the release, the
review (review.md) comments its ruling, the next nightly reads it. Only the app's own issues and
comments count: the label proves nothing.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from scripts import report

LABEL = "hooks-review"
APP = "otelyssey-bot[bot]"
ASKED_RE = re.compile(
    r"^\*\*Plugin\*\*: (?P<facts>`(?P<name>[^`\n]+)` `(?P<version>[^`\n]+)` of .+ at "
    r"`(?P<sha>[0-9a-f]{40})`)\r?\n\*\*Ref\*\*: `(?P<ref>[^`\n]+)`",
    re.MULTILINE,
)
RULING_RE = re.compile(r"Ruling: hooks (accepted|refused) - (.+?)[ \t\r]*")


def request(plugin: dict, found: dict) -> dict:
    """The issue that asks for a ruling on this release and the hooks found in it."""
    return {
        **{key: plugin[key] for key in ("version", "ref", "sha")},
        "title": f"hooks-review: {plugin['name']} {plugin['version']}",
        "body": f"**Plugin**: {report.facts(plugin)}\n**Ref**: `{plugin['ref']}`\n"
        f"{report.hooks(found)}\n\nThe nightly holds this release until the review rules on it.\n",
    }


def verdict(comments: list[str], facts: str) -> str | None:
    """`accepted` or `refused` from the latest comment with a ruling; None unless it is its only
    one, on these facts."""
    for comment in reversed(comments):
        if lines := re.findall(r"^Ruling:.*", comment, re.MULTILINE):
            ruling = RULING_RE.fullmatch(lines[0])
            return ruling[1] if ruling and ruling[2] == facts and len(lines) == 1 else None
    return None


def _gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def _own(path: str) -> list[dict]:
    """Every page of a listing, the app's own entries only."""
    pages = json.loads(_gh("api", f"repos/{{owner}}/{{repo}}/{path}", "--paginate", "--slurp"))
    return [e for page in pages for e in page if (e["user"] or {}).get("login") == APP]


def collect() -> dict[str, dict]:
    """Per plugin, its open issue: number, version, ref, sha, verdict."""
    reviews = {}
    for issue in _own(f"issues?labels={LABEL}&state=open&direction=asc&per_page=100"):
        if asked := ASKED_RE.search(issue["body"] or ""):
            comments = _own(f"issues/{issue['number']}/comments?per_page=100")
            reviews[asked["name"]] = {
                "number": issue["number"],
                **{key: asked[key] for key in ("version", "ref", "sha")},
                "verdict": verdict([comment["body"] for comment in comments], asked["facts"]),
            }
    return reviews


def steps(result: dict, review: dict | None) -> list[tuple[str, ...]]:
    """The gh commands that bring a plugin's issue in line with tonight's result."""
    ask = result.get("ask")
    if review:
        issue, ruled = str(review["number"]), review["verdict"]
        if not ask:
            # a failure looked at no hooks: what waits for a ruling still does
            waits = result["status"] == "failed" and ruled != "accepted"
            return [] if waits else [("issue", "close", issue)]
        if review["sha"] == ask["sha"] and not ruled:
            # the label starts the review
            edit = ("issue", "edit", issue)
            return [(*edit, "--remove-label", LABEL), (*edit, "--add-label", LABEL)]
        if ruled == "refused" and all(review[key] == ask[key] for key in ("version", "ref")):
            return []  # a branch that moves without a new version is the release refused
    if not ask:
        return []
    create = ("issue", "create", "--label", LABEL, "--title", ask["title"], "--body", ask["body"])
    return [*([("issue", "close", issue)] if review else []), create]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="the review of the listed plugins' hooks")
    parser.add_argument("--reviews", required=True, type=Path, help="the open issues, as JSON")
    parser.add_argument(
        "--releases", type=Path, help="releases.py's output: bring the issues in line"
    )
    args = parser.parse_args(argv)
    try:
        if not args.releases:
            args.reviews.write_text(json.dumps(collect()), encoding="utf-8")
            return 0
        reviews = json.loads(args.reviews.read_text(encoding="utf-8"))
        results = json.loads(args.releases.read_text(encoding="utf-8"))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(getattr(error, "stderr", None) or error, file=sys.stderr)
        return 2
    for name in sorted({*results, *reviews}):
        try:
            # a plugin no longer listed has no result: its issue is over
            for step in steps(results.get(name, {"status": "unlisted"}), reviews.get(name)):
                _gh(*step)
        except subprocess.CalledProcessError as error:
            last = (error.stderr.strip().splitlines() or [""])[-1]
            print(f"::warning::{name}: the hooks-review issue: {last}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
