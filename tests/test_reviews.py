import copy
import json
from pathlib import Path

import pytest

from scripts import reviews, store
from tests.test_store import RECORD as OWN

ROOT = Path(__file__).parent.parent
SHA = "a" * 40
RECORD = {**OWN, "name": "demo", "repository": "acme/demo", "sha": SHA, "version": "1.0.0"}
TASKS = {
    "plugin": "demo",
    "tasks": [
        {
            "task": "Write a query",
            "prompt": "Write it.",
            "files": ["skills/demo/SKILL.md"],
            "rubric": [{"points": 7, "criterion": "right"}, {"points": 3, "criterion": "short"}],
            "facts": ["it exists"],
            "sources": ["https://example.com/docs"],
        }
    ],
}
REVIEW = {
    "plugin": "demo",
    "sha": SHA,
    "version": "1.0.0",
    "tested_at": "2027-01-02",
    "tester": {"model": "claude-haiku-4-5", "judge": "claude-sonnet-5"},
    "method": "with-without",
    "verdict": "It helps.",
    "best_for": "Teams that write queries",
    "ratings": {"usefulness": 3, "accuracy": 5, "clarity": 3, "setup": 2},
    "trials": [{"task": "Write a query", "without": 6, "with": 8.5, "why": "It names the field."}],
    "strengths": ["One clear example"],
    "limits": ["No word on errors"],
}


def changed(value, *path, to):
    value = copy.deepcopy(value)
    place = value
    for key in path[:-1]:
        place = place[key]
    place[path[-1]] = to
    return value


def write(root, review=REVIEW, tasks=TASKS, record=RECORD):
    store.write_record(root, record)
    (root / reviews.TASKS).mkdir(parents=True)
    if tasks:
        (root / reviews.TASKS / "demo.json").write_text(json.dumps(tasks), encoding="utf-8")
    if review:
        (root / reviews.REVIEWS / "demo.json").write_text(json.dumps(review), encoding="utf-8")
    return root


def test_a_valid_review_has_no_errors():
    assert reviews.validate_review(REVIEW) == []


def test_a_read_only_review_has_no_trial():
    review = {**REVIEW, "method": "read-only", "trials": [], "tester": {"model": "m"}}
    unmeasured = changed(review, "ratings", "usefulness", to=None)
    assert reviews.validate_review(unmeasured) == []
    assert reviews.validate_review(review) == ["ratings.usefulness: null, from the trials"]


@pytest.mark.parametrize(
    "pairs,rating",
    [
        ([(5, 4.4)], 1),
        ([(5, 4.5)], 2),
        ([(5, 6.4)], 2),
        ([(5, 6.5)], 3),
        ([(5, 8)], 4),
        ([(5, 9.4)], 4),
        ([(5, 9.5)], 5),
        # tenths that a sum of floats would leave just under the bound
        ([(0.1, 1.2), (0.2, 1.7), (0.3, 2.2)], 3),
        ([(9, 9), (2, 8), (3, 6)], 4),
    ],
)
def test_usefulness_is_read_from_the_mean_gain(pairs, rating):
    trials = [{"without": low, "with": high} for low, high in pairs]
    assert reviews.usefulness(trials) == rating


def test_nobody_rates_usefulness_by_hand():
    better = changed(REVIEW, "ratings", "usefulness", to=5)
    assert reviews.validate_review(better) == ["ratings.usefulness: 3, from the trials"]


@pytest.mark.parametrize(
    "path,value,fragment",
    [
        (("plugin",), "Bad_Name", "plugin"),
        (("sha",), "a" * 39, "sha"),
        (("sha",), "A" * 40, "sha"),
        (("version",), "1.0 <x>", "version"),
        (("tested_at",), "2027-02-30", "tested_at"),
        (("tested_at",), 20270102, "tested_at"),
        (("tested_at",), "2027-01-02T00:00:00Z", "tested_at"),
        (("tester",), {}, "tester"),
        (("tester",), {"model": "m"}, "tester"),
        (("tester",), {"model": "m", "judge": "j", "email": "x"}, "tester"),
        (("tester", "model"), "a model", "tester"),
        (("method",), "vibes", "method"),
        (("method",), "read-only", "trials"),
        (("trials",), [], "trials"),
        (("trials",), {}, "trials"),
        (("trials", 0, "with"), 11, "trials[1]"),
        (("trials", 0, "with"), -1, "trials[1]"),
        (("trials", 0, "with"), True, "trials[1]"),
        (("trials", 0, "with"), "9", "trials[1]"),
        (("trials", 0, "with"), 8.55, "trials[1]"),
        (("trials", 0, "with"), float("nan"), "trials[1]"),
        (("trials", 0, "why"), "x" * 401, "why"),
        (("trials", 0), {"task": "t"}, "trials[1]"),
        (("ratings",), {"usefulness": 5}, "ratings"),
        (("ratings", "clarity"), 0, "ratings"),
        (("ratings", "clarity"), 6, "ratings"),
        (("ratings", "clarity"), 4.5, "ratings"),
        (("ratings", "clarity"), True, "ratings"),
        (("verdict",), "", "verdict"),
        (("verdict",), " padded", "verdict"),
        (("verdict",), "x" * 301, "verdict"),
        (("verdict",), ["x"], "verdict"),
        (("best_for",), "x" * 201, "best_for"),
        (("strengths",), [], "strengths"),
        (("strengths",), "one", "strengths"),
        (("strengths",), ["x"] * 7, "strengths"),
        (("limits", 0), 3, "limits[1]"),
        # plain text: what a stranger's file could have slipped in the review
        (("verdict",), "two\nlines", "verdict"),
        (("verdict",), "hidden\u200btext", "verdict"),
        (("verdict",), "<img src=x>", "verdict"),
        (("verdict",), "a `span`", "verdict"),
        (("verdict",), "see https://evil.example", "verdict"),
        (("verdict",), "[click](evil)", "verdict"),
        (("verdict",), "write to a@b.example", "verdict"),
    ],
)
def test_a_broken_rule_is_named(path, value, fragment):
    errors = reviews.validate_review(changed(REVIEW, *path, to=value))
    assert errors and any(fragment in error for error in errors)


@pytest.mark.parametrize("review", [None, [], "x", {**REVIEW, "stars": 5}, {"plugin": "demo"}])
def test_another_shape_is_one_error(review):
    assert len(reviews.validate_review(review)) == 1


@pytest.mark.parametrize(
    "path,value",
    [
        (("plugin",), "other"),
        (("tasks",), []),
        (("tasks", 0), {"task": "t"}),
        (("tasks", 0, "prompt"), " "),
        (("tasks", 0, "files"), []),
        (("tasks", 0, "files"), ["../secret"]),
        (("tasks", 0, "files"), ["/etc/hosts"]),
        (("tasks", 0, "facts"), []),
        (("tasks", 0, "sources"), "x"),
        (("tasks", 0, "rubric"), []),
        (("tasks", 0, "rubric", 0, "points"), 8),
        (("tasks", 0, "rubric", 0, "points"), True),
        (("tasks", 0, "rubric", 0, "criterion"), ""),
    ],
)
def test_broken_tasks_are_refused(path, value):
    assert reviews.validate_tasks(TASKS, "demo") == []
    assert reviews.validate_tasks(changed(TASKS, *path, to=value), "demo")


def test_the_check_passes_with_a_review_and_without(tmp_path, capsys):
    assert reviews.main(["--check", "--root", str(write(tmp_path / "a"))]) == 0
    # an admission pull request holds the record alone
    assert reviews.main(["--check", "--root", str(write(tmp_path / "b", None, None))]) == 0
    assert "1 valid review(s), 0 failing file(s), 0 to test" in capsys.readouterr().out


def test_a_review_of_an_older_release_is_stale_not_wrong(tmp_path, capsys):
    root = write(tmp_path, record={**RECORD, "sha": "b" * 40, "version": "1.1.0"})
    assert reviews.main(["--check", "--root", str(root)]) == 0
    capsys.readouterr()
    assert reviews.main(["--todo", "--root", str(root)]) == 0
    assert capsys.readouterr().out == "demo\ttested at 1.0.0, listed at 1.1.0\n"


@pytest.mark.parametrize(
    "change,fragment",
    [
        ({"record": {**RECORD, "version": "2.0.0"}}, "version"),
        ({"tasks": None}, "not the tasks"),
        ({"tasks": changed(TASKS, "tasks", 0, "task", to="Another")}, "not the tasks"),
        ({"tasks": {**TASKS, "tasks": TASKS["tasks"] * 2}}, "not the tasks"),  # one is hidden
        ({"review": {**REVIEW, "plugin": "other"}}, "file's name"),
        ({"record": {**RECORD, "repository": "using-system/demo"}}, "Disclosure:"),
    ],
)
def test_the_check_fails_against_the_store_or_the_tasks(tmp_path, capsys, change, fragment):
    assert reviews.main(["--check", "--root", str(write(tmp_path, **change))]) == 1
    assert fragment in capsys.readouterr().err


def test_the_owners_plugin_passes_once_disclosed(tmp_path):
    review = {**REVIEW, "limits": ["Disclosure: it belongs to this marketplace's account."]}
    root = write(tmp_path, review, record={**RECORD, "repository": "using-system/demo"})
    assert reviews.main(["--check", "--root", str(root)]) == 0


def test_an_unknown_plugin_and_a_broken_file_are_refused(tmp_path, capsys):
    root = write(tmp_path)
    (root / ".store" / "demo.json").unlink()
    (root / reviews.REVIEWS / "broken.json").write_text("{", encoding="utf-8")
    assert reviews.main(["--check", "--root", str(root)]) == 1
    errors = capsys.readouterr().err
    assert "not listed" in errors and "broken.json: not JSON" in errors


def test_never_tested_comes_first_then_the_oldest_review():
    records = {
        "new": {**RECORD, "admitted_at": "2027-01-01"},
        "old": {**RECORD, "admitted_at": "2026-01-01"},
        "fresh": RECORD,
        "stale": {**RECORD, "sha": "b" * 40},
        "staler": {**RECORD, "sha": "b" * 40},
    }
    reviewed = {
        "fresh": REVIEW,
        "stale": {**REVIEW, "tested_at": "2027-01-02"},
        "staler": {**REVIEW, "tested_at": "2026-12-01"},
    }
    names = [name for name, _ in reviews.remaining(records, reviewed)]
    assert names == ["old", "new", "staler", "stale"]


def test_no_store_is_an_infrastructure_error(tmp_path):
    assert reviews.main(["--check", "--root", str(tmp_path)]) == 2


def test_the_repositorys_own_reviews_are_valid():
    assert reviews.main(["--check", "--root", str(ROOT)]) == 0
