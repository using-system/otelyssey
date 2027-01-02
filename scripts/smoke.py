"""Install a plugin on the hosts from an ephemeral marketplace, under an isolated HOME."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from scripts import validate

HOSTS = ("copilot", "claude", "codex", "grok")
MARKETPLACE = "otelyssey-intake"
NOT_RUN = "install: not run at this commit"  # the error of a release heard() has nothing on
SKIPPED = {
    "status": "skipped",
    "output": "Codex does not read this plugin's Agent Plugins version yet",
}
# the line of `plugin list` that shows a plugin installed: Codex (`not installed`) and Copilot CLI
# (`(disabled)`) also list the marketplace's other plugins
INSTALLED = {
    "copilot": r"^\W*{name}@{marketplace} .*\(enabled\)$",
    "claude": r"^\W*{name}@{marketplace}$",
    "codex": r"^{name}@{marketplace} +installed\b",
    "grok": r"^ *\S+: {name} \[",
}


def install_args(host: str, name: str) -> list[str]:
    """Codex installs with `plugin add`; Grok Build takes the bare name and `--trust` (its
    qualifier is the marketplace directory's name, not the manifest's); the others
    `plugin install name@marketplace`."""
    if host == "codex":
        return [host, "plugin", "add", f"{name}@{MARKETPLACE}"]
    if host == "grok":
        return [host, "plugin", "install", name, "--trust"]
    return [host, "plugin", "install", f"{name}@{MARKETPLACE}"]


def installed(host: str, name: str, listed: str) -> bool:
    """Whether the host's `plugin list` shows this plugin, by its whole name, as installed."""
    line = INSTALLED[host].format(name=re.escape(name), marketplace=MARKETPLACE)
    return re.search(line, listed, re.MULTILINE) is not None


def ephemeral_marketplace(workdir: Path, name: str, plugin_dir: Path) -> Path:
    """A marketplace directory whose one plugin is a copy of the checked-out plugin."""
    market = workdir / "market"
    if market.exists():
        shutil.rmtree(market)
    shutil.copytree(plugin_dir, market / "plugin", symlinks=True)
    (market / ".claude-plugin").mkdir(parents=True)
    manifest = {
        "name": MARKETPLACE,
        "owner": {"name": "otelyssey"},
        "plugins": [{"name": name, "source": "./plugin"}],
    }
    text = json.dumps(manifest, indent=2) + "\n"
    # the layout the marketplace ships: at the root for Copilot CLI, in .claude-plugin/ for
    # Claude Code, Codex's own catalog in .agents/plugins/ and Grok Build's in .grok-plugin/,
    # each with its local source form
    (market / "marketplace.json").write_text(text)
    (market / ".claude-plugin" / "marketplace.json").write_text(text)
    codex = {
        "name": MARKETPLACE,
        "interface": {"displayName": MARKETPLACE},
        "plugins": [{"name": name, "source": {"source": "local", "path": "./plugin"}}],
    }
    (market / ".agents" / "plugins").mkdir(parents=True)
    (market / ".agents" / "plugins" / "marketplace.json").write_text(
        json.dumps(codex, indent=2) + "\n"
    )
    grok = {
        "name": MARKETPLACE,
        "owner": {"name": "otelyssey"},
        "plugins": [{"name": name, "source": {"type": "local", "path": "./plugin"}}],
    }
    (market / ".grok-plugin").mkdir()
    (market / ".grok-plugin" / "marketplace.json").write_text(json.dumps(grok, indent=2) + "\n")
    return market


def _run(args: list[str], home: Path) -> tuple[int, str]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "CODEX_HOME": str(home / ".codex"),
        "CI": "1",
    }
    try:
        proc = subprocess.run(args, capture_output=True, text=True, env=env, timeout=300, cwd=home)
    except subprocess.TimeoutExpired:
        return 124, f"{' '.join(args)}: timed out after 300 s"
    return proc.returncode, (proc.stdout + proc.stderr)[-4000:]


def install(host: str, marketplace_dir: Path, name: str, home: Path) -> tuple[str, str]:
    """pass, fail or unavailable (the host CLI is not on this machine), with the output.

    The HOME is recreated so a reused workdir never carries a previous registration.
    """
    if shutil.which(host) is None:
        return "unavailable", f"the {host} CLI is not on this machine"
    shutil.rmtree(home, ignore_errors=True)
    # Codex refuses a CODEX_HOME that does not exist
    (home / ".codex").mkdir(parents=True, exist_ok=True)
    code, out = _run([host, "plugin", "marketplace", "add", str(marketplace_dir)], home)
    if code != 0:
        return "fail", f"marketplace add exited {code}\n{out}"
    args = install_args(host, name)
    code, out = _run(args, home)
    if code != 0:
        return "fail", f"plugin {args[2]} exited {code}\n{out}"
    code, listed = _run([host, "plugin", "list"], home)
    if code != 0 or not installed(host, name, listed):
        return "fail", f"plugin list does not show {name} installed\n{listed}"
    return "pass", f"{host}: installed and listed {name}"


def smoke(
    name: str, plugin_dir: Path, workdir: Path, hosts: tuple[str, ...] = HOSTS
) -> dict[str, dict]:
    """Per host: pass, fail, unavailable, or skipped for Codex when it does not read the
    manifest's schema (its catalog then pins an earlier release, or leaves the plugin out).
    The workdir is made absolute: the hosts run with the isolated HOME as cwd."""
    workdir = workdir.resolve()
    market = ephemeral_marketplace(workdir, name, plugin_dir)
    manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
    result: dict[str, dict] = {}
    for host in hosts:
        if host == "codex" and not validate.codex_reads(manifest):
            result[host] = SKIPPED
            continue
        status, output = install(host, market, name, workdir / f"home-{host}")
        result[host] = {"status": status, "output": output}
    return result


def said(path: Path) -> dict:
    """The answer of the job that installs, a JSON object; empty when the file holds none."""
    try:
        answer = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return answer if isinstance(answer, dict) else {}


def heard(answer: object, sha: str, manifest: dict) -> dict[str, dict] | None:
    """What smoke() gave in the job that installs, from its answer, {"sha", "hosts"}; None
    unless each host was run at this commit. The answer is data: only our hosts, install()'s
    statuses and a printable text are kept, and the manifest alone has Codex skipped."""
    result: dict[str, dict] = {}
    try:
        if answer["sha"] != sha:
            return None
        for host in HOSTS:
            if host == "codex" and not validate.codex_reads(manifest):
                result[host] = SKIPPED
                continue
            status, output = answer["hosts"][host]["status"], answer["hosts"][host]["output"]
            if status not in ("pass", "fail", "unavailable") or not isinstance(output, str):
                return None
            text = "".join(c if c == "\n" or c.isprintable() else " " for c in output[-4000:])
            result[host] = {"status": status, "output": text}
    except (KeyError, TypeError):
        return None
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="install a plugin on the hosts")
    parser.add_argument("--name", required=True)
    parser.add_argument("--plugin-dir", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--hosts", default=",".join(HOSTS))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    hosts = tuple(args.hosts.split(","))
    result = smoke(args.name, Path(args.plugin_dir), Path(args.workdir), hosts)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for host, r in result.items():
            print(f"{host}: {r['status']}")
    statuses = {r["status"] for r in result.values()}
    if "fail" in statuses:
        return 1
    if "unavailable" in statuses:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
