"""Write reviews/answers/<name>.json from the raw runs of a plugin's trials: for each task, one
answer without its skills and one with them, and what the judge noted.

Nothing is chosen by hand: on each side, the answer with the median score. An answer is published
whole or left out, with the reason.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

from scripts import gitrepo, reviews, store, trials

# An answer may use its skill, not reprint it: this many words in a row, or half of its words in
# runs of eight or more, and it is left out, whatever the license.
MAX_RUN = 50
RUN = 8


def repeated(answer: str, skill: str) -> tuple[int, float]:
    """What the answer takes from the skill word for word: its longest run of words, and the share
    of its words that are in a run of RUN or more."""
    words, known = (re.findall(r"\w+", text.lower()) for text in (answer, skill))
    places: dict[str, list[int]] = {}
    for i, word in enumerate(known):
        places.setdefault(word, []).append(i)
    longest, taken = 0, set()
    ends: dict[int, int] = {}  # the runs that end at the current word, by their place in the skill
    for at, word in enumerate(words):
        ends = {i: ends.get(i - 1, 0) + 1 for i in places.get(word, ())}
        run = max(ends.values(), default=0)
        longest = max(longest, run)
        if run >= RUN:
            taken.update(range(at - run + 1, at + 1))
    return longest, len(taken) / len(words) if words else 0


def own_marks() -> list[str]:
    """What names the person or the machine that runs this, and must be in no published text: the
    home folder, git's address and the one of the CLI's login, which may be another. Without the
    CLI's answer nothing can be published."""
    git = subprocess.run(["git", "config", "user.email"], capture_output=True, text=True)
    try:
        status = subprocess.run(
            ["claude", "auth", "status", "--json"], capture_output=True, text=True, timeout=60
        )
        said = json.loads(status.stdout)
        login = said.get("email") or ""
        # only an API key has no address: with a token the CLI hides it here and tells the model
        if not login and said.get("authMethod") != "api_key":
            raise ValueError
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        raise trials.TrialError("the claude CLI does not say which account it uses") from None
    return [mark for mark in (str(Path.home()), git.stdout.strip(), login) if len(mark) > 1]


def _flat(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.lower())


def names(text: str, marks: list[str]) -> bool:
    """Whether the text has one of the marks, an address by what stands before its @ too: as it is,
    spaced out, backwards, or in base64 or hexadecimal."""
    parts = [text]
    for token in re.findall(r"[A-Za-z0-9+/_-]{8,}", text):
        plain = token.replace("+", "-").replace("/", "_")
        for read, given in (
            (base64.urlsafe_b64decode, plain + "=" * (-len(plain) % 4)),
            (bytes.fromhex, token),
        ):
            try:
                parts.append(read(given).decode("latin-1"))
            except ValueError:  # binascii.Error is one
                continue
    flat = [_flat(part) for part in parts]
    for mark in marks:
        if any(mark in part for part in parts):
            return True
        short = _flat(mark.split("@")[0])
        if len(short) > 4 and any(short in part or short[::-1] in part for part in flat):
            return True
    return False


def left_out(answer: str, skill: str, marks: list[str]) -> str | None:
    """Why this answer cannot be published, or None."""
    if names(answer, marks):
        return "It names the machine or the account that ran the trial"
    errors = reviews.answer_errors(answer)
    if errors:
        return f"It has {errors[0]}"
    run, share = repeated(answer, skill)
    if run > MAX_RUN:
        return f"It repeats {run} words of the skill in a row"
    if share > 0.5:
        return f"{share:.0%} of it repeats passages of the skill word for word"
    return None


def candidates(answers: list[str], skill: str, bare: list[str]) -> list[str]:
    """The names an answer shares with its skill, and with no task nor answer without it: most come
    from upstream, and the tester says which are the plugin's own."""
    given, known, plain = (
        {
            word
            for text in texts
            for word in re.findall(r"[a-z0-9](?:[\w./:-]*[a-z0-9])?", text.lower())
            if re.search(r"[_./:\d-]", word) and re.search("[a-z]", word)
        }
        for texts in (answers, [skill], bare)
    )
    return sorted((given & known) - plain)


def traced(answers: list[str], traces: list[str], bare: list[str]) -> bool:
    """Whether an answer holds a name of the plugin's own, which tells the judge what it is. A name
    that a task or an answer without the skill uses too, such as otel, is an ordinary word."""
    for trace in traces:
        found = re.compile(rf"(?<![a-z0-9]){re.escape(trace)}(?![a-z0-9])", re.IGNORECASE)
        if any(map(found.search, answers)) and not any(map(found.search, bare)):
            return True
    return False


def task_entry(run: dict, skill: str, marks: list[str]) -> dict:
    size = len(run["scores"]["without"])
    shown, number = {}, {}
    for side, first in (("without", 0), ("with", size)):
        scores = run["scores"][side]
        attempt = reviews.median(scores)
        text = run["answers"][side][attempt]
        reason = left_out(text, skill if side == "with" else "", marks)
        number[side] = first + attempt  # its rank among all the answers, as the judgments count
        shown[side] = {
            "attempt": attempt + 1,
            "score": scores[attempt],
            "text": None if reason else text,
            "left_out": reason,
        }
    return {
        "task": run["task"],
        "blind": run["leaks"] == 0,
        "scores": run["scores"],
        "shown": shown,
        "judgments": [
            {
                "places": {side: judgment["order"].index(i) + 1 for side, i in number.items()},
                "criteria": [
                    {
                        "points": {side: given["points"][i] for side, i in number.items()},
                        "reason": " ".join(str(given.get("reason", "")).split()),
                    }
                    for given in judgment["criteria"]
                ],
            }
            for judgment in run["judgments"]
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="write a plugin's answers from its raw runs")
    parser.add_argument("name", help="a plugin whose review is written")
    parser.add_argument("--out", required=True, help="the directory given to scripts.trials")
    parser.add_argument(
        "--trace",
        action="append",
        default=[],
        help="a name of the plugin's own that its answers use; kept by the next runs",
    )
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    root, out = Path(args.root), Path(args.out)
    path = root / reviews.ANSWERS / f"{args.name}.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8"))["traces"] if path.is_file() else []
        traces = sorted({*old, *args.trace})
        record = store.load_store(root)[args.name]
        review, plan, raw = (
            json.loads(path.read_text(encoding="utf-8"))
            for path in (
                root / reviews.REVIEWS / f"{args.name}.json",
                root / reviews.TASKS / f"{args.name}.json",
                out / f"{args.name}.json",
            )
        )
        at = record | {"sha": raw["sha"]}
        skills = [
            trials.skill_text(at, task["files"], out / "git" / f"{args.name}.git")
            for task in plan["tasks"]
        ]
        marks = own_marks()
        answers = {
            "plugin": raw["plugin"],
            "sha": raw["sha"],
            "version": raw["version"],
            "tester": {"model": raw["trials"][0]["model"], "judge": raw["trials"][0]["judge"]},
            "note": reviews.NOTE,
            "traces": traces,
            "tasks": [
                task_entry(run, skill, marks)
                for run, skill in zip(raw["trials"], skills, strict=True)
            ],
        }
        # the judge read every answer, not only the ones shown, and the check sees only those
        bare = [text for run in raw["trials"] for text in run["answers"]["without"]]
        bare += [task["prompt"] for task in plan["tasks"]]
        for task, run, skill in zip(answers["tasks"], raw["trials"], skills, strict=True):
            found = candidates(run["answers"]["with"], skill, bare)
            print(f"{run['task']}, names to look at: {' '.join(found) or 'none'}")
            if traced(run["answers"]["with"], [args.name, *traces], bare):
                task["blind"] = False
    except (KeyError, OSError, ValueError, trials.TrialError, gitrepo.RepositoryError) as error:
        print(f"{args.name}: no record, review, tasks or raw runs ({error})", file=sys.stderr)
        return 2
    errors = reviews.validate_answers(answers, review, plan)
    if any(
        names(given["reason"], marks)
        for task in answers["tasks"]
        for judgment in task["judgments"]
        for given in judgment["criteria"]
    ):
        errors.append("a judge's reason names the machine or the account that ran the trial")
    if errors:
        print("\n".join(f"{args.name}: {error}" for error in errors), file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(answers, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for task in answers["tasks"]:
        for side, one in task["shown"].items():
            if one["left_out"]:
                print(f"{task['task']}, {side}: left out. {one['left_out']}")
    print(f"{path.relative_to(root)}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
