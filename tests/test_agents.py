"""The agents, skills and lessons that Claude Code and OpenCode load from one source."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
AGENTS = sorted((ROOT / "agents").glob("*.md"))
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))


def frontmatter(path: Path) -> dict[str, str]:
    block = re.match(r"---\n(.+?)\n---\n\n?\S", path.read_text(), re.DOTALL)
    assert block, f"{path} has no frontmatter"
    return dict(line.split(": ", 1) for line in block[1].split("\n"))


@pytest.mark.parametrize("link", [".claude/agents", ".claude/skills", ".opencode/agents"])
def test_both_hosts_read_the_same_files(link):
    assert (ROOT / link).is_symlink()
    assert (ROOT / link).resolve() == ROOT / Path(link).name


@pytest.mark.parametrize("path", AGENTS, ids=lambda p: p.stem)
def test_an_agent_has_what_both_hosts_understand(path):
    # `tools`, `model` and `permission` have another form on each host
    fields = frontmatter(path)
    assert set(fields) == {"name", "description", "mode"}
    assert fields["name"] == path.stem
    assert fields["mode"] == ("primary" if path.stem == "orchestrator" else "subagent")


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_a_skill_is_loadable(path):
    fields = frontmatter(path)
    assert fields["name"] == path.parent.name and fields["description"]


def test_agents_md_names_each_agent_and_skill():
    text = (ROOT / "AGENTS.md").read_text()
    for name in [p.stem for p in AGENTS] + [f"skills/{p.parent.name}" for p in SKILLS]:
        assert f"`{name}`" in text


def test_lessons_stay_short_and_dated():
    items = re.findall(r"^- .*", (ROOT / "lessons.md").read_text(), re.MULTILINE)
    assert 0 < len(items) <= 25
    assert all(re.match(r"- \*\*\d{4}-\d\d-\d\d, ", item) for item in items)
