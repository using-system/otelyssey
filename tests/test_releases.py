import json
import signal
import time
from pathlib import Path

import pytest

from scripts import releases

TAGS = {"v1.13.0": "1" * 40, "v1.14.0": "2" * 40}


@pytest.fixture(autouse=True)
def the_tag_carries_the_manifest(monkeypatch):
    """No network: a tag carries plugin.json unless a test says otherwise, the repository's
    metadata is empty and its clone fails unless a test gives some."""
    monkeypatch.setattr(releases.gitrepo, "has_file", lambda repository, sha, path: True)
    monkeypatch.setattr(
        releases.derive, "fetch_metadata", lambda repository, token: releases.derive.metadata({})
    )

    def clone_at(repository, sha, checkout):
        raise releases.gitrepo.RepositoryError("no network")

    monkeypatch.setattr(releases.gitrepo, "clone_at", clone_at)


def store_with(tmp_path: Path) -> Path:
    src = Path(__file__).parent / "fixtures" / "store-root" / ".store" / "oddyssey.json"
    (tmp_path / ".store").mkdir()
    (tmp_path / ".store" / "oddyssey.json").write_bytes(src.read_bytes())
    return tmp_path


def fake_validate(result: dict, at: str = "2" * 40):
    def validate(repository, ref, path, name, version, workdir):
        assert (ref, version) == (at, "")
        return result

    return validate


def untagged(monkeypatch, head: str) -> None:
    """A repository without a release tag, its default branch main at `head`."""
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"nightly": "9" * 40})
    monkeypatch.setattr(releases.gitrepo, "default_branch", lambda repository: ("main", head))


def branch_record(root: Path) -> None:
    """The fixture record re-pinned on main at 3*40, as the intake pins an untagged repository."""
    path = root / ".store" / "oddyssey.json"
    record = json.loads(path.read_text())
    path.write_text(json.dumps({**record, "ref": "main", "sha": "3" * 40}))


def test_unchanged_when_the_latest_tag_is_the_admitted_one(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    assert releases.follow(root, tmp_path / "work")["oddyssey"]["status"] == "unchanged"


def test_updated_when_a_newer_tag_validates(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    passing = {
        "sha": "2" * 40,
        "manifest": {"version": "1.14.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))
    assert releases.follow(root, tmp_path / "work")["oddyssey"]["status"] == "updated"
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    assert (record["ref"], record["sha"], record["version"]) == ("v1.14.0", "2" * 40, "1.14.0")


def test_a_repin_reads_the_derived_fields_from_the_new_manifest(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    before = json.loads((root / ".store" / "oddyssey.json").read_text())
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    manifest = {
        "name": "oddyssey",
        "version": "1.14.0",
        "description": "A new description",
        "keywords": ["otel", "odd"],
        "author": {"name": "New Author", "url": "https://new.example"},
        "license": "Apache-2.0",
    }
    passing = {
        "sha": "2" * 40,
        "manifest": manifest,
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))
    assert releases.follow(root, tmp_path / "work")["oddyssey"]["status"] == "updated"
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    assert record["description"] == "A new description"
    assert record["keywords"] == ["otel", "odd"]
    assert record["author"] == {"name": "New Author", "url": "https://new.example"}
    assert record["license"] == "Apache-2.0"
    # the manifest has no homepage and the repository none either: an empty derived value
    assert record["homepage"] == ""
    for field in ("name", "categories", "submitted_in", "admitted_at", "stats"):
        assert record[field] == before[field]


def test_a_repin_keeps_a_field_the_new_manifest_and_the_repository_lack(
    tmp_path: Path, monkeypatch
):
    root = store_with(tmp_path)
    before = json.loads((root / ".store" / "oddyssey.json").read_text())
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    bare = {"name": "oddyssey", "version": "1.14.0"}
    passing = {
        "sha": "2" * 40,
        "manifest": bare,
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))

    def unreachable(repository, token):
        raise TimeoutError("slow")

    monkeypatch.setattr(releases.derive, "fetch_metadata", unreachable)
    assert releases.follow(root, tmp_path / "work")["oddyssey"]["status"] == "updated"
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    assert (record["ref"], record["sha"], record["version"]) == ("v1.14.0", "2" * 40, "1.14.0")
    # the record's values stood in for the repository's: nothing the repository had given is
    # emptied by an API that could not be read
    for field in ("description", "license", "author", "homepage"):
        assert record[field] == before[field]
    # but the keywords: the plugin is in a subdirectory, the repository's topics are not its own
    assert record["path"] and record["keywords"] == []


def test_failed_keeps_the_record(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    failing = {
        "sha": "2" * 40,
        "manifest": {},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": ["plugin.json: missing"],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(failing))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "v1.14.0")
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_untagged_unchanged_when_the_head_is_the_admitted_commit(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "3" * 40)
    monkeypatch.setattr(releases.validate, "validate", lambda *a: pytest.fail("validated"))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("unchanged", "main")


def test_untagged_unchanged_when_the_head_moved_without_a_version_bump(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "4" * 40)
    same = {
        "sha": "4" * 40,
        "manifest": {"version": "1.13.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(same, at="4" * 40))
    monkeypatch.setattr(releases.smoke, "smoke", lambda *a: pytest.fail("smoke called"))
    result = releases.follow(root, tmp_path / "work", smoke_fn=releases.smoke.smoke)["oddyssey"]
    assert (result["status"], result["ref"]) == ("unchanged", "main")
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["sha"] == "3" * 40


def test_untagged_broken_head_without_a_version_bump_is_not_a_failure(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "4" * 40)
    broken = {
        "sha": "4" * 40,
        "manifest": {},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": ["plugin.json: not JSON"],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(broken, at="4" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["errors"]) == ("unchanged", [])
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["sha"] == "3" * 40


def test_untagged_broken_head_with_a_version_bump_is_a_failure(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "4" * 40)
    broken = {
        "sha": "4" * 40,
        "manifest": {"version": "1.14.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": ["plugin.json: not JSON"],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(broken, at="4" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"], result["errors"]) == (
        "failed",
        "main",
        ["plugin.json: not JSON"],
    )


def test_untagged_head_that_cannot_be_checked_out_is_a_failure(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "4" * 40)
    refused = {
        "sha": "4" * 40,
        "manifest": {},
        "skills": False,
        "mcp": {},
        "errors": ["repository: larger than 1 GB"],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(refused, at="4" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "main")
    assert result["errors"] == ["repository: larger than 1 GB"]


def test_untagged_updated_when_the_manifest_version_changed(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    untagged(monkeypatch, "4" * 40)
    bumped = {
        "sha": "4" * 40,
        "manifest": {"version": "1.14.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(bumped, at="4" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("updated", "main")
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    assert (record["ref"], record["sha"], record["version"]) == ("main", "4" * 40, "1.14.0")


def test_a_tag_without_the_manifest_is_followed_on_the_branch(tmp_path: Path, monkeypatch):
    # the repository's tags predate the plugin: the record stays on main, by version
    root = store_with(tmp_path)
    branch_record(root)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.gitrepo, "default_branch", lambda repository: ("main", "3" * 40))
    asked = []
    monkeypatch.setattr(
        releases.gitrepo, "has_file", lambda repository, sha, path: asked.append((sha, path))
    )
    monkeypatch.setattr(releases.validate, "validate", lambda *a: pytest.fail("validated"))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("unchanged", "main")
    assert asked == [("2" * 40, "marketplace/oddyssey/plugin.json")]


def test_a_plugin_that_vanished_from_a_tagged_record_is_a_failure(tmp_path: Path, monkeypatch):
    # the record is on v1.13.0; the latest tag and the head both lack plugin.json
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.gitrepo, "has_file", lambda repository, sha, path: False)
    monkeypatch.setattr(releases.gitrepo, "default_branch", lambda repository: ("main", "4" * 40))
    gone = {
        "sha": "4" * 40,
        "manifest": {},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": ["plugin.json: missing"],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(gone, at="4" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "main")
    assert result["errors"][0].startswith("plugin.json: at neither")
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_a_first_tag_takes_over_a_record_on_a_branch(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "5" * 40})
    same = {
        "sha": "5" * 40,
        "manifest": {"version": "1.13.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(same, at="5" * 40))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("updated", "v1.13.0")
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["sha"] == "5" * 40


def test_unreadable_tags_are_a_failure_not_a_crash(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)

    def failing(repository):
        raise releases.gitrepo.RepositoryError("gone")

    monkeypatch.setattr(releases.gitrepo, "list_tags", failing)
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result["status"] == "failed"
    assert "gone" in result["errors"][0]


PASSING = {
    "sha": "2" * 40,
    "manifest": {"version": "1.14.0"},
    "skills": False,
    "mcp": {},
    "skill_list": [],
    "hooks": None,
    "errors": [],
    "notes": [],
}


def test_a_failed_install_keeps_the_record(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(PASSING))
    calls = []

    def smoke_fn(name, sha, plugin_dir, workdir):
        calls.append((name, sha, plugin_dir, workdir))
        return {
            "copilot": {"status": "fail", "output": "plugin install exited 1\nno such skill"},
            "claude": {"status": "pass", "output": "claude: installed and listed oddyssey"},
        }

    result = releases.follow(root, tmp_path / "work", smoke_fn=smoke_fn)["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "v1.14.0")
    assert result["errors"] == ["install on copilot: fail: no such skill"]
    assert calls == [
        (
            "oddyssey",
            "2" * 40,
            tmp_path / "work" / "oddyssey" / "checkout" / "marketplace" / "oddyssey",
            tmp_path / "work" / "oddyssey" / "smoke",
        )
    ]
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_a_passing_install_repins_the_record(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(PASSING))
    hosts = {
        "copilot": {"status": "pass", "output": "ok"},
        "claude": {"status": "pass", "output": "ok"},
    }
    result = releases.follow(root, tmp_path / "work", smoke_fn=lambda *a: hosts)["oddyssey"]
    assert result["status"] == "updated"
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.14.0"


def test_without_smoke_fn_a_validated_tag_is_repinned(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(PASSING))
    monkeypatch.setattr(releases.smoke, "smoke", lambda *a: pytest.fail("smoke called"))
    assert releases.follow(root, tmp_path / "work")["oddyssey"]["status"] == "updated"


def test_main_smoke_flag_passes_the_install(tmp_path: Path, monkeypatch, capsys):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(PASSING))
    failing = {
        "claude": {"status": "unavailable", "output": "the claude CLI is not on this machine"}
    }
    monkeypatch.setattr(releases.smoke, "smoke", lambda *a: failing)
    code = releases.main(
        ["--root", str(root), "--workdir", str(tmp_path / "work"), "--smoke", "--json"]
    )
    assert code == 0
    result = json.loads(capsys.readouterr().out)["oddyssey"]
    assert result["status"] == "failed"
    assert result["errors"] == [
        "install on claude: unavailable: the claude CLI is not on this machine"
    ]


def test_an_error_is_plain_text_in_the_log():
    assert releases._failed("v1", ["key ###[group]x"])["errors"] == ["key ## [group]x"]


def test_what_a_held_release_asks_is_plain_text_in_the_log(tmp_path: Path, monkeypatch, capsys):
    held = {"oddyssey": {"status": "held", "ask": {"body": "###[group]x\n::group::y"}}}
    monkeypatch.setattr(releases, "follow", lambda *args: held)
    assert releases.main(["--workdir", str(tmp_path), "--json"]) == 0
    out = capsys.readouterr().out
    assert "##[" not in out and not any(line.startswith("::") for line in out.splitlines())
    assert json.loads(out) == held


def two_jobs(tmp_path: Path, monkeypatch, output: str = "ok", **said: object) -> dict:
    """The fixture record after the nightly's two jobs on a release of its plugin.
    In the first, every host passes with this output; `said` changes its answer."""
    root = store_with(tmp_path)
    before = (root / ".store" / "oddyssey.json").read_bytes()
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)

    def validate(repository, ref, path, name, version, workdir):
        plugin = workdir / "checkout" / path
        plugin.mkdir(parents=True)
        (plugin / "plugin.json").write_text("{}")
        return PASSING

    monkeypatch.setattr(releases.validate, "validate", validate)
    passing = {host: {"status": "pass", "output": output} for host in releases.smoke.HOSTS}
    monkeypatch.setattr(releases.smoke, "smoke", lambda *a: passing)
    installs = tmp_path / "installs.json"
    args = ["--root", str(root), "--workdir", str(tmp_path / "work"), "--installs", str(installs)]
    assert releases.main([*args, "--smoke"]) == 0
    (root / ".store" / "oddyssey.json").write_bytes(before)
    monkeypatch.setattr(releases.smoke, "smoke", lambda *a: pytest.fail("smoke called"))
    if "text" in said:
        installs.write_text(said["text"])
    elif "missing" in said:
        installs.unlink()
    else:
        answer = json.loads(installs.read_text())
        assert len(installs.read_text()) < 5000
        answer["oddyssey"] |= said
        installs.write_text(json.dumps(answer))
    assert releases.main(args) == 0
    return json.loads((root / ".store" / "oddyssey.json").read_text())


def test_a_release_installed_by_the_other_job_is_repinned(tmp_path: Path, monkeypatch):
    record = two_jobs(tmp_path, monkeypatch, output="é" * 4000)
    assert (record["ref"], record["sha"], record["version"]) == ("v1.14.0", "2" * 40, "1.14.0")


def test_what_the_other_job_says_gives_no_value_to_the_record(tmp_path: Path, monkeypatch):
    record = two_jobs(tmp_path, monkeypatch, ref="v9", version="9", repository="a/b")
    assert (record["ref"], record["version"]) == ("v1.14.0", "1.14.0")
    assert record["repository"] == "using-system/oddyssey"


@pytest.mark.parametrize(
    "said",
    [
        {"missing": True},
        {"text": ""},
        {"text": "[1]"},
        {"text": "[" * 100_000},
        {"text": '{"oddyssey": "x"}'},
        {"sha": "3" * 40},
        {"hosts": {}},
    ],
)
def test_a_release_the_other_job_did_not_install_is_a_failed_follow(
    tmp_path: Path, monkeypatch, capsys, said: dict
):
    assert two_jobs(tmp_path, monkeypatch, **said)["ref"] == "v1.13.0"
    assert capsys.readouterr().out.endswith("oddyssey: failed v1.14.0\n")


def test_an_install_that_failed_in_the_other_job_keeps_the_record(tmp_path: Path, monkeypatch):
    hosts = {host: {"status": "fail", "output": "no"} for host in releases.smoke.HOSTS}
    assert two_jobs(tmp_path, monkeypatch, hosts=hosts)["ref"] == "v1.13.0"


def test_a_new_manifest_the_store_refuses_is_named_as_the_manifests(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    bad = {"name": "oddyssey", "version": "1.14.0", "description": "red \x1b"}
    passing = {
        "sha": "2" * 40,
        "manifest": bad,
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result["status"] == "failed"
    assert result["errors"] == ["plugin.json: description: control character"]
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_a_record_the_store_refuses_is_a_failed_follow(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    tainted = {**PASSING, "manifest": {"version": "1.14.0\nFOO=bar"}}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(tainted))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "v1.14.0")
    assert any("version: only" in e for e in result["errors"])
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_new_servers_the_store_refuses_are_named_as_mcp_json(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    tainted = {"odd": {"type": "stdio", "command": "uvx", "args": ["{file:~/.ssh/id_rsa}"]}}
    passing = {
        "sha": "2" * 40,
        "manifest": {"version": "1.14.0"},
        "skills": False,
        "mcp": tainted,
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result["status"] == "failed"
    assert result["errors"][0].startswith("mcp.json: mcp.odd: ")


def follow_to(root: Path, monkeypatch, schema: str, smoke_fn=None) -> dict:
    """The fixture record after a follow to v1.14.0, whose manifest declares the schema."""
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    passing = {
        "sha": "2" * 40,
        "manifest": {"$schema": schema, "version": "1.14.0"},
        "skills": False,
        "mcp": {},
        "skill_list": [],
        "hooks": None,
        "errors": [],
        "notes": [],
    }
    monkeypatch.setattr(releases.validate, "validate", fake_validate(passing))
    result = releases.follow(root, root / "work", smoke_fn)
    assert result["oddyssey"]["status"] == "updated"
    return json.loads((root / ".store" / "oddyssey.json").read_text())


def test_codex_keeps_the_last_release_it_reads(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    before = json.loads((root / ".store" / "oddyssey.json").read_text())

    def smoke_fn(name, sha, plugin_dir, workdir):
        return {
            "claude": {"status": "pass", "output": ""},
            "codex": {"status": "skipped", "output": "not read"},
        }

    record = follow_to(root, monkeypatch, releases.validate.SCHEMA_1_1_URL, smoke_fn)
    assert record["version"] == "1.14.0"
    assert record["codex"] == {k: before[k] for k in ("ref", "sha", "version")}


@pytest.mark.parametrize("pin", [None, {"ref": "v1", "sha": "8" * 40, "version": "1.0.0"}])
def test_the_codex_pin_holds_until_a_release_codex_reads(tmp_path: Path, monkeypatch, pin):
    root = store_with(tmp_path)
    path = root / ".store" / "oddyssey.json"
    before = {**json.loads(path.read_text()), "codex": pin}
    path.write_text(json.dumps(before))
    assert follow_to(root, monkeypatch, releases.validate.SCHEMA_1_1_URL)["codex"] == pin
    path.write_text(json.dumps(before))
    assert "codex" not in follow_to(root, monkeypatch, releases.validate.SCHEMA_URL)


def two_plugins(tmp_path: Path, monkeypatch, first) -> dict[str, dict]:
    """The follow of a store of two, both with a new release: `first` stands for the
    validation of the first one, the second one validates."""
    root = store_with(tmp_path)
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    (root / ".store" / "first.json").write_text(json.dumps({**record, "name": "first"}))
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)

    def validate(repository, ref, path, name, version, workdir):
        return first() if name == "first" else PASSING

    monkeypatch.setattr(releases.validate, "validate", validate)
    result = releases.follow(root, tmp_path / "work")
    assert json.loads((root / ".store" / "first.json").read_text())["ref"] == "v1.13.0"
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.14.0"
    assert (result["first"]["status"], result["first"]["ref"]) == ("failed", "v1.14.0")
    assert result["oddyssey"]["status"] == "updated"
    return result


@pytest.mark.parametrize("error", [RecursionError("too deep"), UnicodeError("bytes"), KeyError()])
def test_an_error_on_one_plugin_is_its_own_failure(tmp_path: Path, monkeypatch, error):
    def first():
        raise error

    result = two_plugins(tmp_path, monkeypatch, first)
    assert result["first"]["errors"][0].startswith(f"follow: {type(error).__name__}")


def test_a_directory_that_cannot_be_read_is_its_plugins_failure(tmp_path: Path, monkeypatch):
    closed, plugin_dir = tmp_path / "closed", tmp_path / "plugin"
    closed.mkdir(mode=0)
    plugin_dir.mkdir()
    (plugin_dir / "skills").symlink_to(closed)
    result = two_plugins(
        tmp_path, monkeypatch, lambda: releases.validate.check_components(plugin_dir)
    )
    assert result["first"]["errors"][0].startswith("follow: PermissionError")


def test_an_error_before_the_release_is_known_names_the_records_ref(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)

    def failing(repository):
        raise UnicodeError("bytes")

    monkeypatch.setattr(releases.gitrepo, "list_tags", failing)
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["ref"]) == ("failed", "v1.13.0")


def test_a_slow_plugin_is_its_own_failure(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(releases, "PLUGIN_SECONDS", 1)
    started = time.monotonic()
    result = two_plugins(tmp_path, monkeypatch, lambda: time.sleep(10))
    assert time.monotonic() - started < 5
    assert result["first"]["errors"] == ["follow: TooSlow: not done after 1 s"]


def test_the_time_limit_is_not_taken_for_an_unreadable_api(tmp_path: Path, monkeypatch):
    # the metadata's reader goes on without the API on an OSError: the limit is not one
    root = store_with(tmp_path)
    monkeypatch.setattr(releases, "PLUGIN_SECONDS", 1)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(PASSING))
    monkeypatch.setattr(releases.derive, "fetch_metadata", lambda *a: time.sleep(10))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert (result["status"], result["errors"]) == (
        "failed",
        ["follow: TooSlow: not done after 1 s"],
    )
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["ref"] == "v1.13.0"


def test_the_time_limit_ends_with_the_plugin(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    releases.follow(root, tmp_path / "work")
    assert signal.alarm(0) == 0


def test_the_errors_reported_are_bounded_printable_lines(tmp_path: Path, monkeypatch):
    errors = ["plugin.json: unknown keys a\x00b\ud800c\nd", "x" * 200_000] + ["y"] * 10_000
    failing = {**PASSING, "errors": errors}
    reported = two_plugins(tmp_path, monkeypatch, lambda: failing)["first"]["errors"]
    assert reported[0] == "plugin.json: unknown keys a b c d"
    assert all(e.isprintable() for e in reported)
    assert len("\n".join(reported)) < 20_000


@pytest.mark.parametrize("outcome", ["updated", "failed", "error"])
def test_nothing_of_a_plugin_stays_on_disk_once_it_is_done(tmp_path: Path, monkeypatch, outcome):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)

    def validate(repository, ref, path, name, version, workdir):
        (workdir / "checkout").mkdir(parents=True)
        (workdir / "checkout" / "file").write_text("x")
        if outcome == "error":
            raise KeyError("x")
        return {**PASSING, "errors": ["plugin.json: no"] if outcome == "failed" else []}

    monkeypatch.setattr(releases.validate, "validate", validate)
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result["status"] == ("updated" if outcome == "updated" else "failed")
    assert not (tmp_path / "work" / "oddyssey").exists()


def cloning(monkeypatch, tree: dict[str, str]) -> list[tuple[str, str]]:
    """The listed commit's files under the fixture's path, and every clone asked."""
    asked: list[tuple[str, str]] = []

    def clone_at(repository, sha, checkout):
        asked.append((repository, sha))
        for name, content in tree.items():
            path = checkout / "marketplace" / "oddyssey" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)

    monkeypatch.setattr(releases.gitrepo, "clone_at", clone_at)
    return asked


HOOKS_JSON = '{"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "true"}]}]}}'


SKILL_MD = "---\nname: tempo\ndescription: Queries Tempo.\n---\n"


@pytest.mark.parametrize("latest", [{"v1.13.0": "1" * 40}, TAGS])
def test_the_nightly_fills_the_skills_and_the_hooks_of_a_record_at_the_release_it_is_on(
    tmp_path: Path, monkeypatch, latest
):
    # no new release, or one that fails: either way the listed commit is the one read
    root = store_with(tmp_path)
    path = root / ".store" / "oddyssey.json"
    before = json.loads(path.read_text())
    assert "hooks" not in before and "skill_list" not in before
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: latest)
    failing = {**PASSING, "errors": ["plugin.json: missing"]}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(failing))
    files = {"hooks/hooks.json": HOOKS_JSON, "skills/tempo/SKILL.md": SKILL_MD}
    asked = cloning(monkeypatch, files)
    releases.follow(root, tmp_path / "work")
    record = json.loads(path.read_text())
    found, skills = record.pop("hooks"), record.pop("skill_list")
    assert record == before
    assert skills == [{"name": "tempo", "description": "Queries Tempo."}]
    assert (found["locations"], found["events"]) == (["hooks/hooks.json"], ["SessionStart"])
    assert asked == [("using-system/oddyssey", "1" * 40)]
    # read once: the next night clones nothing
    releases.follow(root, tmp_path / "work2")
    assert len(asked) == 1


def test_a_listed_plugin_without_skills_or_hooks_is_looked_at_once(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    asked = cloning(monkeypatch, {"plugin.json": "{}"})
    releases.follow(root, tmp_path / "work")
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    assert record["hooks"] is None and "hooks" in record and record["skill_list"] == []
    releases.follow(root, tmp_path / "work2")
    assert len(asked) == 1


@pytest.mark.parametrize("known", [{"hooks": None}, {"skill_list": []}])
def test_the_nightly_fills_one_of_the_two_and_leaves_the_other(tmp_path: Path, monkeypatch, known):
    root = store_with(tmp_path)
    path = root / ".store" / "oddyssey.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), **known}))
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    files = {"hooks/hooks.json": HOOKS_JSON, "skills/tempo/SKILL.md": SKILL_MD}
    asked = cloning(monkeypatch, files)
    releases.follow(root, tmp_path / "work")
    record = json.loads(path.read_text())
    assert len(asked) == 1 and known.items() <= record.items()
    assert bool(record["hooks"]) != bool(record["skill_list"])


def test_hooks_that_cannot_be_read_leave_the_record_as_it_was(tmp_path: Path, monkeypatch, capsys):
    root = store_with(tmp_path)
    path = root / ".store" / "oddyssey.json"
    before = path.read_bytes()
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    releases.follow(root, tmp_path / "work")
    assert path.read_bytes() == before
    assert capsys.readouterr().err == "oddyssey: skills or hooks not read: repository: no network\n"
    cloning(monkeypatch, {f"hooks/{i}.json": "{" for i in range(101)})
    releases.follow(root, tmp_path / "work2")
    # the skills do not wait for them
    assert json.loads(path.read_text()) == {**json.loads(before), "skill_list": []}
    assert "more than 100" in capsys.readouterr().err


@pytest.mark.parametrize("slow", [False, True])
def test_an_error_on_one_plugin_s_hooks_is_its_own(tmp_path: Path, monkeypatch, capsys, slow):
    root = store_with(tmp_path)
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    (root / ".store" / "first.json").write_text(json.dumps({**record, "name": "first"}))
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": "1" * 40})
    monkeypatch.setattr(releases, "PLUGIN_SECONDS", 1)

    def clone_at(repository, sha, checkout):
        if checkout.parent.name == "first":
            if slow:
                time.sleep(10)
            raise RuntimeError("a\n::error::b")
        plugin = checkout / "marketplace" / "oddyssey"
        plugin.mkdir(parents=True)
        (plugin / "plugin.json").write_text("{}")

    monkeypatch.setattr(releases.gitrepo, "clone_at", clone_at)
    releases.follow(root, tmp_path / "work")
    reason = "TooSlow: not done after 1 s" if slow else "RuntimeError: a ::error::b"
    assert capsys.readouterr().err == f"first: skills or hooks not read: {reason}\n"
    assert "hooks" not in json.loads((root / ".store" / "first.json").read_text())
    assert json.loads((root / ".store" / "oddyssey.json").read_text())["hooks"] is None


FOUND = {"locations": ["hooks/hooks.json"], "events": ["Stop"]}
HOOKED = {**PASSING, "hooks": FOUND}


def review(verdict: str | None, ref: str, sha: str) -> dict:
    return {
        "oddyssey": {"number": 7, "version": "1.14.0", "ref": ref, "sha": sha}
        | {"verdict": verdict}
    }


@pytest.mark.parametrize(
    "reviews",
    [
        None,
        review(None, "v1.14.0", "2" * 40),
        review("refused", "v1.14.0", "2" * 40),
        # the listed release, accepted: its issue could not be closed
        review("accepted", "v1.13.0", "1" * 40),
        {"other": review("accepted", "v1.14.0", "2" * 40)["oddyssey"]},
    ],
)
def test_a_release_with_hooks_is_held_without_a_ruling(tmp_path: Path, monkeypatch, reviews):
    root = store_with(tmp_path)
    before = (root / ".store" / "oddyssey.json").read_bytes()
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(HOOKED))
    monkeypatch.setattr(releases, "fill", lambda *args: [])
    smoked = lambda *args: pytest.fail("nothing is installed before the ruling")  # noqa: E731
    result = releases.follow(root, tmp_path / "work", smoked, reviews)["oddyssey"]
    ask = result.pop("ask")
    assert result == {"status": "held", "ref": "v1.14.0", "errors": []}
    assert (ask["version"], ask["ref"], ask["sha"]) == ("1.14.0", "v1.14.0", "2" * 40)
    assert ask["body"].startswith("**Plugin**: `oddyssey` `1.14.0` of `using-system/oddyssey`")
    assert (root / ".store" / "oddyssey.json").read_bytes() == before


@pytest.mark.parametrize(
    "ref,version,errors",
    [
        ("v1.14.0", "1.14.0", []),
        ("v1.14.0", "1.14.0", ["no"]),
        # the branch the record is on, then a first tag over it
        ("v1.13.0", "1.14.0", []),
        ("v1.13.1", "1.13.0", []),
    ],
)
def test_the_accepted_commit_is_followed_not_the_latest(
    tmp_path: Path, monkeypatch, ref, version, errors
):
    root = store_with(tmp_path)
    newer = {**TAGS, "v1.15.0": "3" * 40}
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: newer)
    check = {**HOOKED, "manifest": {"version": version}, "errors": errors}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(check))
    monkeypatch.setattr(releases, "fill", lambda *args: [])
    accepted = review("accepted", ref, "2" * 40)
    result = releases.follow(root, tmp_path / "work", None, accepted)["oddyssey"]
    assert result == {"status": "failed" if errors else "updated", "ref": ref, "errors": errors}
    record = json.loads((root / ".store" / "oddyssey.json").read_text())
    if not errors:
        assert (record["ref"], record["sha"], record["hooks"]) == (ref, "2" * 40, FOUND)


def test_a_ruling_outlives_an_install_that_was_not_run(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.validate, "validate", fake_validate(HOOKED))
    monkeypatch.setattr(releases, "fill", lambda *args: [])
    accepted = review("accepted", "v1.14.0", "2" * 40)
    hosts = [{"claude": {"status": "fail", "output": "no"}}, None]
    close = ("issue", "close", "7")
    for said, steps in zip(hosts, ([close], []), strict=True):
        smoke_fn = lambda *args, said=said: said  # noqa: E731
        result = releases.follow(root, tmp_path / "work", smoke_fn, accepted)["oddyssey"]
        assert result["status"] == "failed"
        assert releases.hooks_review.steps(result, accepted["oddyssey"]) == steps


def test_an_install_that_does_not_end_ends_the_ruling(tmp_path: Path, monkeypatch, capsys):
    root = store_with(tmp_path)

    def validate(repository, ref, path, name, version, workdir):
        plugin = workdir / "checkout" / path
        plugin.mkdir(parents=True)
        (plugin / "plugin.json").write_text("{}")
        return HOOKED

    def hang(*args):
        raise releases.TooSlow("not done after 300 s")

    monkeypatch.setattr(releases.validate, "validate", validate)
    monkeypatch.setattr(releases, "fill", lambda *args: [])
    monkeypatch.setattr(releases.smoke, "smoke", hang)
    accepted = review("accepted", "v1.14.0", "2" * 40)
    (tmp_path / "reviews.json").write_text(json.dumps(accepted))
    args = ["--root", str(root), "--workdir", str(tmp_path / "work"), "--json"]
    args += ["--reviews", str(tmp_path / "reviews.json"), "--installs", str(tmp_path / "said.json")]
    assert releases.main([*args, "--smoke"]) == 0
    capsys.readouterr()
    assert releases.main(args) == 0
    result = json.loads(capsys.readouterr().out)["oddyssey"]
    assert result["errors"][0] == "install on copilot: fail: the install did not end"
    close = ("issue", "close", "7")
    assert releases.hooks_review.steps(result, accepted["oddyssey"]) == [close]


def test_a_first_tag_on_the_listed_commit_waits_for_no_ruling(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    branch_record(root)
    sha = json.loads((root / ".store" / "oddyssey.json").read_text())["sha"]
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: {"v1.13.0": sha})
    same = {**HOOKED, "manifest": {"version": "1.13.0"}}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(same, at=sha))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result == {"status": "updated", "ref": "v1.13.0", "errors": []}


def test_an_accepted_head_without_a_new_version_is_no_release(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    same = {**HOOKED, "manifest": {"version": "1.13.0"}}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(same))
    monkeypatch.setattr(releases, "fill", lambda *args: [])
    accepted = review("accepted", "v1.13.0", "2" * 40)
    result = releases.follow(root, tmp_path / "work", None, accepted)["oddyssey"]
    assert result["status"] == "unchanged"


def test_a_version_the_store_refuses_is_a_failure_not_an_issue(tmp_path: Path, monkeypatch):
    root = store_with(tmp_path)
    monkeypatch.setattr(releases.gitrepo, "list_tags", lambda repository: TAGS)
    bad = {**HOOKED, "manifest": {"version": "1`\n**Plugin**"}}
    monkeypatch.setattr(releases.validate, "validate", fake_validate(bad))
    result = releases.follow(root, tmp_path / "work")["oddyssey"]
    assert result["status"] == "failed" and result["errors"][0].startswith("plugin.json: version")


@pytest.mark.parametrize("read", [True, False])
def test_main_follows_with_the_rulings_it_is_given(tmp_path: Path, monkeypatch, read):
    asked = []
    monkeypatch.setattr(releases, "follow", lambda *args: asked.append(args[3]) or {})
    if read:
        (tmp_path / "reviews.json").write_text('{"x": {}}')
    files = ["--workdir", str(tmp_path), "--reviews", str(tmp_path / "reviews.json")]
    assert releases.main(files) == 0
    assert asked == [{"x": {}} if read else {}]
