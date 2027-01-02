import subprocess
from pathlib import Path

import pytest

from scripts import gitrepo

FIXTURE = (Path(__file__).parent / "fixtures" / "ls" / "tags.txt").read_text()


def test_parse_tags_prefers_the_peeled_commit():
    tags = gitrepo.parse_tags(FIXTURE)
    assert tags["v1.0.0"] == "b" * 40
    assert tags["v1.2.0"] == "d" * 40
    assert tags["nightly"] == "e" * 40


def test_semver_key_reads_release_tags_only():
    assert gitrepo.semver_key("v1.10.0") == (1, 10, 0)
    assert gitrepo.semver_key("1.2.3") == (1, 2, 3)
    assert gitrepo.semver_key("nightly") is None
    assert gitrepo.semver_key("v1.2.0\n") is None
    assert gitrepo.semver_key("v1.2.0-rc1") is None


def test_latest_release_sorts_numerically():
    assert gitrepo.latest_release(gitrepo.parse_tags(FIXTURE)) == ("v1.10.0", "c" * 40)


def test_latest_release_none_without_release_tags():
    assert gitrepo.latest_release({"nightly": "e" * 40}) is None


def test_parse_head_reads_the_default_branch_and_its_commit():
    output = "ref: refs/heads/main\tHEAD\n" + "a" * 40 + "\tHEAD\n"
    assert gitrepo.parse_head(output) == ("main", "a" * 40)


def test_parse_head_without_a_symref_is_an_error():
    with pytest.raises(gitrepo.RepositoryError):
        gitrepo.parse_head("a" * 40 + "\tHEAD\n")


def test_resolve_takes_a_full_sha_as_itself(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda *a: pytest.fail("looked up"))
    assert gitrepo.resolve("contoso/plugin", "b" * 40) == "b" * 40


def test_a_sha_with_a_trailing_newline_is_not_a_sha(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda repository: {})
    monkeypatch.setattr(gitrepo, "_git", lambda args, **kw: "")
    with pytest.raises(LookupError):
        gitrepo.resolve("contoso/plugin", "b" * 40 + "\n")


def test_resolve_a_tag_by_name(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda repository: {"v1.0.0": "c" * 40})
    assert gitrepo.resolve("contoso/plugin", "v1.0.0") == "c" * 40


def test_resolve_a_branch_by_name(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda repository: {})
    heads = "e" * 40 + "\trefs/heads/feature/main\n" + "d" * 40 + "\trefs/heads/main\n"
    monkeypatch.setattr(gitrepo, "_git", lambda args, **kw: heads)
    assert gitrepo.resolve("contoso/plugin", "main") == "d" * 40
    with pytest.raises(LookupError):
        gitrepo.resolve("contoso/plugin", "develop")


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code: int):
    def urlopen(request, timeout):
        raise gitrepo.urllib.error.HTTPError(request.full_url, code, "x", {}, None)

    return urlopen


def test_has_file_maps_the_probe(monkeypatch):
    seen = []

    def ok(request, timeout):
        seen.append((request.method, request.full_url))
        return FakeResponse()

    monkeypatch.setattr(gitrepo.urllib.request, "urlopen", ok)
    assert gitrepo.has_file("contoso/plugin", "a" * 40, "plugins/my plugin/plugin.json") is True
    assert seen == [
        (
            "HEAD",
            "https://raw.githubusercontent.com/contoso/plugin/"
            + "a" * 40
            + "/plugins/my%20plugin/plugin.json",
        )
    ]
    monkeypatch.setattr(gitrepo.urllib.request, "urlopen", http_error(404))
    assert gitrepo.has_file("contoso/plugin", "a" * 40, "plugin.json") is False
    monkeypatch.setattr(gitrepo.urllib.request, "urlopen", http_error(503))
    with pytest.raises(gitrepo.RepositoryError):
        gitrepo.has_file("contoso/plugin", "a" * 40, "plugin.json")

    def dropped(request, timeout):
        raise gitrepo.http.client.RemoteDisconnected("gone")

    monkeypatch.setattr(gitrepo.urllib.request, "urlopen", dropped)
    with pytest.raises(gitrepo.RepositoryError):
        gitrepo.has_file("contoso/plugin", "a" * 40, "plugin.json")


def test_release_is_the_latest_tag_carrying_the_manifest(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda repository: {"v1.0.0": "a" * 40})
    monkeypatch.setattr(gitrepo, "has_file", lambda repository, sha, path: path == "plugin.json")
    monkeypatch.setattr(gitrepo, "default_branch", lambda repository: ("main", "b" * 40))
    assert gitrepo.release("contoso/plugin", "") == ("v1.0.0", "a" * 40, True)
    assert gitrepo.release("contoso/plugin", "plugins/x") == ("main", "b" * 40, False)


def test_release_without_a_tag_is_the_default_branch(monkeypatch):
    monkeypatch.setattr(gitrepo, "list_tags", lambda repository: {})
    monkeypatch.setattr(gitrepo, "has_file", lambda *a: pytest.fail("asked"))
    monkeypatch.setattr(gitrepo, "default_branch", lambda repository: ("main", "b" * 40))
    assert gitrepo.release("contoso/plugin", "") == ("main", "b" * 40, False)


def test_an_unreadable_repository_is_a_named_error(tmp_path: Path):
    with pytest.raises(gitrepo.RepositoryError):
        gitrepo.clone_at("contoso/does-not-exist", "1" * 40, tmp_path / "x")


def git(source: Path, *args: str, stdin: str = "") -> str:
    config = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=0"]
    command = ["git", "-C", str(source), *config, *args]
    done = subprocess.run(command, check=True, capture_output=True, text=True, input=stdin)
    return done.stdout.strip()


@pytest.fixture
def repository(tmp_path: Path, monkeypatch) -> str:
    """A local repository of two files of 3 bytes, one in a directory; its commit."""
    source = tmp_path / "source"
    (source / "skills").mkdir(parents=True)
    (source / "plugin.json").write_text("{}\n")
    (source / "skills" / "a.md").write_text("a\n\n")
    git(source, "init", "-q")
    git(source, "add", ".")
    git(source, "commit", "-q", "-m", "c")
    monkeypatch.setattr(gitrepo, "repo_url", lambda repository: source.as_uri())
    return git(source, "rev-parse", "HEAD")


def test_clone_at_checks_the_commit_out(tmp_path: Path, monkeypatch, repository):
    monkeypatch.setattr(gitrepo, "MAX_ENTRIES", 3)  # a directory counts
    monkeypatch.setattr(gitrepo, "MAX_BYTES", 6)
    gitrepo.clone_at("contoso/plugin", repository, tmp_path / "x")
    assert (tmp_path / "x" / "skills" / "a.md").read_text() == "a\n\n"


@pytest.mark.parametrize("limit, value", [("MAX_ENTRIES", 2), ("MAX_BYTES", 5)])
def test_a_repository_over_a_limit_is_not_checked_out(
    tmp_path: Path, monkeypatch, repository, limit, value
):
    monkeypatch.setattr(gitrepo, limit, value)
    with pytest.raises(gitrepo.RepositoryError, match="larger than"):
        gitrepo.clone_at("contoso/plugin", repository, tmp_path / "x")
    assert [p.name for p in (tmp_path / "x").iterdir()] == [".git"]


def test_a_commit_that_cannot_be_listed_is_a_repository_error(repository, tmp_path: Path):
    # nothing was fetched: there is no FETCH_HEAD
    with pytest.raises(gitrepo.RepositoryError, match="cannot be listed"):
        gitrepo._check_size(tmp_path / "source")


def test_an_incomplete_checkout_is_a_repository_error(tmp_path: Path, repository):
    source = tmp_path / "source"
    blob = git(source, "rev-parse", "HEAD:plugin.json")
    # a name too long for the file system, in a directory the checkout creates
    skills = git(source, "mktree", stdin=f"100644 blob {blob}\t{'n' * 300}\n")
    entries = f"100644 blob {blob}\tplugin.json\n040000 tree {skills}\tskills\n"
    tree = git(source, "mktree", stdin=entries)
    commit = git(source, "commit-tree", tree, "-m", "c")
    git(source, "update-ref", "HEAD", commit)
    with pytest.raises(gitrepo.RepositoryError, match="reset"):
        gitrepo.clone_at("contoso/plugin", commit, tmp_path / "x")


def test_git_leaves_the_lfs_files_as_pointers():
    alias = "alias.skip=!echo $GIT_LFS_SKIP_SMUDGE"
    assert gitrepo._git(["-c", alias, "skip"]).strip() == "1"


def test_list_paths_gives_the_files_as_git_holds_them(tmp_path: Path):
    gitrepo._git(["init", "-q"], cwd=tmp_path)
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "caf\u00e9 x.md").write_text("x")
    gitrepo._git(["add", "-A"], cwd=tmp_path)
    blob = gitrepo._git(["hash-object", "a/caf\u00e9 x.md"], cwd=tmp_path).strip()
    # a second case of one path, which not every disk can hold
    # a link, and a name that is not UTF-8
    for entry in (f"120000,{blob},A/x", f"100644,{blob},b\udcff"):
        gitrepo._git(["update-index", "--add", "--cacheinfo", entry], cwd=tmp_path)
    assert gitrepo.list_paths(tmp_path) == ["A/x", "a/caf\u00e9 x.md", r"b\xff"]


def commit_all(source: Path) -> None:
    git(source, "init", "-q")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "c")


@pytest.mark.parametrize(
    "attributes,expected",
    [
        ("*.sh eol=crlf", ["p/hooks/a.sh"]),
        ("* eol=crlf\n*.sh eol=lf\n*.py eol=lf\n*.txt eol=lf", []),  # the Windows files
        ("*.sh working-tree-encoding=UTF-16LE", ["p/hooks/a.sh"]),
        ("*.py export-subst\n.git_archival.txt export-subst", []),
        ("*.sh ident", ["p/hooks/a.sh"]),
        ("[attr]windows eol=crlf\n*.sh windows", ["p/hooks/a.sh"]),
        ("* text=auto eol=lf\n*.png binary\n*.zip filter=lfs -text", []),
        ("/other.sh ident", []),
    ],
)
@pytest.mark.parametrize("link", [False, True])
def test_the_files_git_rewrites_are_named(tmp_path: Path, attributes, expected, link):
    source, hooks = tmp_path / "source", tmp_path / "source" / "p" / "hooks"
    hooks.mkdir(parents=True)
    windows = [f"a.{extension}" for extension in ("BAT", "cmd", "ps1", "psm1", "psd1")]
    others = ["a.sln", "a.csproj", "_version.py", ".git_archival.txt", "../../other.sh"]
    for file in ("a.sh", *windows, *others):
        (hooks / file).write_text("echo $Id:a$\n")
    # git checks out with the attributes of a link's own text
    attributes_file = source / ".gitattributes"
    if link:
        attributes_file.symlink_to(attributes)
    else:
        attributes_file.write_text(attributes)
    commit_all(source)
    assert gitrepo.rewritten(source, source / "p") == expected


def test_attributes_that_git_rewrites_still_count(tmp_path: Path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.sh").write_text("x\n")
    commit_all(source)
    text = ".gitattributes working-tree-encoding=UTF-16\n*.sh eol=crlf\n"
    blob = git(source, "hash-object", "-w", "--stdin", stdin=text)
    git(source, "update-index", "--add", "--cacheinfo", f"100644,{blob},.gitattributes")
    git(source, "commit", "-q", "-m", "c")
    monkeypatch.setattr(gitrepo, "repo_url", lambda repository: source.as_uri())
    checkout = tmp_path / "x"
    gitrepo.clone_at("contoso/plugin", git(source, "rev-parse", "HEAD"), checkout)
    assert (checkout / "a.sh").read_bytes() == b"x\r\n"
    assert gitrepo.rewritten(checkout, checkout) == [".gitattributes", "a.sh"]


def test_a_link_out_of_the_plugin_brings_the_repository_s_files(tmp_path: Path):
    (tmp_path / "p").mkdir()
    (tmp_path / "other.sh").write_text("x\n")
    (tmp_path / "p" / "a.sh").symlink_to("../other.sh")
    (tmp_path / ".gitattributes").write_text("other.sh eol=crlf\n")
    commit_all(tmp_path)
    assert gitrepo.rewritten(tmp_path, tmp_path / "p") == ["other.sh"]


@pytest.mark.parametrize("name", [".GITATTRIBUTES", "docs/.GitAttributes"])
def test_attributes_only_some_disks_read_are_named(tmp_path: Path, name):
    (tmp_path / "p").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / name).write_text("")
    commit_all(tmp_path)
    assert gitrepo.rewritten(tmp_path, tmp_path / "p") == [name]
