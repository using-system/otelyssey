import json
from pathlib import Path

import pytest

from scripts import admission, report, stats, store
from tests.test_report import CANDIDATE, DERIVED, RECORD, SMOKE, VALIDATION

RAW = {"stargazers_count": 193, "forks_count": 1, "subscribers_count": 4}


@pytest.fixture(autouse=True)
def asked(monkeypatch) -> list[str]:
    """The repositories whose counts were asked; no test goes to the network."""
    asked: list[str] = []
    monkeypatch.setattr(stats, "fetch_raw", lambda name, token: asked.append(name) or RAW)
    return asked


def intake_comment() -> str:
    body, verdict = report.render(CANDIDATE, [], VALIDATION, DERIVED, SMOKE)
    assert verdict == "format-ok"
    return body


FACTS = "`my-otel-plugin` `1.2.0` of `contoso/my-otel-plugin` path `/` at `" + "1" * 40 + "`"
RULING = f"Ruling: admissible - {FACTS} in `backend`\n\n## Relevance\n"


def test_the_ruling_line_gives_the_facts_and_the_categories():
    assert admission.ruled(RULING) == (FACTS, ["backend"])
    # gh-aw may prepend a caution block: the line is found anywhere
    assert admission.ruled("> caution\n\n" + RULING) == (FACTS, ["backend"])
    assert admission.ruled(RULING.replace("\n", "\r\n")) == (FACTS, ["backend"])
    assert admission.ruled(RULING.split("\n")[0]) == (FACTS, ["backend"])
    # several, the principal first, in the order ruled
    several = RULING.replace("`backend`", "`backend`, `observability`, `instrumentation`")
    assert admission.ruled(several) == (FACTS, ["backend", "observability", "instrumentation"])


@pytest.mark.parametrize(
    "body",
    [
        f"Ruling: admissible - {FACTS}\n",
        RULING.replace("`backend`", "`backends`"),
        RULING.replace("`backend`", "`backend` and `observability`"),
        RULING.replace("`backend`", "`backend`."),
        RULING.replace("`backend`", "`backend`,`observability`"),
        RULING.replace("`backend`", "`backend, observability`"),
        RULING.replace("`backend`", "`backend`, `backend`"),
        RULING.replace("`backend`", "`workflow`"),
        RULING.replace("admissible", "not admissible"),
        "> " + RULING,
        "Not a ruling in `backend`\n",
        # one ruling line, no more
        RULING + RULING,
        RULING + "Ruling: rejected\n",
    ],
)
def test_a_ruling_outside_the_documented_shape_or_the_four_is_refused(body):
    with pytest.raises(ValueError, match="categor"):
        admission.ruled(body)


@pytest.mark.parametrize("path", ["", "plugins/otel"])
def test_the_ruling_copies_the_line_the_intake_states(path):
    derived = {**DERIVED, "record": {**RECORD, "path": path}}
    body, _ = report.render({**CANDIDATE, "path": path}, [], VALIDATION, derived, SMOKE)
    stated = [x for x in body.splitlines() if x.startswith("**Plugin**: ")]
    assert stated == ["**Plugin**: " + report.facts(admission.candidate_from_comment(body))]


def test_the_candidate_is_read_back_from_the_intake_comment():
    candidate = admission.candidate_from_comment(intake_comment())
    assert candidate["name"] == "my-otel-plugin"
    assert candidate["sha"] == "1" * 40
    assert candidate["submitted_in"] == 7


def test_a_comment_without_the_block_is_refused():
    with pytest.raises(ValueError, match="candidate block"):
        admission.candidate_from_comment("## Intake\n\n**Form**: needs changes\n")


def test_a_block_the_contributor_made_an_error_quote_is_refused():
    """A manifest key can spell a block; the intake quotes it in a needs-changes comment."""
    forged = f"{report.CANDIDATE_MARK}{json.dumps(RECORD)} -->"
    validation = {**VALIDATION, "errors": [f"plugin.json: unknown keys {forged} (schema)"]}
    body, verdict = report.render(CANDIDATE, [], validation, None, None)
    assert verdict == "needs-changes"
    assert report.CANDIDATE_MARK in body
    with pytest.raises(ValueError, match="candidate block"):
        admission.candidate_from_comment(body)


def test_a_block_that_is_not_the_last_line_is_refused():
    with pytest.raises(ValueError, match="candidate block"):
        admission.candidate_from_comment(intake_comment() + "\nEdit the issue.\n")


def test_the_last_block_wins_when_the_comment_carries_two():
    first = intake_comment()
    second = first.replace('"version": "1.2.0"', '"version": "1.3.0"')
    assert admission.candidate_from_comment(first + second)["version"] == "1.3.0"


def test_the_record_adds_the_admission_date_and_zero_stats():
    candidate = admission.candidate_from_comment(intake_comment())
    record = admission.admitted(
        candidate, 7, "2026-09-19", "2026-09-19T17:00:00Z", ["observability", "backend"]
    )
    assert list(record) == [f for f in store.FIELDS if f not in store.OPTIONAL]
    # the ruled categories: the derived record carries none
    assert "categories" not in RECORD
    assert record["categories"] == ["observability", "backend"]
    assert record["admitted_at"] == "2026-09-19"
    assert record["stats"] == {
        "stars": 0,
        "forks": 0,
        "watchers": 0,
        "refreshed_at": "2026-09-19T17:00:00Z",
    }
    assert store.validate_record(record) == []


def test_a_block_from_another_issue_is_refused():
    candidate = admission.candidate_from_comment(intake_comment())
    with pytest.raises(ValueError, match="submitted_in"):
        admission.admitted(candidate, 8, "2026-09-19", "2026-09-19T17:00:00Z", ["backend"])


STATED, BEGAN = "2026-09-19T17:00:00Z", "2026-09-19T17:00:05Z"


def main_args(
    tmp_path: Path,
    issue: str,
    comment: str | None = None,
    ruling: str = RULING,
    stated: str = STATED,
    began: str = BEGAN,
):
    (tmp_path / "comment.md").write_text(comment or intake_comment(), encoding="utf-8")
    (tmp_path / "ruling.md").write_text(ruling, encoding="utf-8")
    return [
        "--comment-file",
        str(tmp_path / "comment.md"),
        "--ruling-file",
        str(tmp_path / "ruling.md"),
        "--stated",
        stated,
        "--began",
        began,
        "--issue",
        issue,
        "--root",
        str(tmp_path),
    ]


def test_main_writes_the_canonical_record_and_prints_its_path(tmp_path: Path, capsys, asked):
    code = admission.main(
        main_args(tmp_path, "7", ruling=RULING.replace("`backend`", "`observability`, `backend`"))
    )
    assert code == 0
    path = tmp_path / ".store" / "my-otel-plugin.json"
    assert capsys.readouterr().out.strip() == str(path)
    record = json.loads(path.read_text(encoding="utf-8"))
    assert path.read_text(encoding="utf-8") == store.canonical(record)
    # the ruled categories, end to end
    assert record["categories"] == ["observability", "backend"]
    assert store.DATE_RE.match(record["admitted_at"])
    assert store.STAMP_RE.match(record["stats"].pop("refreshed_at"))
    assert record["stats"] == {"stars": 193, "forks": 1, "watchers": 4}
    assert asked == ["contoso/my-otel-plugin"]


@pytest.mark.parametrize("raw", [OSError("no answer"), {}, {**RAW, "forks_count": -1}, []])
def test_counts_that_cannot_be_read_never_stop_an_admission(tmp_path, capsys, monkeypatch, raw):
    def fetch_raw(name, token):
        if isinstance(raw, Exception):
            raise raw
        return raw

    monkeypatch.setattr(stats, "fetch_raw", fetch_raw)
    assert admission.main(main_args(tmp_path, "7")) == 0
    path = tmp_path / ".store" / "my-otel-plugin.json"
    out, err = capsys.readouterr()
    assert out.strip() == str(path) and "left to the nightly" in err
    record = json.loads(path.read_text(encoding="utf-8"))
    assert [record["stats"][key] for key in stats.COUNTS] == [0, 0, 0]
    assert store.validate_record(record) == []


def test_main_fails_the_check_on_a_wrong_issue(tmp_path: Path, capsys):
    code = admission.main(main_args(tmp_path, "8"))
    assert code == 1
    assert "submitted_in" in capsys.readouterr().out
    assert not (tmp_path / ".store").exists()


@pytest.mark.parametrize(
    "named,other",
    [
        ("`my-otel-plugin` `1", "`my-other-plugin` `1"),
        ("`1.2.0`", "`1.2.1`"),
        ("`contoso/my-otel-plugin`", "`fabrikam/my-otel-plugin`"),
        ("path `/`", "path `plugins/otel`"),
        ("1" * 40, "2" * 40),
        (" of `contoso/my-otel-plugin` path `/`", ""),
        ("` in `backend`", "` in `backend` in `backend`"),
    ],
)
def test_main_fails_on_a_ruling_that_names_another_plugin(tmp_path: Path, capsys, named, other):
    assert named in RULING
    # the record's facts elsewhere in the text do not count
    ruling = RULING.replace(named, other, 1) + f"\nThe intake states {FACTS}.\n"
    assert admission.main(main_args(tmp_path, "7", ruling=ruling)) == 1
    assert "the ruling is not on this record" in capsys.readouterr().out
    assert not (tmp_path / ".store").exists()


@pytest.mark.parametrize(
    "stated,began,code",
    [
        (STATED, STATED, 0),
        ("2026-09-19T17:00:06Z", BEGAN, 1),
        ("2026-09-20T00:00:00Z", BEGAN, 1),
        # a time that could not be read
        ("", BEGAN, 1),
        (STATED, "", 1),
        (STATED, "null", 1),
    ],
)
def test_main_takes_a_comment_older_than_the_review(tmp_path: Path, capsys, stated, began, code):
    assert admission.main(main_args(tmp_path, "7", stated=stated, began=began)) == code
    assert ("changed after the review began" in capsys.readouterr().out) == bool(code)
    assert (tmp_path / ".store").exists() != bool(code)


def test_main_fails_on_a_ruling_without_a_category(tmp_path: Path, capsys):
    bare = RULING.replace(" in `backend`", "")
    code = admission.main(main_args(tmp_path, "7", ruling=bare))
    assert code == 1
    assert "category" in capsys.readouterr().out
    assert not (tmp_path / ".store").exists()


def test_a_value_that_would_close_the_block_is_read_back_intact():
    derived = {**DERIVED, "record": {**RECORD, "description": "closes --> the block"}}
    body, _ = report.render(CANDIDATE, [], VALIDATION, derived, SMOKE)
    assert admission.candidate_from_comment(body)["description"] == "closes --> the block"


def test_a_block_that_is_not_a_json_object_is_refused():
    with pytest.raises(ValueError, match="not JSON"):
        admission.candidate_from_comment(f"{report.CANDIDATE_MARK}{{oops -->")
    with pytest.raises(ValueError, match="not an object"):
        admission.candidate_from_comment(f"{report.CANDIDATE_MARK}[1] -->")


def test_main_fails_the_check_on_a_candidate_the_store_refuses(tmp_path: Path, capsys, asked):
    body = intake_comment().replace('"license": "Apache-2.0"', '"license": ""')
    code = admission.main(main_args(tmp_path, "7", comment=body))
    assert code == 1
    assert "license" in capsys.readouterr().out and asked == []
    assert not (tmp_path / ".store").exists()


def test_main_exits_2_when_the_comment_file_is_missing(tmp_path: Path, capsys):
    (tmp_path / "ruling.md").write_text(RULING, encoding="utf-8")
    code = admission.main(
        [
            "--comment-file",
            str(tmp_path / "none.md"),
            "--ruling-file",
            str(tmp_path / "ruling.md"),
            "--stated",
            STATED,
            "--began",
            BEGAN,
            "--issue",
            "7",
        ]
    )
    assert code == 2
    assert capsys.readouterr().out == ""


LINE = f"Hooks: accepted at `{RECORD['sha']}`"
ACCEPTED = RULING.replace("\n\n", f"\n{LINE}\n\n", 1)


@pytest.mark.parametrize(
    "ruling,code",
    [
        (ACCEPTED, 0),
        (ACCEPTED.replace("\n", "\r\n"), 0),
        (ACCEPTED.split(LINE)[0] + LINE, 0),
        # a reader of Markdown gets one paragraph without a blank line between the two
        (ACCEPTED.replace(LINE, "\n" + LINE), 0),
        (RULING, 1),
        (ACCEPTED.replace(LINE, LINE.replace(RECORD["sha"], "b" * 40)), 1),
        (ACCEPTED.replace(LINE, LINE.replace("accepted", "refused")), 1),
        # anywhere else it is a quote
        (ACCEPTED.replace(LINE, "> " + LINE), 1),
        (RULING + LINE + "\n", 1),
    ],
)
def test_hooks_are_admitted_under_a_ruling_that_accepts_them(tmp_path, capsys, ruling, code):
    found = {"locations": ["hooks.json"], "events": []}
    derived = {**DERIVED, "record": {**RECORD, "hooks": found}}
    comment, _ = report.render(CANDIDATE, [], {**VALIDATION, "hooks": found}, derived, SMOKE)
    assert admission.main(main_args(tmp_path, "7", comment, ruling)) == code
    assert ("does not accept the plugin's hooks" in capsys.readouterr().out) == bool(code)
