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


# what comes after these is installed or pulled, up to the end of the command
INSTALL_RE = re.compile(
    r"\b(?:pip3?(?: -\S+)* install|pipx (?:install|run)|uvx|uv (?:add|pip install)"
    r"|uv tool (?:install|run)|poetry add|(?:conda|mamba) install|npm (?:install|i|add|exec)"
    r"|npx|bunx|bun (?:add|x)"
    r"|(?:yarn|pnpm) (?:add|dlx|i|install|global add)|gem install|bundle add|cargo (?:add|install)"
    r"|go (?:get|install)|composer (?:global )?require|dotnet (?:add|tool install)|nuget install"
    r"|Install-(?:Package|Module)|brew (?:install|tap)|(?:apt|apt-get|yum|dnf|snap|choco|winget)"
    r" (?:-\S+ )*install|apk add|helm (?:install|upgrade|pull|repo add)|(?:docker|podman)"
    r" (?:run|pull)|git clone|extension (?:add|install)|krew install)\s+([^;&|\n`]+)"
)
# a name in a place that needs no command: a manifest, a workflow, an import, a download, an image
NAMED_RE = re.compile(
    r"""\b(?:uses|image|chart|repository):\s*["']?([^\s"',#]+)"""
    r"""|^[ \t]*FROM\s+([a-z0-9][^\s]*)"""
    r"""|^[ \t]*["']?([\w.@/-]+)(?:\[[\w,-]+\])?\s*(?:==|>=|~=)\s*\d"""
    r"""|^[ \t]*["'](@?[\w./-]+)["']\s*:\s*["'][\^~]?\d"""
    r"""|<artifactId>([^<]+)<|\b(?:implementation|api|classpath)[ (]+["']([^"']+)["']"""
    r"""|(?:\bfrom|\brequire\(|\bimport)\s*["']([^"'.][^"']*)["']"""
    r"""|["']((?:github\.com|gopkg\.in|golang\.org|go\.[\w.]+)/[^"']+)["']"""
    r"""|\b(?:curl|wget)\b[^\n|;]*?\s["']?(https://[^\s"']+)"""
    r"""|(?<![\w./-])(?=[\w.-]*/)([a-z0-9][\w./-]*:v?\d[\w.-]*)"""
    r"""|(?:--model[ =]|\b(?:model|MODEL)["']?\s*[=:]\s*|\bvllm serve |from_pretrained\()"""
    r"""["']?([\w.-]+/[\w.-]+)""",
    re.MULTILINE,
)


# what a name carries beside itself: extras, a version
EXTRA_RE = re.compile(r"(?:\[|[=<>~!]=|[<>]|=\d|@[\^~]).*", re.DOTALL)
# the name does not exist, or belongs to somebody else
FREE = (
    "It tells to install a package under a name that no known publisher holds: whoever takes it "
    "chooses what is installed"
)


def packages(text: str) -> list[str]:
    """The names an answer tells to install or pull, found by pattern: some are options or files."""
    text = re.sub(r"\\\n\s*", " ", text)  # a command goes on after a backslash
    # ["pip", "install", "x"] and "command": "npx", "args": ["x"] are commands too
    line = re.sub(r"""["'],\s*(?:"args":\s*\[\s*)?["']""", " ", text)
    found = [word for command in INSTALL_RE.findall(line) for word in command.split()]
    found += [name for names in NAMED_RE.findall(text) for name in names if name]
    words = {EXTRA_RE.sub("", word.strip("\"'()[]{},")) for word in found}
    words = {word.strip("\"'") for word in words}
    return sorted(w for w in words if reviews.PACKAGE_RE.match(w) and re.search("[A-Za-z]", w))


def task_entry(
    run: dict, skill: str, marks: list[str], unknown: list[str], free: list[str], out: dict
) -> dict:
    size = len(run["scores"]["without"])
    shown, number = {}, {}
    for side, first in (("without", 0), ("with", size)):
        scores = run["scores"][side]
        attempt = reviews.median(scores)
        text = run["answers"][side][attempt]
        reason = left_out(text, skill if side == "with" else "", marks)
        if not reason and any(reviews.holds(text, name) for name in free):
            reason = FREE
        reason = reason or out.get((run["task"], side, attempt + 1))
        number[side] = first + attempt  # its rank among all the answers, as the judgments count
        shown[side] = {
            "attempt": attempt + 1,
            "score": scores[attempt],
            "text": None if reason else text,
            "left_out": reason,
            "unknown_packages": [n for n in unknown if not reason and reviews.holds(text, n)],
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
    parser.add_argument(
        "--unknown",
        action="append",
        default=[],
        help="a package its answers name that does not exist; kept by the next runs",
    )
    parser.add_argument(
        "--free",
        action="append",
        default=[],
        help="one that anybody could register: its answer is left out, and its name kept nowhere",
    )
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    root, out = Path(args.root), Path(args.out)
    path = root / reviews.ANSWERS / f"{args.name}.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        traces = sorted({*old.get("traces", []), *args.trace})
        before = [one for task in old.get("tasks", []) for one in task["shown"].values()]
        unknown = {name for one in before for name in one.get("unknown_packages", [])}
        unknown = sorted({*unknown, *args.unknown})
        record = store.load_store(root)[args.name]
        review, plan, raw = (
            json.loads(path.read_text(encoding="utf-8"))
            for path in (
                root / reviews.REVIEWS / f"{args.name}.json",
                root / reviews.TASKS / f"{args.name}.json",
                out / f"{args.name}.json",
            )
        )
        # an answer left out stays out as long as the plugin is at the same commit: the file says
        # why, and never the name that was free. Another commit has other answers.
        gone = {
            (task["task"], side, one["attempt"]): one["left_out"]
            for task in (old["tasks"] if old.get("sha") == raw["sha"] else [])
            for side, one in task["shown"].items()
        }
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
                task_entry(run, skill, marks, unknown, args.free, gone)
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
    shown = [one for task in answers["tasks"] for one in task["shown"].values()]
    for name in args.unknown:
        if not any(name in one["unknown_packages"] for one in shown):
            errors.append(f"--unknown {name}: in no answer shown")
    median = [
        run["answers"][side][reviews.median(run["scores"][side])]
        for run in raw["trials"]
        for side in reviews.SIDES
    ]
    for name in args.free:
        if not any(reviews.holds(text, name) for text in median):
            errors.append(f"--free {name}: in no median answer")
        if any(
            reviews.holds(given["reason"], name)
            for task in answers["tasks"]
            for judgment in task["judgments"]
            for given in judgment["criteria"]
        ):
            errors.append("a judge's reason names a package given with --free")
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
            if one["text"] and (named := packages(one["text"])):
                print(f"{task['task']}, {side}, packages to look up: {' '.join(named)}")
            if one["left_out"]:
                print(f"{task['task']}, {side}: left out. {one['left_out']}")
    print(f"{path.relative_to(root)}: {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
