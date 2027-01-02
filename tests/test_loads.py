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
    "failing,details,counts",
    [
        (
            None,
            "Component inventory\n  Skills (16)  a, b\n  Agents (0)\n  MCP servers (1)  c\n",
            {"Skills": 16, "MCP servers": 1},
        ),
        (None, "another output", {}),
        ("install", "  Skills (16)\n", {}),
        ("details", "  Skills (16)\n", {}),
    ],
)
def test_what_loads_is_counted_from_the_inventory(
    tmp_path: Path, monkeypatch, failing, details, counts
):
    calls: list[list[str]] = []

    def run(args: list[str], home: Path) -> tuple[int, str]:
        calls.append(args[2:])
        return int(args[2] == failing), details

    monkeypatch.setattr(loads.smoke, "_run", run)
    assert loads.loaded(tmp_path, "oddyssey", tmp_path)[0] == counts
    assert calls[0] == ["marketplace", "add", str(tmp_path.resolve())]
    assert calls[1] == ["install", "oddyssey@otelyssey"]


@pytest.mark.parametrize(
    "mcp,counts,code",
    [
        ({}, {"Skills": 16}, 0),
        ({}, {"Skills": 0}, 1),
        ({}, {}, 1),
        ({"a": {}}, {"Skills": 16, "MCP servers": 1}, 0),
        ({"a": {}}, {"Skills": 16, "MCP servers": 0}, 1),
    ],
)
def test_what_the_record_has_must_load(monkeypatch, mcp, counts, code):
    listed = records(skills=True, mcp=mcp)
    monkeypatch.setattr(loads.store, "load_store", lambda root: listed)
    monkeypatch.setattr(loads.shutil, "which", lambda host: "/bin/true")
    monkeypatch.setattr(loads, "loaded", lambda root, name, home: (counts, ""))
    assert loads.main([]) == code
    monkeypatch.setattr(loads.shutil, "which", lambda host: None)
    assert loads.main([]) == 2
