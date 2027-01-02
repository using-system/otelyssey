"""The reviews: one JSON file per tested plugin under reviews/, the tasks each was tried on, and the
answers a visitor can read."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from scripts import store

REVIEWS = Path("reviews")
TASKS = REVIEWS / "tasks"
ANSWERS = REVIEWS / "answers"  # written by scripts/answers.py, never by hand
FIELDS = (
    "plugin",
    "sha",
    "version",
    "tested_at",
    "tester",
    "method",
    "verdict",
    "best_for",
    "ratings",
    "trials",
    "strengths",
    "limits",
)
METHODS = ("with-without", "read-only")
RATINGS = ("usefulness", "accuracy", "clarity", "setup")
TRIAL = ("task", "without", "with", "why")
# usefulness is measured, never judged: from 1, one more for each of these mean gains reached.
# A useless text gained 0.9 in the method's control, and a mean gain over three tasks moves by 1.0
# to 1.3 by itself (two standard errors): under 2 points nothing is shown, and a loss counts from 1.
GAINS = (-1, 2, 3, 4.5)
TASK = ("task", "prompt", "files", "rubric", "facts", "sources")
# how long each text may be, in characters, and how many entries a list may have
LENGTHS = {"verdict": 300, "best_for": 200, "task": 160, "why": 400, "entry": 300}
ENTRIES = 6
POINTS = 10  # what a rubric adds up to
# the site and the pages show a review as plain text, and its author has just read a stranger's
# files: no markup, no link, no mention, no address
REFUSED = ("<", ">", "&", "`", "@", "://", "](", "www.")
# the account the marketplace belongs to: a review of its own plugins says so
OWNER = "using-system"
DISCLOSURE = "Disclosure:"
# what tells the judge that an answer had a skill: the word, a file of it, a word to the judge
LEAK_RE = re.compile(r"\bskills?\b|\bgraders?\b|\brubrics?\b|\.md\b", re.IGNORECASE)

# The answers. Every text of these files but the note comes from a model that read a stranger's
# files: it is data, never HTML nor a prompt. A page escapes it, the quotes too, shows a code block
# as text, makes no link or image of an address in it, and runs or sends nothing of it. "points"
# and "reason" follow the order of the task's rubric; a reason names the six answers by their
# number, and "places" says which numbers the two shown had in that judgment. "traces" are the names
# of the plugin's own found in its answers: a trial whose answers hold one was not blind.
# "unknown_packages" are the names the answer tells to install or pull that were not found in their
# registry, or are not what it says: a page warns the reader beside the answer.
NOTE = (
    "Written by a small model, not by the plugin's author, and not corrected. For each task, "
    "several answers were written on each side; the one shown has the median score, mistakes "
    "included. Check a command or a configuration before you use it: a package, an image or a "
    "model named here may not exist, or may not be what the answer says."
)
SIDES = ("without", "with")
TRACE_RE = re.compile(r"^[A-Za-z0-9._:/-]{2,60}\Z")  # a name, safe to type in a shell
PACKAGE_RE = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:/+-]{1,119}\Z")  # the same, with an npm scope
MAX_ANSWER = 16_000  # characters: a longer answer is left out, never cut
MAX_REASON = 1_000
# a folder of a machine, or a key that works somewhere: a model has none of them to give
PRIVATE_RE = re.compile(
    r"/Users/\w|/var/folders/|otelyssey-trial-|sk-ant-[\w-]{16}|gh[pousr]_\w{30}|github_pat_\w{20}"
    r"|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10}|glsa_\w{20}|NRAK-\w{20}"
    r"|eyJ[\w-]{10,}\.eyJ|BEGIN [A-Z ]*PRIVATE KEY"
)


def _text(value: object, name: str, length: int) -> list[str]:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        return [f"{name}: empty, or with a space at an end"]
    errors = []
    if len(value) > length:
        errors.append(f"{name}: {len(value)} characters, more than {length}")
    if not value.isprintable():
        errors.append(f"{name}: a character that does not print")
    found = [mark for mark in REFUSED if mark in value]
    if found:
        errors.append(f"{name}: not plain text ({' '.join(found)})")
    return errors


def _shape(value: object, fields: tuple[str, ...], name: str) -> list[str]:
    if not isinstance(value, dict) or set(value) != set(fields):
        return [f"{name}: exactly {', '.join(fields)}"]
    return []


def _score(value: object) -> bool:
    """A number from 0 to 10 with one decimal at most: a mean over the attempts."""
    return type(value) in (int, float) and 0 <= value <= 10 and round(value, 1) == value


def usefulness(trials: list[dict]) -> int | None:
    """The rating the trials give, None when nothing was tried."""
    if not trials:
        return None
    # in tenths: the scores have one decimal, and a mean of them must not fall short of a bound
    gain = sum(round(10 * t["with"]) - round(10 * t["without"]) for t in trials)
    return 1 + sum(gain >= 10 * bound * len(trials) for bound in GAINS)


def validate_review(review: object) -> list[str]:
    """Every rule the review breaks by itself, one line each, empty when it is valid."""
    errors = _shape(review, FIELDS, "review")
    if errors:
        return errors
    if not isinstance(review["plugin"], str) or not store.NAME_RE.match(review["plugin"]):
        errors.append("plugin: not a plugin name")
    if not isinstance(review["sha"], str) or not store.SHA_RE.match(review["sha"]):
        errors.append("sha: not a 40-hex commit")
    if not isinstance(review["version"], str) or not store.PLAIN_RE.match(review["version"]):
        errors.append(f"version: {store.PLAIN_RULE}")
    try:
        if not store.DATE_RE.match(review["tested_at"]):
            raise ValueError
        date.fromisoformat(review["tested_at"])
    except (TypeError, ValueError):
        errors.append("tested_at: not a YYYY-MM-DD date")
    tester = review["tester"]
    # the model that did the tasks and the one that judged them, or the one that read the plugin
    models = ("model", "judge") if review["method"] == METHODS[0] else ("model",)
    if _shape(tester, models, "tester"):
        errors += _shape(tester, models, "tester")
    elif any(not isinstance(m, str) or not store.PLAIN_RE.match(m) for m in tester.values()):
        errors.append(f"tester: {store.PLAIN_RULE}")
    errors += _text(review["verdict"], "verdict", LENGTHS["verdict"])
    errors += _text(review["best_for"], "best_for", LENGTHS["best_for"])
    ratings = review["ratings"]
    if _shape(ratings, RATINGS, "ratings"):
        errors += _shape(ratings, RATINGS, "ratings")
    elif any(type(ratings[r]) is not int or not 1 <= ratings[r] <= 5 for r in RATINGS[1:]):
        errors.append("ratings: whole numbers from 1 to 5")
    for field in ("strengths", "limits"):
        entries = review[field]
        if not isinstance(entries, list) or not 1 <= len(entries) <= ENTRIES:
            errors.append(f"{field}: a list of 1 to {ENTRIES} texts")
        else:
            for i, entry in enumerate(entries, 1):
                errors += _text(entry, f"{field}[{i}]", LENGTHS["entry"])
    trials = review["trials"]
    if review["method"] not in METHODS:
        errors.append(f"method: {' or '.join(METHODS)}")
    elif not isinstance(trials, list) or bool(trials) != (review["method"] == "with-without"):
        errors.append("trials: a list, empty when read-only and only then")
    else:
        measured = True
        for i, trial in enumerate(trials, 1):
            name = f"trials[{i}]"
            if _shape(trial, TRIAL, name):
                errors += _shape(trial, TRIAL, name)
                measured = False
                continue
            errors += _text(trial["task"], f"{name}.task", LENGTHS["task"])
            errors += _text(trial["why"], f"{name}.why", LENGTHS["why"])
            if not _score(trial["without"]) or not _score(trial["with"]):
                errors.append(f"{name}: scores from 0 to 10, one decimal at most")
                measured = False
        if measured and isinstance(ratings, dict) and "usefulness" in ratings:
            given, due = ratings["usefulness"], usefulness(trials)
            if type(given) is not type(due) or given != due:
                errors.append(f"ratings.usefulness: {json.dumps(due)}, from the trials")
    return errors


def validate_tasks(plan: object, name: str) -> list[str]:
    """The tasks of a plugin: what is asked, the skill's files given, and the rubric, whose
    points add up to 10."""
    if _shape(plan, ("plugin", "tasks"), "tasks"):
        return _shape(plan, ("plugin", "tasks"), "tasks")
    errors = [] if plan["plugin"] == name else ["plugin: not the file's name"]
    if not isinstance(plan["tasks"], list) or not plan["tasks"]:
        return [*errors, "tasks: not a list of tasks"]
    for i, task in enumerate(plan["tasks"], 1):
        where = f"tasks[{i}]"
        if _shape(task, TASK, where):
            errors += _shape(task, TASK, where)
            continue
        errors += _text(task["task"], f"{where}.task", LENGTHS["task"])
        if not isinstance(task["prompt"], str) or not task["prompt"].strip():
            errors.append(f"{where}.prompt: empty")
        for field in ("files", "facts", "sources"):
            values = task[field]
            if not values or not store._strings(values) or not all(values):
                errors.append(f"{where}.{field}: not a list of texts")
        if store._strings(task["files"]) and any(
            not store.PLAIN_PATH_RE.match(f) or ".." in f.split("/") for f in task["files"]
        ):
            errors.append(f"{where}.files: not paths inside the plugin")
        rubric = task["rubric"]
        if not isinstance(rubric, list) or any(
            _shape(item, ("points", "criterion"), "")
            or type(item["points"]) is not int
            or item["points"] < 1
            or not isinstance(item["criterion"], str)
            or not item["criterion"].strip()
            for item in rubric
        ):
            errors.append(f"{where}.rubric: a list of points and criterion")
        elif sum(item["points"] for item in rubric) != POINTS:
            errors.append(f"{where}.rubric: its points do not add up to {POINTS}")
    return errors


def median(scores: list[float]) -> int:
    """The attempt to show: the median score, the first one written when several have it."""
    return scores.index(sorted(scores)[len(scores) // 2])


def answer_errors(text: object, most: int = MAX_ANSWER) -> list[str]:
    """What keeps a model's text out of a page, empty when nothing does."""
    if not isinstance(text, str) or not text.strip():
        return ["no text"]
    errors = [] if len(text) <= most else [f"{len(text)} characters, more than {most}"]
    if any(not c.isprintable() and c not in "\n\t" for c in text):
        errors.append("a hidden character")
    if PRIVATE_RE.search(text):
        errors.append("a machine's folder or what looks like a key")
    return errors


def holds(text: str, name: str) -> bool:
    """Whether the text has this name, and not only a longer one."""
    return bool(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text))


def _shown_errors(task: dict, side: str, trial: dict, rubric: list[dict]) -> list[str]:
    """One side of a task: the answer shown is the median one, and its points make its score."""
    scores, shown = task["scores"][side], task["shown"][side]
    errors = _shape(shown, ("attempt", "score", "text", "left_out", "unknown_packages"), side)
    if errors:
        return errors
    unknown = shown["unknown_packages"]
    if not store._strings(unknown) or not all(map(PACKAGE_RE.match, unknown)):
        errors.append(f"{side}: unknown_packages: not a list of plain names")
    elif not all(holds(str(shown["text"] or ""), name) for name in unknown):
        errors.append(f"{side}: unknown_packages: a name that is not in the answer")
    if round(sum(scores) / len(scores), 1) != trial[side]:
        errors.append(f"{side}: the scores do not make the review's")
    attempt = median(scores)
    if shown["attempt"] != attempt + 1 or shown["score"] != scores[attempt]:
        errors.append(f"{side}: not the answer with the median score")
    if (shown["text"] is None) == (shown["left_out"] is None):
        errors.append(f"{side}: a text, or the reason why it is left out")
    elif shown["text"] is None:
        errors += _text(shown["left_out"], f"{side}.left_out", LENGTHS["entry"])
    else:
        errors += [f"{side}: {error}" for error in answer_errors(shown["text"])]
        if task["blind"] and LEAK_RE.search(str(shown["text"])):
            errors.append(f"{side}: names a skill, and the trial is said to be blind")
    total = 0
    for judgment in task["judgments"]:
        points = [given["points"][side] for given in judgment["criteria"]]
        if any(
            type(p) is not int or not 0 <= p <= item["points"]
            for p, item in zip(points, rubric, strict=True)
        ):
            return [*errors, f"{side}: points outside the rubric"]
        total += sum(points)
    if total / len(task["judgments"]) != shown["score"]:
        errors.append(f"{side}: the points do not make the score")
    return errors


def _task_errors(task: object, trial: dict, rubric: list[dict]) -> list[str]:
    errors = _shape(task, ("task", "blind", "scores", "shown", "judgments"), "fields")
    if errors:
        return errors
    if task["task"] != trial["task"] or type(task["blind"]) is not bool:
        return ["not the review's task, or blind is not true or false"]
    if task["blind"] == ("not blind" in trial["why"].lower()):
        errors.append("blind: the review's why says 'not blind' when the trial was not, only then")
    for field in ("scores", "shown"):
        errors += _shape(task[field], SIDES, field)
    judgments = task["judgments"]
    if not isinstance(judgments, list) or not judgments:
        return [*errors, "judgments: not a list"]
    for judgment in judgments:
        errors += _shape(judgment, ("places", "criteria"), "judgment")
    if errors:
        return errors
    counts = {len(s) if isinstance(s, list) else 0 for s in task["scores"].values()}
    if len(counts) != 1 or not max(counts) % 2:
        return ["scores: the same odd number on each side"]
    if any(type(x) not in (int, float) for s in task["scores"].values() for x in s):
        return ["scores: numbers"]
    for judgment in judgments:
        errors += _shape(judgment["places"], SIDES, "places")
        given = judgment["criteria"]
        if not isinstance(given, list) or len(given) != len(rubric):
            return [*errors, "criteria: not those of the rubric"]
        for one in given:
            errors += _shape(one, ("points", "reason"), "criterion")
            if not errors:
                errors += _shape(one["points"], SIDES, "points")
                errors += [f"reason: {e}" for e in answer_errors(one["reason"], MAX_REASON)]
        places = [] if errors else [judgment["places"][side] for side in SIDES]
        if any(type(p) is not int or not 1 <= p <= 2 * max(counts) for p in places):
            errors.append("places: not numbers of the answers")
    if errors:
        return errors
    return [e for side in SIDES for e in _shown_errors(task, side, trial, rubric)]


def validate_answers(answers: object, review: dict | None, plan: dict | None) -> list[str]:
    """The answers go with the review: same plugin, commit, models, tasks and scores."""
    fields = ("plugin", "sha", "version", "tester", "note", "traces", "tasks")
    errors = _shape(answers, fields, "answers")
    if errors:
        return errors
    if review is None or plan is None or review["method"] != METHODS[0]:
        return ["no valid review with trials for this plugin"]
    for field in ("plugin", "sha", "version", "tester"):
        if answers[field] != review[field]:
            errors.append(f"{field}: not the review's")
    errors += [f"note: {error}" for error in answer_errors(answers["note"], MAX_REASON)]
    if not store._strings(answers["traces"]) or not all(map(TRACE_RE.match, answers["traces"])):
        errors.append("traces: not a list of plain names")
    tasks = answers["tasks"]
    if not isinstance(tasks, list) or len(tasks) != len(review["trials"]):
        return [*errors, "tasks: not those of the review"]
    for i, (task, trial, planned) in enumerate(
        zip(tasks, review["trials"], plan["tasks"], strict=True), 1
    ):
        errors += [f"tasks[{i}]: {e}" for e in _task_errors(task, trial, planned["rubric"])]
    return errors


def validate_against(review: dict, record: dict | None, plan: dict | None) -> list[str]:
    """The rules that take the store's record and the plugin's tasks. A review of an older
    release is stale, not wrong."""
    if record is None:
        return ["plugin: not listed in the store"]
    errors = []
    if review["sha"] == record["sha"] and review["version"] != record["version"]:
        errors.append("version: not the record's at the same sha")
    if record["repository"].split("/")[0] == OWNER and not any(
        entry.startswith(DISCLOSURE) for entry in review["limits"]
    ):
        errors.append(f"limits: the marketplace owner's own plugin, one starts with {DISCLOSURE}")
    if review["method"] == "with-without":
        labels = [task["task"] for task in plan["tasks"]] if plan else []
        if [trial["task"] for trial in review["trials"]] != labels:
            errors.append(
                f"trials: not the tasks of {TASKS / review['plugin']}.json, all, in order"
            )
    return errors


def remaining(records: dict[str, dict], reviewed: dict[str, dict]) -> list[tuple[str, str]]:
    """What is to test, in order: never tested, the longest listed first, then the reviews of
    another release than the one listed, the oldest first."""
    never = [(r["admitted_at"], name) for name, r in records.items() if name not in reviewed]
    stale = [
        (review["tested_at"], name)
        for name, review in reviewed.items()
        if name in records and review["sha"] != records[name]["sha"]
    ]
    return [(name, "never tested") for _, name in sorted(never)] + [
        (name, f"tested at {reviewed[name]['version']}, listed at {records[name]['version']}")
        for _, name in sorted(stale)
    ]


def _read(path: Path) -> tuple[object, list[str]]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), []
    except ValueError as error:
        return None, [f"not JSON ({error})"]


def load(root: Path, records: dict[str, dict]) -> tuple[dict[str, dict], dict[Path, list[str]]]:
    """The valid reviews by plugin, and the errors of each file that has some."""
    plans: dict[str, dict] = {}
    valid: dict[str, dict] = {}
    failures: dict[Path, list[str]] = {}
    for path in sorted((root / TASKS).glob("*.json")):
        plan, errors = _read(path)
        errors = errors or validate_tasks(plan, path.stem)
        if not errors and path.stem not in records:
            errors = ["plugin: not listed in the store"]
        if errors:
            failures[path] = errors
        else:
            plans[path.stem] = plan
    for path in sorted((root / REVIEWS).glob("*.json")):
        review, errors = _read(path)
        errors = errors or validate_review(review)
        if not errors and review["plugin"] != path.stem:
            errors = ["plugin: not the file's name"]
        if not errors:
            errors = validate_against(review, records.get(path.stem), plans.get(path.stem))
        if errors:
            failures[path] = errors
        else:
            valid[path.stem] = review
    for path in sorted((root / ANSWERS).glob("*.json")):
        answers, errors = _read(path)
        errors = errors or validate_answers(answers, valid.get(path.stem), plans.get(path.stem))
        if errors:
            failures[path] = errors
    return valid, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="check the reviews, or list what is to test")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="validate every review and its tasks")
    mode.add_argument("--todo", action="store_true", help="list what remains to test, in order")
    parser.add_argument("--root", default=".", help="the repository root")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not (root / ".store").is_dir():
        print(f"{root / '.store'}: no such directory", file=sys.stderr)
        return 2
    try:
        records = store.load_store(root)
    except ValueError as error:
        print(f"the store cannot be read: {error}", file=sys.stderr)
        return 2
    valid, failures = load(root, records)
    if args.todo:
        for name, reason in remaining(records, valid):
            print(f"{name}\t{reason}")
        return 0
    for path, errors in failures.items():
        for error in errors:
            print(f"{path.relative_to(root)}: {error}", file=sys.stderr)
    to_test = len(remaining(records, valid))
    print(f"{len(valid)} valid review(s), {len(failures)} failing file(s), {to_test} to test")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
