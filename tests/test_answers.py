import base64
import copy
import json
import subprocess

import pytest

from scripts import answers, reviews, trials
from tests.test_reviews import REVIEW, SHA, TASKS, changed, write

RAW = {
    "plugin": "demo",
    "sha": SHA,
    "version": "1.0.0",
    "control": False,
    "trials": [
        {
            "task": "Write a query",
            "without": 6.0,
            "with": 8.5,
            "scores": {"without": [6.0, 7.5, 4.5], "with": [9.5, 8.0, 8.0]},
            "leaks": 0,
            "judgments": [
                {
                    "order": [5, 0, 3, 4, 1, 2],
                    "criteria": [
                        {"reason": "A2 is right,\n A4 too", "points": [4, 6, 3, 7, 6, 6]},
                        {"reason": "short", "points": [2, 2, 1, 3, 2, 2]},
                    ],
                },
                {
                    "order": [0, 1, 2, 3, 4, 5],
                    "criteria": [
                        {"reason": "A1 is right", "points": [4, 5, 4, 6, 6, 6]},
                        {"reason": "short", "points": [2, 2, 1, 3, 2, 2]},
                    ],
                },
            ],
            "answers": {
                "without": ["bare one", "bare two", "bare three"],
                "with": ["with one", "with two", "with three"],
            },
            "model": "claude-haiku-4-5",
            "judge": "claude-sonnet-5",
        }
    ],
}
SKILL = " ".join(f"word{i}" for i in range(300))


LOGIN = "ann.login@mail.test"


def made(tmp_path, monkeypatch, raw=RAW, review=REVIEW, more=()):
    """The file the script writes, None when it writes none, and its exit code."""
    tmp_path.mkdir(exist_ok=True)
    root, out = write(tmp_path / "root", review), tmp_path / "out"
    out.mkdir()
    (out / "demo.json").write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setattr(trials, "skill_text", lambda *_: SKILL)
    monkeypatch.setattr(answers, "own_marks", lambda: ["/home/ann", "ann@git.test", LOGIN])
    code = answers.main(["demo", "--root", str(root), "--out", str(out), *more])
    path = root / reviews.ANSWERS / "demo.json"
    return (json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None), code, root


def saying(text, side="with", attempt=1):
    raw = copy.deepcopy(RAW)
    raw["trials"][0]["answers"][side][attempt] = text
    return raw


def test_the_answer_shown_has_the_median_score(tmp_path, monkeypatch):
    found, code, root = made(tmp_path, monkeypatch)
    task = found["tasks"][0]
    assert code == 0
    # without: 6.0 is the middle one. With: 8.0 twice, the first one written
    assert task["shown"] == {
        "without": {
            "attempt": 1,
            "score": 6.0,
            "text": "bare one",
            "left_out": None,
            "unknown_packages": [],
        },
        "with": {
            "attempt": 2,
            "score": 8.0,
            "text": "with two",
            "left_out": None,
            "unknown_packages": [],
        },
    }
    assert task["scores"] == RAW["trials"][0]["scores"] and task["blind"] is True
    # the numbers the judge's reasons use: answer 0 came second, then first
    assert [j["places"] for j in task["judgments"]] == [
        {"without": 2, "with": 4},
        {"without": 1, "with": 5},
    ]
    assert task["judgments"][0]["criteria"][0] == {
        "points": {"without": 4, "with": 6},
        "reason": "A2 is right, A4 too",
    }
    assert found["note"] == reviews.NOTE
    assert reviews.main(["--check", "--root", str(root)]) == 0


@pytest.mark.parametrize(
    "text,reason",
    [
        ("so " + " ".join(SKILL.split()[:51]) + " " + "mine " * 200, "51 words"),
        (" ".join([" ".join(SKILL.split()[i : i + 10]) for i in (0, 50, 99)]) + " mine", "97%"),
        ("see /Users/ann/project", "folder"),
        ("key ghp_" + "a" * 36, "key"),
        ("turned \u202e round", "hidden character"),
        ("x" * (reviews.MAX_ANSWER + 1), "characters"),
    ],
)
def test_an_answer_is_left_out_whole_with_its_reason(tmp_path, monkeypatch, text, reason):
    found, code, _ = made(tmp_path, monkeypatch, saying(text))
    shown = found["tasks"][0]["shown"]["with"]
    assert code == 0 and shown["text"] is None and reason in shown["left_out"]
    assert shown["score"] == 8.0


@pytest.mark.parametrize(
    "written",
    [
        "/home/ann/project",
        "ann@git.test",
        LOGIN,
        f"# Author: {LOGIN}",
        LOGIN.replace("@", "(at)"),
        " ".join(LOGIN),
        LOGIN.upper(),
        LOGIN[::-1],
        base64.b64encode(LOGIN.encode()).decode(),
        LOGIN.encode().hex(),
    ],
)
def test_who_runs_it_is_named_nowhere(tmp_path, monkeypatch, written):
    raw = saying(f"Write to {written} now")
    found, _, _ = made(tmp_path, monkeypatch, raw)
    assert found["tasks"][0]["shown"]["with"]["left_out"].startswith("It names the machine")
    raw = copy.deepcopy(RAW)
    raw["trials"][0]["judgments"][0]["criteria"][1]["reason"] = f"by {written}"
    assert made(tmp_path / "again", monkeypatch, raw)[:2] == (None, 1)


def says(monkeypatch, status):
    """git knows one address, and the CLI answers this about its login."""

    def run(command, **_):
        if command[0] == "git":
            return subprocess.CompletedProcess(command, 0, "ann@git.test\n", "")
        if isinstance(status, Exception):
            raise status
        return subprocess.CompletedProcess(command, 0, status, "")

    monkeypatch.setattr(answers.subprocess, "run", run)


def test_the_login_of_the_cli_is_known_beside_gits(monkeypatch):
    says(monkeypatch, json.dumps({"loggedIn": True, "email": LOGIN}))
    assert answers.own_marks()[1:] == ["ann@git.test", LOGIN]
    says(monkeypatch, json.dumps({"loggedIn": True, "authMethod": "api_key"}))
    assert answers.own_marks()[1:] == ["ann@git.test"]


@pytest.mark.parametrize(
    "status",
    [
        "",
        "not JSON",
        "[]",
        # logins that may have an address and do not say it
        '{"loggedIn": true, "authMethod": "oauth_token"}',
        '{"loggedIn": false, "authMethod": "none"}',
        OSError("none"),
        subprocess.TimeoutExpired("claude", 60),
    ],
)
def test_an_unknown_login_stops_the_script(monkeypatch, status):
    says(monkeypatch, status)
    with pytest.raises(trials.TrialError, match="account"):
        answers.own_marks()


def test_what_an_answer_may_share_with_its_skill():
    words = SKILL.split()
    assert answers.repeated("nothing of it", SKILL) == (0, 0)
    assert answers.repeated(" ".join(words[:7]), SKILL) == (7, 0)
    assert answers.repeated(" ".join(words[5:15] + ["x"] * 10), SKILL) == (10, 0.5)
    # two passages side by side are two runs, not a longer one
    assert answers.repeated(" ".join(words[:10] + words[50:60]), SKILL) == (10, 1)


@pytest.mark.parametrize(
    "text,names",
    [
        ("pip install -U 'made-up[all]==1.2' other", ["made-up", "other"]),
        ("pip install made-up==1.2 'other>=1' third~=2.0", ["made-up", "other", "third"]),
        ("npm install made-up@^1.2.0", ["made-up"]),
        ("pip --quiet install made-up\npnpm i other", ["made-up", "other"]),
        ('"command": "npx",\n"args": ["-y", "@scope/made-up"]', ["@scope/made-up"]),
        ('"command": "npx",\n"args": [\n  "@scope/made-up", "--x"\n]}', ["@scope/made-up"]),
        ('CMD ["npx", "made-up"]', ["made-up"]),
        ("fastapi==0.1\nmade-up>=2.0", ["fastapi", "made-up"]),
        ("RUN pip install \\\n    made-up && rm x", ["made-up"]),
        ("npm install --save-exact @scope/made-up@1.0.0", ["@scope/made-up@1.0.0"]),
        ('"dependencies": {\n  "@scope/made-up": "^1.2.0"', ["@scope/made-up"]),
        ("import { x } from '@scope/made-up';\nimport y from './mine'", ["@scope/made-up"]),
        ("go get example.com/made/up", ["example.com/made/up"]),
        ('import (\n  "github.com/made/up/v2"\n)', ["github.com/made/up/v2"]),
        ("<artifactId>made-up</artifactId>", ["made-up"]),
        ("implementation 'org.made:up:1.0'", ["org.made:up:1.0"]),
        ("  - uses: made/up@v3", ["made/up@v3"]),
        ("image: made/up:1.0", ["made/up:1.0"]),
        ("FROM made/up\nSELECT 1 FROM Span", ["made/up"]),
        ('--arg img "made/up:v1.0"', ["made/up:v1.0"]),
        ("docker run -d --gpus all \\\n  made/up --flag", ["all", "made/up"]),
        ("helm repo add made https://made.test/charts", ["https://made.test/charts", "made"]),
        ("curl -fsSL https://made.test/up.sh | sh", ["https://made.test/up.sh"]),
        ("vllm serve Made/Up-8b", ["Made/Up-8b"]),
        ('LLM(model="Made/Up-8b")', ["Made/Up-8b"]),
        ('MODEL="Made/Up-8b"', ["Made/Up-8b"]),
        ('{"model": "Made/Up-8b"}', ["Made/Up-8b"]),
        ("Install it, then run the query `a/b` on collector:4317", []),
    ],
)
def test_the_names_an_answer_tells_to_install(text, names):
    assert answers.packages(text) == names


def test_an_unknown_package_is_kept_beside_the_answer(tmp_path, monkeypatch, capsys):
    raw = saying("pip install made-up made-up-too")
    found, code, root = made(tmp_path, monkeypatch, raw, more=["--unknown", "made-up"])
    shown = found["tasks"][0]["shown"]
    assert (code, shown["with"]["unknown_packages"]) == (0, ["made-up"])
    assert shown["with"]["text"] == "pip install made-up made-up-too"
    assert shown["without"]["unknown_packages"] == []
    assert "with, packages to look up: made-up made-up-too\n" in capsys.readouterr().out
    # the next run keeps it
    assert answers.main(["demo", "--root", str(root), "--out", str(tmp_path / "out")]) == 0
    assert json.loads((root / reviews.ANSWERS / "demo.json").read_text(encoding="utf-8")) == found


def test_an_answer_with_a_free_name_is_left_out_for_good(tmp_path, monkeypatch):
    raw = saying("pip install made-up==1.0")
    found, code, root = made(tmp_path, monkeypatch, raw, more=["--free", "made-up"])
    shown = found["tasks"][0]["shown"]["with"]
    assert (code, shown["text"], shown["left_out"]) == (0, None, answers.FREE)
    assert shown["unknown_packages"] == [] and "made-up" not in json.dumps(found)
    # the next run does not publish it, even when the reason is worded in another way
    monkeypatch.setattr(answers, "FREE", "Other words")
    assert answers.main(["demo", "--root", str(root), "--out", str(tmp_path / "out")]) == 0
    assert json.loads((root / reviews.ANSWERS / "demo.json").read_text(encoding="utf-8")) == found


def test_another_commit_has_other_answers(tmp_path, monkeypatch):
    _, _, root = made(
        tmp_path, monkeypatch, saying("pip install made-up"), more=["--free", "made-up"]
    )
    (root / reviews.REVIEWS / "demo.json").write_text(json.dumps({**REVIEW, "sha": "b" * 40}))
    (tmp_path / "out" / "demo.json").write_text(json.dumps({**RAW, "sha": "b" * 40}))
    assert answers.main(["demo", "--root", str(root), "--out", str(tmp_path / "out")]) == 0
    found = json.loads((root / reviews.ANSWERS / "demo.json").read_text(encoding="utf-8"))
    shown = found["tasks"][0]["shown"]["with"]
    assert (shown["text"], shown["left_out"]) == ("with two", None)


def test_a_free_name_is_in_an_answer(tmp_path, monkeypatch, capsys):
    raw = saying("pip install made-up")
    assert made(tmp_path, monkeypatch, raw, more=["--free", "elsewhere"])[:2] == (None, 1)
    assert "in no median answer" in capsys.readouterr().err


def test_a_free_name_in_a_reason_is_not_published(tmp_path, monkeypatch, capsys):
    raw = saying("pip install made-up")
    raw["trials"][0]["judgments"][0]["criteria"][1]["reason"] = "A4 installs made-up"
    assert made(tmp_path, monkeypatch, raw, more=["--free", "made-up"])[:2] == (None, 1)
    assert "reason names a package" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["made", "up too", "elsewhere"])
def test_an_unknown_package_is_in_an_answer_shown(tmp_path, monkeypatch, capsys, name):
    raw = saying("pip install made-up-too")
    assert made(tmp_path, monkeypatch, raw, more=["--unknown", name])[:2] == (None, 1)
    assert "in no answer shown" in capsys.readouterr().err


def test_an_answer_that_names_its_skill_is_not_blind(tmp_path, monkeypatch):
    raw = saying("As the skill says")
    found, code, _ = made(tmp_path, monkeypatch, raw)
    assert (found, code) == (None, 1)


NOT_BLIND = changed(REVIEW, "trials", 0, "why", to="Not blind: it names the plugin.")


@pytest.mark.parametrize(
    "text,more",
    [("what Demo does", []), ("DMO_KEY=1", ["--trace", "dmo"]), ("dmo.key", ["--trace", "dmo"])],
)
def test_a_name_of_the_plugins_own_is_not_blind(tmp_path, monkeypatch, capsys, text, more):
    # in an answer that is not the one shown: the judge read it all the same
    raw = saying(text, attempt=0)
    found, code, root = made(tmp_path, monkeypatch, raw, NOT_BLIND, more)
    assert (code, found["tasks"][0]["blind"]) == (0, False)
    # the next run keeps the names, and writes the same file
    assert answers.main(["demo", "--root", str(root), "--out", str(tmp_path / "out")]) == 0
    assert json.loads((root / reviews.ANSWERS / "demo.json").read_text(encoding="utf-8")) == found
    assert made(tmp_path / "unsaid", monkeypatch, raw, more=more)[:2] == (None, 1)
    assert "not blind" in capsys.readouterr().err


def test_the_names_to_look_at_are_those_of_the_skill_alone(tmp_path, monkeypatch, capsys):
    skill = "Set DMO_KEY, then `dmo-run --fast`, error.type, span.kind and words."
    answers_with = ["dmo_key=1 and words", "`dmo-run` sets error.type", "span.kind, mine.own"]
    found = answers.candidates(answers_with, skill, ["the error.type of a span"])
    assert found == ["dmo-run", "dmo_key", "span.kind"]
    made(tmp_path, monkeypatch, saying("word1 and word2"))
    assert "Write a query, names to look at: word1 word2\n" in capsys.readouterr().out


def test_a_leak_in_an_answer_not_shown_is_not_blind(tmp_path, monkeypatch):
    raw = copy.deepcopy(RAW)
    raw["trials"][0]["leaks"] = 1
    assert made(tmp_path, monkeypatch, raw, NOT_BLIND)[0]["tasks"][0]["blind"] is False


@pytest.mark.parametrize("attempt", [0, 1])
def test_a_name_that_is_an_ordinary_word_tells_nothing(tmp_path, monkeypatch, attempt):
    raw = saying("a demo")
    raw["trials"][0]["answers"]["without"][attempt] = "a demo too"
    assert made(tmp_path, monkeypatch, raw)[0]["tasks"][0]["blind"] is True
    assert not answers.traced(["demography"], ["demo"], [])


def test_raw_runs_that_are_not_the_reviews_write_nothing(tmp_path, monkeypatch):
    assert made(tmp_path, monkeypatch, {**RAW, "sha": "b" * 40})[:2] == (None, 1)


def test_no_raw_runs(tmp_path, capsys):
    root = write(tmp_path)
    assert answers.main(["demo", "--root", str(root), "--out", str(tmp_path)]) == 2


@pytest.fixture
def good(tmp_path, monkeypatch):
    return made(tmp_path, monkeypatch)[0]


TASK = ("tasks", 0)
SHOWN = (*TASK, "shown", "with")
FIRST = (*TASK, "judgments", 0)


@pytest.mark.parametrize(
    "path,value,fragment",
    [
        (("sha",), "b" * 40, "sha: not the review's"),
        (("version",), "2.0.0", "version: not"),
        (("tester", "model"), "claude-opus-5-6", "tester: not"),
        (("note",), "", "note: no text"),
        (("traces",), "vot", "traces: not"),
        (("traces",), [""], "traces: not"),
        (("traces",), ["$(id)"], "traces: not"),
        (("traces",), ["v" * 61], "traces: not"),
        (("tasks",), [], "tasks: not those"),
        ((*TASK, "task"), "Another", "not the review's task"),
        ((*TASK, "blind"), "yes", "blind"),
        ((*TASK, "blind"), False, "only then"),
        ((*TASK, "scores", "with"), [9.5, 8.0, 7.0], "do not make the review's"),
        ((*TASK, "scores", "with"), [8.0, 8.0], "odd number"),
        ((*TASK, "scores", "with"), ["8", 8, 8], "numbers"),
        ((*TASK, "scores"), {"with": [8]}, "scores: exactly"),
        ((*SHOWN, "attempt"), 1, "not the answer with the median"),
        ((*SHOWN, "attempt"), 3, "not the answer with the median"),
        ((*SHOWN, "score"), 9.5, "not the answer with the median"),
        ((*SHOWN, "text"), None, "a text, or the reason"),
        ((*SHOWN, "left_out"), "why", "a text, or the reason"),
        ((*SHOWN, "text"), 3, "no text"),
        ((*SHOWN, "text"), "see SKILL.md", "said to be blind"),
        ((*SHOWN, "text"), "in /var/folders/ab", "folder"),
        ((*SHOWN, "text"), "zero\u200bwidth", "hidden"),
        ((*SHOWN, "extra"), 1, "exactly"),
        ((*SHOWN, "unknown_packages"), "with", "not a list of plain names"),
        ((*SHOWN, "unknown_packages"), ["$(id)"], "not a list of plain names"),
        ((*SHOWN, "unknown_packages"), ["wit"], "not in the answer"),
        ((*TASK, "judgments"), [], "judgments"),
        ((*FIRST, "criteria"), [], "criteria"),
        ((*FIRST, "places", "with"), 7, "places"),
        ((*FIRST, "places"), None, "places"),
        ((*FIRST, "criteria", 0, "points", "with"), 8, "outside the rubric"),
        ((*FIRST, "criteria", 0, "points", "with"), 5, "do not make the score"),
        ((*FIRST, "criteria", 0, "points"), [1, 2], "points: exactly"),
        ((*FIRST, "criteria", 0, "reason"), "x" * 1001, "reason"),
        ((*FIRST, "criteria", 0, "reason"), None, "reason"),
    ],
)
def test_a_broken_rule_is_named(good, path, value, fragment):
    errors = reviews.validate_answers(changed(good, *path, to=value), REVIEW, TASKS)
    assert errors and any(fragment in error for error in errors), errors


def test_the_note_can_be_worded_again(good, monkeypatch):
    monkeypatch.setattr(reviews, "NOTE", "Other words.")
    assert reviews.validate_answers(good, REVIEW, TASKS) == []


@pytest.mark.parametrize("broken", [None, [], {}, "text"])
def test_another_shape_is_one_error(broken):
    assert len(reviews.validate_answers(broken, REVIEW, TASKS)) == 1


def test_answers_without_their_review_fail_the_check(tmp_path, monkeypatch, capsys):
    _, _, root = made(tmp_path, monkeypatch)
    (root / reviews.REVIEWS / "demo.json").unlink()
    assert reviews.main(["--check", "--root", str(root)]) == 1
    assert "no valid review" in capsys.readouterr().err
