"""Read a public GitHub repository through git: its tags, its default branch, a ref's commit,
a shallow checkout; and the ref the marketplace follows."""

from __future__ import annotations

import http.client
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SEMVER_RE = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)\Z")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
GIT_ENV = {
    **os.environ,
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_ASKPASS": "/bin/true",
    "GIT_LFS_SKIP_SMUDGE": "1",  # an LFS file stays its pointer, never downloaded
}
# what a checkout may hold; the largest listed repository has 60 MB and 9,000 entries
MAX_BYTES = 1 << 30
MAX_ENTRIES = 100_000


class RepositoryError(Exception):
    """A repository that cannot be read: private, deleted, mistyped, or unreachable."""


def repo_url(repository: str) -> str:
    return f"https://github.com/{repository}.git"


def parse_tags(ls_remote_output: str) -> dict[str, str]:
    """Tag name to commit sha; a peeled `^{}` line wins over the tag object's own sha."""
    tags: dict[str, str] = {}
    for line in ls_remote_output.splitlines():
        parts = line.split("\t")
        if len(parts) != 2 or not parts[1].startswith("refs/tags/"):
            continue
        sha, ref = parts
        name = ref[len("refs/tags/") :]
        if name.endswith("^{}"):
            tags[name[:-3]] = sha
        else:
            tags.setdefault(name, sha)
    return tags


def semver_key(tag: str) -> tuple[int, int, int] | None:
    match = SEMVER_RE.match(tag)
    return tuple(int(x) for x in match.groups()) if match else None


def latest_release(tags: dict[str, str]) -> tuple[str, str] | None:
    releases = [(semver_key(t), t) for t in tags if semver_key(t) is not None]
    if not releases:
        return None
    _, tag = max(releases)
    return tag, tags[tag]


def _git(args: list[str], cwd: Path | None = None, timeout: int = 300) -> str:
    try:
        return subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            errors="backslashreplace",  # git's names are bytes, not always UTF-8
            cwd=cwd,
            env=GIT_ENV,
            timeout=timeout,
        ).stdout
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip().splitlines()
        raise RepositoryError(detail[-1] if detail else "git failed") from error
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RepositoryError(str(error)) from error


def list_tags(repository: str) -> dict[str, str]:
    """Every tag with its commit, through `git ls-remote --tags` (peeled lines included)."""
    return parse_tags(_git(["ls-remote", "--tags", repo_url(repository)], timeout=60))


def parse_head(ls_remote_output: str) -> tuple[str, str]:
    """The default branch and its commit, from `git ls-remote --symref <url> HEAD`."""
    branch = sha = ""
    for line in ls_remote_output.splitlines():
        parts = line.split("\t")
        if len(parts) != 2 or parts[1] != "HEAD":
            continue
        if parts[0].startswith("ref: refs/heads/"):
            branch = parts[0][len("ref: refs/heads/") :]
        elif SHA_RE.match(parts[0]):
            sha = parts[0]
    if not branch or not sha:
        raise RepositoryError("no default branch")
    return branch, sha


def default_branch(repository: str) -> tuple[str, str]:
    """The default branch and its head commit."""
    return parse_head(_git(["ls-remote", "--symref", repo_url(repository), "HEAD"], timeout=60))


def resolve(repository: str, ref: str) -> str:
    """The commit of a tag or a branch, the tag first when a name is both; a full sha stands
    for itself."""
    if SHA_RE.match(ref):
        return ref
    tags = list_tags(repository)
    if ref in tags:
        return tags[ref]
    heads = _git(["ls-remote", "--heads", repo_url(repository), ref], timeout=60)
    for line in heads.splitlines():
        parts = line.split("\t")
        if len(parts) == 2 and parts[1] == f"refs/heads/{ref}":
            return parts[0]
    raise LookupError(f"{repository} has no tag or branch {ref}")


def has_file(repository: str, sha: str, path: str) -> bool:
    """Whether the file is at the commit, asked of raw.githubusercontent.com without a clone."""
    url = f"https://raw.githubusercontent.com/{repository}/{sha}/{urllib.parse.quote(path)}"
    request = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status == 200
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise RepositoryError(f"{url}: HTTP {error.code}") from error
    except (OSError, http.client.HTTPException) as error:
        # URLError, timeouts and ssl errors are OSErrors; a dropped or malformed response is
        # an HTTPException: every network failure is the repository's, never a crash
        raise RepositoryError(f"{url}: {error}") from error


def release(repository: str, path: str) -> tuple[str, str, bool]:
    """The ref the marketplace follows and its commit, and whether it is a tag.

    The latest release tag, when the plugin's manifest is at it; otherwise the default
    branch and its head: a repository whose tags predate the plugin is followed on its
    branch until a tag carries it.
    """
    latest = latest_release(list_tags(repository))
    manifest = f"{path}/plugin.json" if path else "plugin.json"
    if latest is not None and has_file(repository, latest[1], manifest):
        return latest[0], latest[1], True
    branch, sha = default_branch(repository)
    return branch, sha, False


def _check_size(checkout: Path) -> None:
    """RepositoryError when the fetched commit is over a limit. The listing is read as it
    comes, directories included, and stopped there: it can be far larger than the fetch."""
    entries = size = 0
    with subprocess.Popen(
        ["git", "ls-tree", "-r", "-t", "-l", "FETCH_HEAD"],
        cwd=checkout,
        env=GIT_ENV,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as git:
        for line in git.stdout:
            entries += 1
            blob = line.split(b"\t", 1)[0].split()[-1]  # "-" for a directory
            size += int(blob) if blob.isdigit() else 0
            if entries > MAX_ENTRIES or size > MAX_BYTES:
                # leaving the block closes the pipe, which ends git
                raise RepositoryError(
                    f"larger than {MAX_BYTES >> 30} GB or {MAX_ENTRIES:,} files and directories"
                )
    if git.returncode:
        raise RepositoryError("the commit's files cannot be listed")


def clone_at(repository: str, sha: str, dest: Path) -> None:
    """One commit, no history, no credentials, within the limits above."""
    dest.mkdir(parents=True, exist_ok=True)
    _git(["init", "-q"], cwd=dest)
    _git(["remote", "add", "origin", repo_url(repository)], cwd=dest)
    _git(["fetch", "-q", "--depth", "1", "origin", sha], cwd=dest)
    _check_size(dest)
    # not checkout, which exits 0 when it could not write a file
    _git(["reset", "-q", "--hard", "FETCH_HEAD"], cwd=dest)


def list_paths(checkout: Path) -> list[str]:
    """Every file of the checkout as git holds it, links included: a disk may make one of two."""
    listing = _git(["ls-files", "-z"], cwd=checkout)
    return [path for path in listing.split("\0") if path]


def rewritten(checkout: Path, plugin_dir: Path) -> list[str]:
    """The files git installs with another text than the one GitHub shows.

    The plugin's, or the repository's when a link of the plugin leads out of it. The attributes
    are the commit's: on disk, .gitattributes may be rewritten too, or a link.
    """
    root = os.path.realpath(plugin_dir)
    real = (Path(os.path.realpath(plugin_dir / path)) for path in list_paths(plugin_dir))
    scope = plugin_dir if all(path.is_relative_to(root) for path in real) else checkout
    extensions = ("bat", "cmd", "ps1", "psm1", "psd1", "sln", "*proj")
    windows = [f":(exclude,icase)*.{extension}" for extension in extensions]
    # a disk that ignores case opens it as .gitattributes, which git on another does not read
    name = ".gitattributes"
    found = [
        path
        for path in list_paths(checkout)
        if (last := path.rpartition("/")[2]) != name and last.casefold() == name
    ]
    for specs in (
        [":(exclude,attr:!working-tree-encoding)"],  # whatever its value
        [":(attr:ident)"],
        [":(attr:eol=crlf)", *windows],
    ):
        command = ["--attr-source=HEAD", "ls-files", "-z", "--full-name", "--", *specs]
        found += _git(command, cwd=scope).split("\0")
    return [path for path in found if path]
