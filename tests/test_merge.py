import json

import pytest

from scripts import merge

SHA = "a" * 40
CI = {"name": "ci", "status": "COMPLETED", "conclusion": "SUCCESS"}


def pull(**changes) -> dict:
    return {
        "state": "OPEN",
        "headRefOid": SHA,
        "author": {"login": "me"},
        "isCrossRepository": False,
        "mergeable": "MERGEABLE",
        "statusCheckRollup": [CI],
        "closingIssuesReferences": [{"number": 7}],
        "commits": [],
    } | changes


def test_a_reviewed_commit_with_ci_green_is_ready():
    assert merge.waits_for(pull(), SHA, "me") is None


@pytest.mark.parametrize(
    "checks",
    [
        [],
        [CI | {"status": "IN_PROGRESS", "conclusion": ""}],
        [CI, {"context": "other", "state": "PENDING"}],
        [{"name": "other", "conclusion": "SUCCESS"}],
    ],
)
def test_it_waits_for_ci(checks):
    assert merge.waits_for(pull(statusCheckRollup=checks), SHA, "me") == "ci"


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"author": {"login": "someone"}}, "someone else"),
        ({"isCrossRepository": True}, "someone else"),
        ({"state": "MERGED"}, "merged"),
        ({"headRefOid": "b" * 40}, "not the reviewed commit"),
        ({"closingIssuesReferences": []}, "closes no issue"),
        ({"mergeable": "CONFLICTING"}, "conflicts"),
        ({"statusCheckRollup": [CI, {"name": "x", "conclusion": "FAILURE"}]}, "failed checks: x"),
        ({"statusCheckRollup": [CI | {"conclusion": "CANCELLED"}]}, "failed checks: ci"),
    ],
)
def test_it_refuses(changes, reason):
    with pytest.raises(merge.Refused, match=reason):
        merge.waits_for(pull(**changes), SHA, "me")


def test_dependabot_closes_no_issue():
    pr = pull(author={"login": merge.DEPENDABOT}, closingIssuesReferences=[])
    assert merge.waits_for(pr, SHA, "me") is None


def test_the_message_closes_the_issue_and_keeps_each_trailer_once():
    body = "Why.\n\nCo-Authored-By: A <a@example.com>\nClaude-Session: https://example.com/1"
    pr = pull(commits=[{"messageBody": body}, {"messageBody": body}])
    assert merge.message(pr) == (
        "Closes #7\n\nCo-Authored-By: A <a@example.com>\nClaude-Session: https://example.com/1"
    )


def fake(monkeypatch, running: list[str], merges: list):
    """gh, with the admission's state at each look and the outcome of each merge."""
    calls = []

    def gh(*args):
        calls.append(args)
        if args[:2] == ("pr", "merge"):
            outcome = merges.pop(0)
            if outcome:
                raise merge.Failed(outcome)
            return ""
        if args[:2] == ("run", "list"):
            assert args[args.index("--status") + 1] == "in_progress"
            busy = args[3] in running[:1] and running.pop(0)
            return json.dumps([{"event": "issues"}] if busy else [])
        if args[0] == "api":
            return "me\n"
        if args[0] == "repo":
            return "o/r\n"
        if "mergeCommit" in args[-1]:
            return json.dumps({"state": "MERGED", "mergeCommit": {"oid": "c" * 40}})
        return json.dumps(pull())

    monkeypatch.setattr(merge, "gh", gh)
    monkeypatch.setattr(merge.time, "sleep", lambda seconds: None)
    return calls


def test_it_lets_an_admission_end_and_tries_again_when_main_moved(monkeypatch, capsys):
    merges = [
        "GraphQL: Base branch was modified. Review and try the merge again.",
        "X Pull request o/r#5 is not mergeable: the base branch policy prohibits the merge.",
        None,
    ]
    calls = fake(monkeypatch, ["admission.yml", "nightly.yml"], merges)
    assert merge.main(["5", SHA]) == 0
    out = capsys.readouterr()
    assert out.out == f"#5 merged: {'c' * 40}\n"
    said = ["admission.yml", "nightly.yml", *merge.PASSING.values()]
    assert out.err == "".join(f"waiting for {what}\n" for what in said)
    attempts = [c for c in calls if c[:2] == ("pr", "merge")]
    assert len(attempts) == 3
    assert all(c[c.index("--match-head-commit") + 1] == SHA for c in attempts)


@pytest.mark.parametrize(
    ("event", "waits"),
    [
        ("issues", "admission.yml"),
        ("schedule", "admission.yml"),
        ("pull_request", None),
        ("pull_request_review", None),
    ],
)
def test_a_run_from_a_pull_request_pushes_nothing(monkeypatch, event, waits):
    run = json.dumps([{"event": event}])
    monkeypatch.setattr(merge, "gh", lambda *args: run)
    assert merge.pushing() == waits


def test_a_merge_whose_answer_was_lost_is_a_merge(monkeypatch, capsys):
    calls = fake(monkeypatch, [], [])
    answer = merge.gh
    merged = json.dumps(pull(state="MERGED", mergeCommit={"oid": "c" * 40}))
    monkeypatch.setattr(merge, "gh", lambda *a: merged if a[:2] == ("pr", "view") else answer(*a))
    assert merge.main(["5", SHA]) == 0
    assert capsys.readouterr().out == f"#5 merged: {'c' * 40}\n"
    assert not [c for c in calls if c[:2] == ("pr", "merge")]


def test_a_refused_merge_is_an_error(monkeypatch):
    fake(monkeypatch, [], ["not allowed"])
    assert merge.main(["5", SHA]) == 2


def test_it_gives_up_in_the_end(monkeypatch, capsys):
    calls = fake(monkeypatch, ["admission.yml"] * 9, [])
    clock = iter(range(0, 9000, 1000))
    monkeypatch.setattr(merge.time, "monotonic", lambda: next(clock))
    assert merge.main(["5", SHA]) == 1
    assert "still waiting for admission.yml" in capsys.readouterr().out
    assert not [c for c in calls if c[:2] == ("pr", "merge")]


def test_a_short_sha_is_a_usage_error():
    with pytest.raises(SystemExit) as error:
        merge.main(["5", "abc1234"])
    assert error.value.code == 2
