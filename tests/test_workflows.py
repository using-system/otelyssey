"""The hand-written workflows that handle a plugin: their time limit, the issue they open."""

import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

WORKFLOWS = Path(__file__).parent.parent / ".github" / "workflows"


@pytest.mark.parametrize("name", ["intake.yml", "nightly.yml"])
def test_the_job_has_a_time_limit(name):
    assert re.search(r"^    timeout-minutes: \d+", (WORKFLOWS / name).read_text(), re.MULTILINE)


def test_the_nightly_issue_quotes_each_error_as_code(tmp_path: Path):
    text = (WORKFLOWS / "nightly.yml").read_text()
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", text, re.DOTALL).group(1))
    failed = {"status": "failed", "ref": "v2", "errors": ["plugin.json: `a` [b](https://c)"]}
    (tmp_path / "work-releases.json").write_text(json.dumps({"x": failed}))
    (tmp_path / "work-stats.json").write_text(json.dumps({"x": "no answer"}))
    gh = tmp_path / "gh"
    gh.write_text(
        f"#!{sys.executable}\nimport json, sys\n"
        "if sys.argv[1:3] == ['issue', 'create']:\n"
        "    json.dump(sys.argv, open('created.json', 'w'))\n"
    )
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, env=env, check=True)
    created = json.loads((tmp_path / "created.json").read_text())
    lines = created[created.index("--body") + 1].splitlines()
    assert "- `plugin.json: 'a' [b](https://c)`" in lines
    assert "- `no answer`" in lines
