from pathlib import Path

import pytest

from scripts import skills, store


def write(root: Path, files: dict[str, str | bytes], links: dict[str, str] | None = None) -> Path:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    for name, target in (links or {}).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).symlink_to(target)
    return root


def read(root: Path, path: str = "") -> list[dict]:
    found = skills.read(root, path)
    assert store.validate_skill_list(found) == []
    return found


def says(tmp_path: Path, front: str) -> dict:
    write(tmp_path, {"skills/tempo/SKILL.md": f"---\n{front}\n---\n\ndescription: the body\n"})
    (skill,) = read(tmp_path)
    assert skill.pop("name") == "tempo"
    return skill


def test_the_skills_are_listed_by_name(tmp_path: Path):
    files = {
        "p/skills/tempo/SKILL.md": "---\nname: x\ndescription: T.\ncompatibility: gcx\n---\n",
        "p/skills/loki/SKILL.md": "# no frontmatter",
        "p/skills/README.md": "x",
        "p/skills/shared/references/x.md": "x",
        "skills/other/SKILL.md": "x",
    }
    assert read(write(tmp_path, files), "p") == [
        {"name": "loki", "description": ""},
        {"name": "tempo", "description": "T.", "compatibility": "gcx"},
    ]


def test_a_plugin_without_skills_has_none(tmp_path: Path):
    assert read(write(tmp_path, {"plugin.json": "{}"})) == []


@pytest.mark.parametrize(
    "value,text",
    [
        ("Queries Tempo.", "Queries Tempo."),
        ("Queries\n  Tempo:\n  all of it", "Queries Tempo: all of it"),
        ("Queries Tempo # a comment", "Queries Tempo"),
        ("Ticket #12", "Ticket"),
        ("C#, F#", "C#, F#"),
        ("# a comment\n  Queries", "Queries"),
        (">\n  Queries\n  Tempo.\n\n  Use: it", "Queries Tempo. Use: it"),
        (">-  # why\n  Queries", "Queries"),
        ("|2+\n  Queries # all\n  'Tempo'", "Queries # all 'Tempo'"),
        ("\n  Queries Tempo.", "Queries Tempo."),
        ('"Says \\"hi\\": \\u2014 # all" # no', 'Says "hi": \u2014 # all'),
        ('"Queries\n  Tempo."', "Queries Tempo."),
        ('"Queries\t\\"Tempo\\"" # no', 'Queries "Tempo"'),
        # a long text as PyYAML writes it
        (
            '"Tempo \\u2014 \\"it\\": finds\\\n    \\ slow\\\n    er spans"',
            'Tempo \u2014 "it": finds slower spans',
        ),
        ('"C:\\\\ x"', "C:\\ x"),
        (r'"caf\xe9\n\U0001F600\ta\/b\e"', "caf\u00e9 \U0001f600 a/b"),
        (r'"\U99999999 \xzz"', "99999999 zz"),
        ("'It''s: # all' # no", "It's: # all"),
        ('"never closed', '"never closed'),
        ("a\x1b[31m\u202eb\u200bc\td", "a [31m b c d"),
        ('"\\ud800x"', "x"),
        ("<b>`x`</b>", "<b>`x`</b>"),
    ],
)
def test_a_value_is_read_as_yaml_gives_it_on_one_line(tmp_path: Path, value, text):
    front = f"name: tempo\ndescription: {value}\nlicense: MIT"
    assert says(tmp_path, front) == {"description": text}


def test_only_the_top_keys_of_the_frontmatter_count(tmp_path: Path):
    front = "metadata:\n  description: no\n  compatibility: no\ncompatibility:\nx-description: no"
    assert says(tmp_path, front) == {"description": ""}


def test_windows_lines_and_a_byte_order_mark_are_read(tmp_path: Path):
    text = "\ufeff---\r\ndescription: >\r\n  Queries\r\n  Tempo.\r\n---\r\n"
    write(tmp_path, {"skills/tempo/SKILL.md": text})
    assert read(tmp_path)[0]["description"] == "Queries Tempo."


def test_a_frontmatter_never_closed_or_not_text_says_nothing(tmp_path: Path):
    files = {
        "skills/a/SKILL.md": "---\ndescription: x\n",
        "skills/b/SKILL.md": "---\nx: y\n" + "#" * skills.SIZE + "\ndescription: x\n---\n",
        "skills/c/SKILL.md": b"\xff\xfe\x00---",
        "skills/d/SKILL.md": "",
    }
    assert [s["description"] for s in read(write(tmp_path, files))] == [""] * 4


@pytest.mark.parametrize(
    "value,cut",
    [
        ("a" * 10, "a" * 10),
        ("one two three", "one two\u2026"),
        ("one two, three", "one two\u2026"),
        ("a" * 11, "a" * 9 + "\u2026"),
        ("one seven four", "one seven\u2026"),
    ],
)
def test_a_long_text_is_cut_at_a_word(value, cut):
    assert skills.one_line(value, 10) == cut


def test_the_list_and_its_texts_are_bounded(tmp_path: Path):
    front = f"---\ndescription: {'word ' * 99}\ncompatibility: {'x' * 600}\n---\n"
    found = read(write(tmp_path, {f"skills/s{i:03}/SKILL.md": front for i in range(101)}))
    assert len(found) == 100 and found[-1]["name"] == "s099"
    assert len(found[0]["description"]) <= 300 and len(found[0]["compatibility"]) == 500


def test_a_name_is_cleaned_and_there_once(tmp_path: Path):
    names = ["a`b", "a\nb", "a b", "\u200b", "x" * 70]
    found = read(write(tmp_path, {f"skills/{name}/SKILL.md": "x" for name in names}))
    assert [skill["name"] for skill in found] == ["a b", "a'b", "x" * 63 + "\u2026"]


def test_a_link_is_followed_inside_the_checkout_only(tmp_path: Path):
    secret = "---\ndescription: secret\n---\n"
    write(
        tmp_path,
        {"out/SKILL.md": secret, "repo/skills/shared/SKILL.md": "---\ndescription: S.\n---\n"},
    )
    links = {
        "repo/p/skills/linked": "../../skills/shared",
        "repo/p/skills/outside": "../../../out",
        "repo/p/skills/file/SKILL.md": "../../../../out/SKILL.md",
        "repo/p/skills/loop": "loop",
        "repo/q/skills": "../../out/..",
    }
    write(tmp_path, {}, links)
    assert read(tmp_path / "repo", "p") == [{"name": "linked", "description": "S."}]
    assert read(tmp_path / "repo", "q") == []
