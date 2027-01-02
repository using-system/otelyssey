from pathlib import Path

import pytest

from scripts import loads, store

ROOT = Path(__file__).parent / "fixtures" / "store-root"


def records(**fields) -> dict[str, dict]:
    return {"oddyssey": {**store.load_store(ROOT)["oddyssey"], **fields}}


def test_the_candidate_has_a_skill_in_a_subdirectory():
    assert loads.candidate(records(skills=True)) == "oddyssey"
    assert loads.candidate(records(skills=True, path="")) is None
    assert loads.candidate(records(skills=False)) is None


@pytest.mark.parametrize(
    "failing,details,count",
    [
        (None, "Component inventory\n  Skills (16)  a, b\n  Agents (0)\n", 16),
        (None, "Component inventory\n  Skills (0)\n", 0),
        (None, "another output", 0),
        ("install", "  Skills (16)\n", 0),
        ("details", "  Skills (16)\n", 0),
    ],
)
def test_the_skills_are_counted_from_the_inventory(
    tmp_path: Path, monkeypatch, failing, details, count
):
    calls: list[list[str]] = []

    def run(args: list[str], home: Path) -> tuple[int, str]:
        calls.append(args[2:])
        return int(args[2] == failing), details

    monkeypatch.setattr(loads.smoke, "_run", run)
    assert loads.skills_loaded(tmp_path, "oddyssey", tmp_path)[0] == count
    assert calls[0] == ["marketplace", "add", str(tmp_path.resolve())]
    assert calls[1] == ["install", "oddyssey@otelyssey"]


def test_an_empty_plugin_is_a_failed_check(monkeypatch, capsys):
    listed = records(skills=True)
    monkeypatch.setattr(loads.store, "load_store", lambda root: listed)
    monkeypatch.setattr(loads.shutil, "which", lambda host: "/bin/true")
    monkeypatch.setattr(loads, "skills_loaded", lambda root, name, home: (0, "Skills (0)"))
    assert loads.main([]) == 1
    monkeypatch.setattr(loads, "skills_loaded", lambda root, name, home: (16, ""))
    assert loads.main([]) == 0
    assert "oddyssey: 16 skill(s)" in capsys.readouterr().out
    monkeypatch.setattr(loads.shutil, "which", lambda host: None)
    assert loads.main([]) == 2
