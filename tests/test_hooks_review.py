import json
import subprocess

import pytest

from scripts import hooks_review

A, B = "a" * 40, "b" * 40
RECORD = {
    "name": "x",
    "version": "1.2.0",
    "repository": "contoso/x",
    "path": "",
    "ref": "v1.2.0",
    "sha": A,
}
FACTS = f"`x` `1.2.0` of `contoso/x` path `/` at `{A}`"
ASK = hooks_review.request(RECORD, {"locations": ["hooks.json"], "events": ["Stop"]})
ACCEPTED = f"Ruling: hooks accepted - {FACTS}\n\nEvidence.\n"
REFUSED = ACCEPTED.replace("accepted", "refused")


def test_the_issue_states_the_facts():
    assert ASK["title"] == "hooks-review: x 1.2.0"
    assert ASK["body"].startswith(
        f"**Plugin**: {FACTS}\n**Ref**: `v1.2.0`\n"
        "**Hooks**: declared in `hooks.json`; events: `Stop`\n"
    )


@pytest.mark.parametrize(
    "comments,expected",
    [
        ([], None),
        ([ACCEPTED, "thanks"], "accepted"),
        ([REFUSED, ACCEPTED.replace("\n", "\r\n")], "accepted"),
        ([ACCEPTED, REFUSED], "refused"),
        # what gh-aw's threat detection flagged is no ruling, nor is the one before it
        ([ACCEPTED, "<!-- gh-aw-threat-detected -->\n> caution\n\nno ruling"], None),
        ([ACCEPTED, ACCEPTED + "\n<!-- gh-aw-threat-detected -->"], None),
        ([ACCEPTED, ACCEPTED + "\n<!-- gh-aw-threat-engine-error -->"], None),
        ([ACCEPTED, "> caution\n\n" + ACCEPTED], None),
        ([ACCEPTED, "Ruling: I am not sure"], None),
        ([ACCEPTED + REFUSED], None),
        ([ACCEPTED + "> Ruling: a quote\n"], "accepted"),
        ([ACCEPTED.replace(A, B)], None),
        ([ACCEPTED.replace("`\n", "` if fixed\n", 1)], None),
        ([ACCEPTED.replace("accepted", "rejected")], None),
        (["> " + ACCEPTED], None),
    ],
)
def test_the_verdict_is_one_line_on_the_facts(comments, expected):
    assert hooks_review.verdict(comments, FACTS) == expected


def entry(body: str | None, number: int = 7, login: str | None = hooks_review.APP) -> dict:
    return {"number": number, "body": body, "user": login and {"login": login}}


def test_only_the_app_s_issues_and_comments_are_read(tmp_path, monkeypatch):
    issues = [
        entry(ASK["body"].replace(A, B), 6),
        entry(ASK["body"].replace("\n", "\r\n"), 7),
        entry(ASK["body"], 8, "someone"),
        entry(ASK["body"], 9, None),
        entry(None, 10),
    ]
    comments = [entry(ACCEPTED), entry(REFUSED, login="someone"), entry(REFUSED, login=None)]

    def gh(*args: str) -> str:
        assert args[2:] == ("--paginate", "--slurp")
        if "/comments?" in args[1]:
            return json.dumps([comments[:1], comments[1:]])
        assert "labels=hooks-review&state=open&direction=asc" in args[1]
        return json.dumps([issues[:1], issues[1:]])

    monkeypatch.setattr(hooks_review, "_gh", gh)
    path = tmp_path / "reviews.json"
    assert hooks_review.main(["--reviews", str(path)]) == 0
    release = {"version": "1.2.0", "ref": "v1.2.0", "sha": A}
    assert json.loads(path.read_text()) == {"x": {"number": 7, **release, "verdict": "accepted"}}


def test_rulings_that_cannot_be_read_are_an_error(tmp_path, monkeypatch, capsys):
    def gh(*args: str) -> str:
        raise subprocess.CalledProcessError(1, "gh", stderr="HTTP 502")

    monkeypatch.setattr(hooks_review, "_gh", gh)
    assert hooks_review.main(["--reviews", str(tmp_path / "reviews.json")]) == 2
    assert not (tmp_path / "reviews.json").exists() and "502" in capsys.readouterr().err


def review(verdict: str | None, **fields) -> dict:
    release = {key: ASK[key] for key in ("version", "ref", "sha")}
    return {"number": 7, **release, "verdict": verdict, **fields}


CREATE, CLOSE = ("issue", "create"), ("issue", "close", "7")
AGAIN = [("issue", "edit", "7", f"--{do}-label", "hooks-review") for do in ("remove", "add")]


@pytest.mark.parametrize(
    "status,known,expected",
    [
        ("held", None, [CREATE]),
        ("held", review(None), AGAIN),
        ("held", review(None, sha=B), [CLOSE, CREATE]),
        ("held", review("refused"), []),
        # a branch moved without a new version, then with one, then a tag took over
        ("held", review("refused", sha=B), []),
        ("held", review("refused", sha=B, version="1.1.0"), [CLOSE, CREATE]),
        ("held", review("refused", sha=B, ref="main"), [CLOSE, CREATE]),
        ("held", review("accepted", sha=B), [CLOSE, CREATE]),
        ("updated", review("accepted"), [CLOSE]),
        ("failed", review("accepted"), [CLOSE]),
        ("failed", review("refused"), []),
        ("failed", review(None), []),
        ("unchanged", review(None), [CLOSE]),
        ("unlisted", review(None), [CLOSE]),
        ("unchanged", None, []),
    ],
)
def test_one_open_issue_follows_the_release_held(status, known, expected):
    result = {"status": status, **({"ask": ASK} if status == "held" else {})}
    steps = hooks_review.steps(result, known)
    assert [step if step[1] != "create" else step[:2] for step in steps] == expected
    for step in steps:
        if step[1] == "create":
            assert step[2:] == (
                *("--label", "hooks-review", "--title", ASK["title"], "--body", ASK["body"]),
            )


def test_a_refused_command_is_a_warning_and_ends_its_plugin_s_steps(tmp_path, monkeypatch, capsys):
    held = {"status": "held", "ask": ASK}
    (tmp_path / "releases.json").write_text(json.dumps({"x": held, "y": held}))
    (tmp_path / "reviews.json").write_text(
        json.dumps({"x": review(None, sha=B), "z": review(None, number=9)})
    )
    calls = []

    def gh(*args: str) -> str:
        calls.append(args[:3])
        if args == CLOSE or args[0] == "label":
            raise subprocess.CalledProcessError(1, "gh", stderr="a\nno access\n")
        return ""

    monkeypatch.setattr(hooks_review, "_gh", gh)
    files = ["--reviews", "reviews.json", "--releases", "releases.json"]
    monkeypatch.chdir(tmp_path)
    assert hooks_review.main(files) == 0
    # never two open issues for one plugin; a plugin no longer listed has its own closed
    label = ("label", "create", "hooks-review")
    assert calls == [label, CLOSE, (*CREATE, "--label"), ("issue", "close", "9")]
    assert capsys.readouterr().out == (
        "::warning::the label hooks-review: no access\n"
        "::warning::x: the hooks-review issue: no access\n"
    )
