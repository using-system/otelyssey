"""The marketplace's own plugin: its manifest, its one skill, the commands the skill hands out."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import build, validate

ROOT = Path(__file__).parent.parent
PLUGIN = ROOT / "plugins" / "otelyssey-guide"
SKILL = PLUGIN / "skills" / "recommend-plugins" / "SKILL.md"
SITE = "https://using-system.github.io/otelyssey/api/plugins.json"
RAW = f"https://raw.githubusercontent.com/{build.MARKETPLACE_REPO}/main"
COMMANDS = [
    line.strip()
    for block in re.findall(r"```sh\n(.+?)```", SKILL.read_text(), re.DOTALL)
    for line in block.splitlines()
    if line.strip()
]


def command(start: str) -> str:
    (found,) = [c for c in COMMANDS if c.startswith(start)]
    return found


def run(line: str, cwd: Path) -> str:
    return subprocess.run(
        ["bash", "-c", line], cwd=cwd, capture_output=True, text=True, check=True
    ).stdout


def test_the_plugin_is_valid_and_every_host_reads_it():
    manifest, errors = validate.check_manifest(PLUGIN, PLUGIN.name, "")
    assert errors == [] and validate.check_layout(PLUGIN) == []
    assert validate.codex_reads(manifest)


def test_the_plugin_is_one_skill_and_nothing_that_runs():
    files = {str(p.relative_to(PLUGIN)) for p in PLUGIN.rglob("*") if p.is_file()}
    assert files == {"plugin.json", "README.md", "LICENSE", str(SKILL.relative_to(PLUGIN))}


def test_the_skill_is_loadable():
    head = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", SKILL.read_text())
    assert head and head[1] == SKILL.parent.name
    assert len(head[2]) <= 1024  # what the hosts keep of a description


def test_the_skill_fetches_the_catalogue_and_nothing_else():
    text = SKILL.read_text()
    assert set(re.findall(r"https?://[^\s`'\"?)]+", text)) == {
        SITE,
        f"{RAW}/marketplace.json",
        f"{RAW}/marketplace/<name>/README.md",
    }
    assert (ROOT / "marketplace.json").is_file()


@pytest.mark.skipif(shutil.which("jq") is None, reason="needs jq")
def test_the_fallback_lists_every_plugin(tmp_path):
    _, listing = command(f"curl -fsSL {RAW}/marketplace.json").split(" | ", 1)
    lines = run(f"{listing} < '{ROOT / 'marketplace.json'}'", tmp_path).splitlines()
    catalogue = json.loads((ROOT / "marketplace.json").read_text())
    assert [json.loads(line)["name"] for line in lines] == [p["name"] for p in catalogue["plugins"]]


CONFIGURATION = """\
receivers:
  otlp:
exporters:
  otlp/a:
    endpoint: tempo:4317
    headers:
      authorization: "Basic hidden"
  otlp/b:
    endpoint: "https://hidden@host.example/v1"
  otlp/c:
    endpoint: https://user:hidden@host.example:4317
  otlp/d:
    endpoint: "https://otlp.vendor.example/v1/hidden"
    headers: {x-team: hidden}
    api_key: hidden
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [otlp/a, otlp/b]
services:
  tempo:
    image: grafana/tempo:2.6.1
    environment:
      - OTEL_EXPORTER_OTLP_HEADERS=x-team=hidden
"""


def test_the_configuration_search_prints_no_value(tmp_path):
    (tmp_path / "collector.yaml").write_text(CONFIGURATION)
    out = run(command("grep ").replace("<file>", "collector.yaml"), tmp_path)
    assert "hidden" not in out
    for seen in (
        "endpoint: tempo:4317",
        "https://otlp.vendor.example/",
        "exporters: [otlp/a, otlp/b]",
        "image: grafana/tempo:2.6.1",
        "OTEL_EXPORTER_OTLP_HEADERS=",
    ):
        assert seen in out


def test_the_telemetry_search_prints_names_and_leaves_env_files_closed(tmp_path):
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / ".env.local").write_text("OTEL_ONLY_IN_ENV=hidden\n")
    (tmp_path / "app" / "main.js").write_text(
        'import "@opentelemetry/sdk-node";\nconst HONEYCOMB_API_KEY = "hidden";\n'
    )
    (tmp_path / "app" / "app.csproj").write_text('<X Include="OpenTelemetry.Api" />\n')
    out = run(command("git grep "), tmp_path)
    assert "hidden" not in out and "OTEL_ONLY_IN_ENV" not in out
    for seen in ("@opentelemetry/sdk-node", "HONEYCOMB_API_KEY", "OpenTelemetry.Api"):
        assert seen in out
