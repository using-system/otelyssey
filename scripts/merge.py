"""Merge the reviewed commit of one of our pull requests, once `ci` passes and no workflow is
pushing to main: `python3 -m scripts.merge PR SHA`. It waits, then merges or says why not."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time

# the workflows that push to main: a merge between their pull and their push makes them fail
PUSHERS = ("admission.yml", "nightly.yml")
DEPENDABOT = "app/dependabot"
GOOD = {"SUCCESS", "NEUTRAL", "SKIPPED"}
PASSING = {  # the refusals of a merge that do not last
    "Base branch was modified": "main, which just moved",
    "the base branch policy prohibits the merge": "GitHub, which does not allow the merge yet",
}
TRAILER = re.compile(r"^(?:Co-Authored-By|Claude-Session): .+$", re.MULTILINE | re.IGNORECASE)
FIELDS = (
    "state,headRefOid,author,isCrossRepository,mergeable,statusCheckRollup,"
    "closingIssuesReferences,commits"
)


class Refused(Exception):
    """This pull request is not to be merged as it is."""


class Failed(Exception):
    """gh did not answer."""


def gh(*args: str) -> str:
    done = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120)
    if done.returncode:
        raise Failed(done.stderr.strip() or f"gh {args[0]} exited {done.returncode}")
    return done.stdout


def waits_for(pr: dict, sha: str, me: str) -> str | None:
    """What the pull request still waits for, None when it is ready; Refused when it never will."""
    author = pr["author"]["login"]
    if pr["isCrossRepository"] or author not in (me, DEPENDABOT):
        raise Refused(f"it is {author}'s, someone else's work")
    if pr["state"] != "OPEN":
        raise Refused(f"it is {pr['state'].lower()}")
    if pr["headRefOid"] != sha:
        raise Refused(f"its head is {pr['headRefOid']}, not the reviewed commit")
    if not pr["closingIssuesReferences"] and author != DEPENDABOT:
        raise Refused("it closes no issue: its body needs `Closes #N`")
    if pr["mergeable"] == "CONFLICTING":
        raise Refused("it conflicts with main: rebase it")
    checks = {  # a check run has a conclusion once completed, a commit status a state
        c.get("name") or c.get("context"): c.get("conclusion") or c.get("state") or "PENDING"
        for c in pr["statusCheckRollup"]
    }
    pending = [n for n, c in checks.items() if c in ("PENDING", "EXPECTED")]
    bad = [n for n, c in checks.items() if c not in GOOD and n not in pending]
    if bad:
        raise Refused(f"failed checks: {', '.join(bad)}")
    if pending or checks.get("ci") != "SUCCESS":
        return "ci"
    return None


def pushing() -> str | None:
    for workflow in PUSHERS:
        # by status: a re-run keeps its first date, far down the list; a queued one pushes later
        running = ("--status", "in_progress", "--json", "event")
        runs = json.loads(gh("run", "list", "--workflow", workflow, *running))
        if any(not run["event"].startswith("pull_request") for run in runs):
            return workflow
    return None


def message(pr: dict) -> str:
    """The squash commit's body: the issues it closes, the trailers of its commits."""
    closes = [f"Closes #{i['number']}" for i in pr["closingIssuesReferences"]]
    found = [t for c in pr["commits"] for t in TRAILER.findall(c["messageBody"])]
    return "\n\n".join(filter(None, ["\n".join(closes), "\n".join(dict.fromkeys(found))]))


def merge(number: str, sha: str, minutes: int) -> str:
    me = gh("api", "user", "--jq", ".login").strip()
    repository = gh("repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip()
    end, said = time.monotonic() + minutes * 60, None
    while True:
        pr = json.loads(gh("pr", "view", number, "--json", FIELDS))
        if pr["state"] == "MERGED" and pr["headRefOid"] == sha:
            break  # by an earlier call whose answer was lost
        reason = waits_for(pr, sha, me) or pushing()
        if reason is None:
            command = ["pr", "merge", number, "-R", repository, "--squash", "--delete-branch"]
            try:
                gh(*command, "--match-head-commit", sha, "--body", message(pr))
                break
            except Failed as error:
                # another merge in the same second, or ci that passed in that one
                reason = next((why for text, why in PASSING.items() if text in str(error)), None)
                if reason is None:
                    raise
        if time.monotonic() > end:
            raise Refused(f"still waiting for {reason} after {minutes} minutes")
        if reason != said:
            print(f"waiting for {reason}", file=sys.stderr, flush=True)
            said = reason
        time.sleep(15)
    done = json.loads(gh("pr", "view", number, "--json", "state,mergeCommit"))
    return f"#{number} {done['state'].lower()}: {(done['mergeCommit'] or {}).get('oid')}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", type=int)
    parser.add_argument("sha", help="the whole sha of the commit the two reviews approved")
    parser.add_argument("--minutes", type=int, default=30, help="how long to wait")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.sha):
        parser.error("the sha is 40 hexadecimal characters")
    try:
        print(merge(str(args.pr), args.sha, args.minutes))
    except Refused as error:
        print(f"#{args.pr} is not merged: {error}")
        return 1
    except (Failed, OSError, subprocess.TimeoutExpired) as error:
        print(f"gh: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
