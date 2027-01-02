import json
import os
import subprocess
from pathlib import Path

import pytest

from scripts import smoke, validate

PLUGIN = Path(__file__).parent / "fixtures" / "plugins" / "valid"

# what each host's `plugin list` prints once `otel-skills` is installed from a marketplace that
# also holds `otel` (Codex 0.180.0, Copilot CLI 1.0.129, Claude Code 2.1.352, Grok Build 1.0.122)
LISTS = {
    "codex": """Marketplace `otelyssey-intake`
/work/market/.agents/plugins/marketplace.json

PLUGIN                        STATUS              VERSION  SOURCE
otel@otelyssey-intake         not installed                /work/market/otel
otel-skills@otelyssey-intake  installed, enabled  1.0.0    /work/market/otel-skills
""",
    "copilot": """Built-in plugins:
  • computer-use (v0.1.102) [disabled]
Live Plugins (loaded from a local marketplace directory, never copied):
  • otel-skills@otelyssey-intake (v1.0.0) (enabled)
      from /work/market
  • otel@otelyssey-intake (v1.0.0) (disabled)
      from /work/market
""",
    "claude": """Installed plugins:

  ❯ otel-skills@otelyssey-intake
    Version: 1.0.0
    Read from: /work/market/otel-skills
    Scope: user
    Status: ✔ enabled

Built-in plugins:

  ❯ cc-plugin-telemetry@builtin
    Status: ✔ enabled

""",
    "grok": "  otel-skills-c7b84f0d: otel-skills [local: /work/market/otel-skills] (market)\n",
}


def hosts_list(args: list[str], home: Path) -> tuple[int, str]:
    """A host where every command succeeds and `my-otel-plugin` is installed."""
    return 0, LISTS[args[0]].replace("otel-skills", "my-otel-plugin")


def test_ephemeral_marketplace_points_at_a_copy(tmp_path: Path):
    market = smoke.ephemeral_marketplace(tmp_path, "my-otel-plugin", PLUGIN)
    manifest = json.loads((market / ".claude-plugin" / "marketplace.json").read_text())
    assert (market / "marketplace.json").read_text() == (
        market / ".claude-plugin" / "marketplace.json"
    ).read_text()
    assert manifest["name"] == "otelyssey-intake"
    [entry] = manifest["plugins"]
    assert entry == {"name": "my-otel-plugin", "source": "./plugin"}
    assert (market / "plugin" / "plugin.json").is_file()


def test_ephemeral_marketplace_writes_the_codex_catalog(tmp_path: Path):
    market = smoke.ephemeral_marketplace(tmp_path, "my-otel-plugin", PLUGIN)
    catalog = json.loads((market / ".agents" / "plugins" / "marketplace.json").read_text())
    assert catalog["name"] == "otelyssey-intake"
    [entry] = catalog["plugins"]
    assert entry == {
        "name": "my-otel-plugin",
        "source": {"source": "local", "path": "./plugin"},
    }


def test_unavailable_host_is_not_a_failure(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    market = smoke.ephemeral_marketplace(tmp_path, "my-otel-plugin", PLUGIN)
    status, output = smoke.install("copilot", market, "my-otel-plugin", tmp_path / "home")
    assert status == "unavailable"
    assert "copilot" in output


def test_smoke_runs_every_host(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    result = smoke.smoke("my-otel-plugin", PLUGIN, tmp_path)
    assert set(result) == {"copilot", "claude", "codex", "grok"}
    assert all(r["status"] == "unavailable" for r in result.values())


def test_smoke_twice_on_one_workdir_is_clean(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    first = smoke.smoke("my-otel-plugin", PLUGIN, tmp_path)
    second = smoke.smoke("my-otel-plugin", PLUGIN, tmp_path)
    assert second == first
    stale = tmp_path / "home-copilot" / "stale.txt"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("from a previous run\n")
    monkeypatch.setattr(smoke.shutil, "which", lambda host: "/bin/true")
    monkeypatch.setattr(smoke, "_run", hosts_list)
    third = smoke.smoke("my-otel-plugin", PLUGIN, tmp_path)
    assert all(r["status"] == "pass" for r in third.values())
    assert not stale.exists()


def test_smoke_resolves_a_relative_workdir(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(smoke.shutil, "which", lambda host: "/bin/true")
    calls: list[tuple[list[str], Path]] = []

    def fake_run(args: list[str], home: Path) -> tuple[int, str]:
        calls.append((args, home))
        return hosts_list(args, home)

    monkeypatch.setattr(smoke, "_run", fake_run)
    smoke.smoke("my-otel-plugin", PLUGIN, Path("relative-work"))
    assert calls
    assert all(home.is_absolute() for _, home in calls)
    adds = [args for args, _ in calls if args[1:4] == ["plugin", "marketplace", "add"]]
    assert adds
    for args in adds:
        market = Path(args[-1])
        assert market.is_absolute()
        assert market.is_relative_to(tmp_path / "relative-work")


def test_ephemeral_marketplace_writes_the_grok_catalog(tmp_path: Path):
    market = smoke.ephemeral_marketplace(tmp_path, "my-otel-plugin", PLUGIN)
    catalog = json.loads((market / ".grok-plugin" / "marketplace.json").read_text())
    assert catalog["name"] == "otelyssey-intake"
    [entry] = catalog["plugins"]
    assert entry == {"name": "my-otel-plugin", "source": {"type": "local", "path": "./plugin"}}


def test_install_args_per_host():
    assert smoke.install_args("copilot", "p") == [
        "copilot",
        "plugin",
        "install",
        "p@otelyssey-intake",
    ]
    assert smoke.install_args("claude", "p") == [
        "claude",
        "plugin",
        "install",
        "p@otelyssey-intake",
    ]
    assert smoke.install_args("codex", "p") == ["codex", "plugin", "add", "p@otelyssey-intake"]
    assert smoke.install_args("grok", "p") == ["grok", "plugin", "install", "p", "--trust"]


def test_codex_adds_under_its_own_home(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(smoke.shutil, "which", lambda host: "/bin/true")
    calls: list[list[str]] = []

    def fake_run(args: list[str], home: Path) -> tuple[int, str]:
        calls.append(args)
        assert (home / ".codex").is_dir()
        return hosts_list(args, home)

    monkeypatch.setattr(smoke, "_run", fake_run)
    market = smoke.ephemeral_marketplace(tmp_path, "my-otel-plugin", PLUGIN)
    status, _ = smoke.install("codex", market, "my-otel-plugin", tmp_path / "home-codex")
    assert status == "pass"
    assert [args[1:3] for args in calls] == [
        ["plugin", "marketplace"],
        ["plugin", "add"],
        ["plugin", "list"],
    ]
    assert calls[1][3] == "my-otel-plugin@otelyssey-intake"
    status, _ = smoke.install("claude", market, "my-otel-plugin", tmp_path / "home-claude")
    assert status == "pass"
    assert calls[-2][1:3] == ["plugin", "install"]


def test_run_isolates_the_codex_home(tmp_path: Path, monkeypatch):
    seen: dict[str, str] = {}

    def fake_subprocess_run(args, **kwargs):
        seen.update(kwargs["env"])
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(smoke.subprocess, "run", fake_subprocess_run)
    smoke._run(["codex", "plugin", "list"], tmp_path / "home")
    assert seen["HOME"] == str(tmp_path / "home")
    assert seen["CODEX_HOME"] == str(tmp_path / "home" / ".codex")


def test_ephemeral_marketplace_keeps_symlinks_as_links(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "plugin.json").write_bytes((PLUGIN / "plugin.json").read_bytes())
    os.symlink("nowhere", src / "dangling")
    market = smoke.ephemeral_marketplace(tmp_path / "wd", "my-otel-plugin", src)
    assert (market / "plugin" / "dangling").is_symlink()


def test_codex_is_skipped_for_a_manifest_it_does_not_read(tmp_path: Path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    manifest = json.loads((PLUGIN / "plugin.json").read_text())
    manifest["$schema"] = validate.SCHEMA_1_1_URL
    (src / "plugin.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(smoke.shutil, "which", lambda host: "/bin/true")
    monkeypatch.setattr(smoke, "_run", hosts_list)
    result = smoke.smoke("my-otel-plugin", src, tmp_path / "wd")
    assert {h: r["status"] for h, r in result.items()} == {
        "copilot": "pass",
        "claude": "pass",
        "codex": "skipped",
        "grok": "pass",
    }


@pytest.mark.parametrize("host", smoke.HOSTS)
def test_an_install_passes_only_when_the_list_shows_it_installed(host: str, tmp_path, monkeypatch):
    monkeypatch.setattr(smoke.shutil, "which", lambda host: "/bin/true")
    monkeypatch.setattr(smoke, "_run", lambda args, home: (0, LISTS[args[0]]))

    def status(name: str) -> str:
        return smoke.install(host, tmp_path, name, tmp_path / "home")[0]

    assert status("otel-skills") == "pass"
    # listed by Codex and Copilot CLI without being installed, and the start of another's name
    assert status("otel") == "fail"
    # the end of another's name, and words the lists print around the plugins
    for name in ("skills", "telemetry", "market", "installed", "enabled", "otelyssey-intake"):
        assert status(name) == "fail", name


SHA = "1" * 40
READ = {"name": "my-otel-plugin"}
SAID = {host: {"status": "pass", "output": "ok"} for host in smoke.HOSTS}


def test_what_the_hosts_said_is_read_back(tmp_path: Path):
    failed = {**SAID, "grok": {"status": "fail", "output": "no\nsuch"}}
    (tmp_path / "said.json").write_text(json.dumps({"sha": SHA, "hosts": failed}))
    assert smoke.heard(smoke.said(tmp_path / "said.json"), SHA, READ) == failed


@pytest.mark.parametrize("text", ["", "{", "[1]", '"x"', "3", "null", "[" * 100_000, "\xff"])
def test_a_file_that_is_no_answer_says_nothing(tmp_path: Path, text: str):
    assert smoke.said(tmp_path / "missing.json") == {}
    (tmp_path / "said.json").write_bytes(text.encode("latin-1"))
    assert smoke.said(tmp_path / "said.json") == {}


@pytest.mark.parametrize(
    "answer",
    [
        None,
        [1],
        "x",
        {},
        {"hosts": SAID},
        {"sha": "2" * 40, "hosts": SAID},
        {"sha": SHA},
        {"sha": SHA, "hosts": [1]},
        {"sha": SHA, "hosts": {"claude": SAID["claude"]}},
        {"sha": SHA, "hosts": {**SAID, "claude": "pass"}},
        {"sha": SHA, "hosts": {**SAID, "claude": {"status": "pass"}}},
        {"sha": SHA, "hosts": {**SAID, "claude": {"status": "pass", "output": ["ok"]}}},
        {"sha": SHA, "hosts": {**SAID, "claude": {"status": ["pass"], "output": ""}}},
        {"sha": SHA, "hosts": {**SAID, "claude": {"status": "passed", "output": ""}}},
        {"sha": SHA, "hosts": {**SAID, "claude": {"status": "skipped", "output": ""}}},
        {"sha": SHA, "hosts": {**SAID, "codex": {"status": "skipped", "output": ""}}},
    ],
)
def test_an_answer_that_is_not_the_hosts_at_this_commit_is_none(answer):
    assert smoke.heard(answer, SHA, READ) is None


def test_an_answer_keeps_our_hosts_and_a_bounded_printable_text():
    long = {"status": "fail", "output": "x" * 9000 + "\ud800\0\nend", "more": 1}
    answer = {"sha": SHA, "hosts": {**SAID, "claude": long, "vim": SAID["claude"]}}
    heard = smoke.heard(answer, SHA, READ)
    assert list(heard) == list(smoke.HOSTS)
    assert heard["claude"] == {"status": "fail", "output": "x" * 3994 + "  \nend"}


def test_the_manifest_decides_that_codex_is_skipped():
    manifest = {**READ, "$schema": validate.SCHEMA_1_1_URL}
    heard = smoke.heard({"sha": SHA, "hosts": SAID}, SHA, manifest)
    assert heard == {**SAID, "codex": smoke.SKIPPED}
