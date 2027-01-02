"""The store record of an admitted submission, read back from the intake comment.

The review rules and labels; this script writes, when the ruling's line states the record's own
facts. The candidate block is an HTML comment for this script, read through the REST API; the
agents can see it and never rule on it.
The one value the review contributes is the categories, an ordered list from an enum read from
that line.
The repository's counts come from the GitHub API, when it answers: never a reason to refuse.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from scripts import report, stats, store

BLOCK_END = " -->"
# the documented shape, tolerant of CRLF: the facts the intake states (report.facts), then the
# categories in backticks, comma separated, the principal first
RULING_RE = re.compile(
    r"^Ruling: admissible - (.+) in ((?:`[^`\n]*`, )*`[^`\n]*`)[ \t\r]*$", re.MULTILINE
)

# right below it, for a plugin with hooks
HOOKS_RE = re.compile(r"(?:[ \t\r]*\n)+Hooks: accepted at `([0-9a-f]{40})`[ \t\r]*(?:\n|\Z)")


def candidate_from_comment(body: str) -> dict:
    """The candidate record of the comment's last line, where the intake writes it under
    `format-ok` and under no other verdict. A block anywhere else is not the intake's: an
    error quotes the manifest, and a manifest key can spell a whole block."""
    last = body.rstrip().rsplit("\n", 1)[-1].strip()
    if not (last.startswith(report.CANDIDATE_MARK) and last.endswith(BLOCK_END)):
        raise ValueError("no candidate block at the end of the intake comment")
    try:
        candidate = json.loads(last[len(report.CANDIDATE_MARK) : -len(BLOCK_END)])
    except ValueError as error:
        raise ValueError(f"candidate block: not JSON ({error})") from None
    if not isinstance(candidate, dict):
        raise ValueError("candidate block: not an object")
    return candidate


def ruled(body: str) -> tuple[str, list[str]]:
    """The facts and the categories of the ruling's one line, the principal category first,
    each one of the store's and none twice."""
    found = RULING_RE.search(body)
    if not found or len(re.findall(r"^Ruling:", body, re.MULTILINE)) != 1:
        raise ValueError("no single ruling line, its facts then its category or categories")
    categories = re.findall(r"`([^`\n]*)`", found[2])
    unknown = [c for c in categories if c not in store.CATEGORIES]
    if unknown:
        raise ValueError(f"the ruling's category {unknown[0]!r} is not one of the store's")
    if len(set(categories)) != len(categories):
        raise ValueError("the ruling names a category twice")
    return found[1], categories


def hooks_accepted(body: str, sha: str) -> bool:
    """Whether the line below the ruling's accepts the plugin's hooks at this commit."""
    below = HOOKS_RE.match(body, RULING_RE.search(body).end())
    return bool(below) and below[1] == sha


def check_times(stated: str, began: str) -> None:
    """ValueError unless the intake's comment was last written before the review's run began: the
    whole review read the one the record comes from. Two RFC3339 UTC stamps, which sort."""
    if not (store.STAMP_RE.match(stated) and store.STAMP_RE.match(began) and stated <= began):
        raise ValueError(
            f"the intake's comment changed after the review began ({stated!r}, {began!r})"
        )


def admitted(candidate: dict, issue: int, today: str, now: str, categories: list[str]) -> dict:
    """The candidate with the ruled categories, `admitted_at` and zero `stats`, in the store's
    field order."""
    if candidate.get("submitted_in") != issue:
        raise ValueError(
            f"submitted_in: {candidate.get('submitted_in')!r} is not the issue {issue}"
        )
    record = {
        **candidate,
        "categories": categories,
        "admitted_at": today,
        "stats": {"stars": 0, "forks": 0, "watchers": 0, "refreshed_at": now},
    }
    return {field: record[field] for field in store.FIELDS if field in record}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="write the store record of an admitted submission")
    parser.add_argument("--comment-file", required=True, help="the intake comment's raw body")
    parser.add_argument("--ruling-file", required=True, help="the review's ruling, raw body")
    parser.add_argument("--stated", required=True, help="when the intake comment last changed")
    parser.add_argument("--began", required=True, help="when the review's run was created")
    parser.add_argument("--issue", required=True, type=int, help="the submission issue's number")
    parser.add_argument("--root", default=".", help="the repository root")
    args = parser.parse_args(argv)
    try:
        body = Path(args.comment_file).read_text(encoding="utf-8")
        ruling = Path(args.ruling_file).read_text(encoding="utf-8")
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    moment = datetime.now(UTC)
    try:
        check_times(args.stated, args.began)
        candidate = candidate_from_comment(body)
        facts, categories = ruled(ruling)
        record = admitted(
            candidate,
            args.issue,
            moment.strftime("%Y-%m-%d"),
            moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
            categories,
        )
        if facts != report.facts(record):
            raise ValueError(f"the ruling is not on this record, {report.facts(record)}")
        if record.get("hooks") and not hooks_accepted(ruling, record["sha"]):
            raise ValueError("the ruling does not accept the plugin's hooks")
        root = Path(args.root)
        path = store.write_record(root, record)
    except (KeyError, ValueError) as error:
        print(error)
        return 1
    try:
        counts = stats.counts(stats.fetch_raw(record["repository"], stats.token_from_env()))
        store.write_record(root, {**record, "stats": {**record["stats"], **counts}})
    except Exception as error:
        print(f"{record['repository']}: counts left to the nightly ({error})", file=sys.stderr)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
