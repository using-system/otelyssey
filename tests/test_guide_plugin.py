"""The marketplace's own plugin: its manifest, its one skill, the commands the skill hands out."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import build, validate
from tests import test_site

ROOT = Path(__file__).parent.parent
PLUGIN = ROOT / "plugins" / "otelyssey-guide"
SKILL = PLUGIN / "skills" / "recommend-plugins" / "SKILL.md"
SITE = "https://using-system.github.io/otelyssey/api/plugins.json"
ONE = "https://using-system.github.io/otelyssey/api/plugins/<name>.json"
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
    head = re.match(
        r"---\nname: (.+)\ndescription: (.+)\n(disallowed-tools: .+\n)---\n", SKILL.read_text()
    )
    assert head and head[1] == SKILL.parent.name
    for spelling in ("plugin", "plugins"):  # Claude Code takes both
        for verb in ("install", "i", "marketplace"):
            assert f"Bash(claude {spelling} {verb} *)" in head[3]
    assert len(head[2]) <= 1024  # what the hosts keep of a description


def test_the_skill_fetches_the_catalogue_and_nothing_else():
    text = SKILL.read_text()
    assert set(re.findall(r"https?://[^\s`'\"?)]+", text)) == {
        SITE,
        ONE,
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


@pytest.mark.skipif(shutil.which("jq") is None, reason="needs jq")
def test_the_site_filters_read_what_the_site_writes(tmp_path):
    small = {"usefulness": 2, "accuracy": 4, "clarity": 4, "setup": 3}
    trials = [{"task": "t", "without": 5, "with": 6.9, "why": ""}]
    records = [test_site.record(), test_site.record("earlier")]
    reviews = [
        test_site.review(sha=records[0]["sha"], ratings=small, trials=trials),
        test_site.review("earlier", sha="2" * 40),  # of another release than the listed one
    ]
    written = test_site.built(tmp_path, records, reviews)

    def read(address: str, name: str = "") -> list[dict]:
        fetch, query = command(f"curl -fsSL {address} ").split(" | ", 1)
        path = fetch.rpartition("/otelyssey/")[2].replace("<name>", name)
        (tmp_path / "answer.json").write_text(written[path])
        query = query.replace("<agent>", "codex").replace("jq '", "jq -c '")
        out = run(f"{query} < answer.json", tmp_path)
        return [json.loads(line) for line in out.splitlines()]

    listed = {plugin["name"]: plugin for plugin in read(SITE)}
    assert listed["alpha"]["description"] == records[0]["description"]
    assert listed["alpha"]["review"] == {"effect": "none", "best_for": reviews[0]["best_for"]}
    (kept,) = read(ONE, "alpha")
    assert kept["review"]["effect"] == "none" and kept["install"]["steps"]
    assert {"needs", "hooks_detail", "skill_list"} <= set(kept)
    (earlier,) = read(ONE, "earlier")
    assert listed["earlier"]["review"] is None and earlier["review"] is None


def test_the_skill_holds_no_bound_of_its_own():
    # the website says what a review shows, and the guide repeats it
    assert not re.search(r"score_|\d points?\b", SKILL.read_text())


CONFIGURATION = {
    "collector.yaml": """\
exporters:
  otlp/a:
    endpoint: tempo:4317
    headers:
      authorization: "Basic hidden"
      token: >-
        glc_hidden==
  otlp/b:
    endpoint: "https://hidden@host.example/v1"
  otlp/c:
    endpoint: https://user:hidden@host.example:4317
  otlp/d:
    endpoint: 'https://otlp.vendor.example/v1/hidden'
    headers: {x-team: hidden}
  otlp/e:
    endpoint: hidden
    tls:
      key_pem: |
        -----BEGIN PRIVATE KEY-----
        hidden=
service:
  pipelines:
    traces: {receivers: [otlp], exporters: [otlp/a, otlp/b]}
""",
    "clock/collector.yaml": """\
exporters:
  googlecloud:
    project: hidden
  awsxray: {}
service:
  pipelines:
    traces:
      exporters:
        - googlecloud
""",
    "deploy/compose.yml": """\
services:
  tempo:
    image: grafana/tempo:2.6.1
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=https://api.backend.example/hidden
      - OTEL_EXPORTER_OTLP_HEADERS=x-team=hidden
""",
    "k8s.yaml": """\
env:
  - name: BACKEND
    value: https://tenant.cloud.example
  - name: JWT
    value: hidden.hidden.hidden
""",
    "Chart.yaml": "repository: https://bot:hidden@charts.example\n",
    "application.properties": """\
otel.exporter.otlp.headers=api-key=hidden
management.otlp.tracing.endpoint=https://spring.example/v1
""",
    ".env.yaml": "endpoint: hidden.example:4317\n",
}


def test_the_configuration_search_prints_no_secret(tmp_path):
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    for name, text in CONFIGURATION.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    out = run(command("git grep -noE"), tmp_path)
    assert "hidden" not in out and "user" not in out and "bot" not in out
    for seen in (
        "endpoint: tempo:4317",
        "clock/collector.yaml:2:  googlecloud:",
        "clock/collector.yaml:4:  awsxray: {}",
        "https://otlp.vendor.example/",
        "exporters: [otlp/a, otlp/b]",
        "image: grafana/tempo:2.6.1",
        "ENDPOINT=https://api.backend.example/",
        "value: https://tenant.cloud.example",
        "endpoint=https://spring.example/",
    ):
        assert seen in out


def test_no_command_takes_a_file_name():
    # the project's author chose it: in a shell it could be a command of its own
    assert not [c for c in COMMANDS if "<file" in c]


def test_the_telemetry_search_prints_names_and_leaves_env_files_closed(tmp_path):
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / ".env.local").write_text("OTEL_ONLY_IN_ENV=hidden\n")
    (tmp_path / "app" / "main.js").write_text(
        'import "@opentelemetry/sdk-node";\nconst HONEYCOMB_API_KEY = "hidden";\n'
    )
    (tmp_path / "app" / "app.csproj").write_text('<X Include="OpenTelemetry.Api" />\n')
    out = run(command("git grep -IohE"), tmp_path)
    assert "hidden" not in out and "OTEL_ONLY_IN_ENV" not in out
    for seen in ("@opentelemetry/sdk-node", "HONEYCOMB_API_KEY", "OpenTelemetry.Api"):
        assert seen in out
