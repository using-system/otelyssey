"""Follow every admitted plugin's releases: a newer tag carrying the plugin, otherwise a new
manifest version on the default branch; revalidate it, re-pin the record on a pass, its
derived fields read again from the new manifest."""

from __future__ import annotations

import argparse
import http.client
import json
import shutil
import signal
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from scripts import derive, gitrepo, hooks, hooks_review, skills, smoke, stats, store, validate

SmokeFn = Callable[[str, str, Path, Path], dict[str, dict] | None]
# what a record can be without: from before the store had it, or since its admission
LATER = ("skill_list", "hooks")
PLUGIN_SECONDS = 300  # a whole nightly takes under two minutes


class TooSlow(Exception):
    """Not an OSError, which the code it interrupts would take for a failure of its own."""


@contextmanager
def _at_most(seconds: int) -> Iterator[None]:
    def stop(signum, frame):
        raise TooSlow(f"not done after {seconds} s")

    signal.signal(signal.SIGALRM, stop)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)


def _failed(ref: str, errors: list[str]) -> dict:
    """The errors quote the plugin: kept to a few printable lines, which the nightly can hand
    to the command that opens the issue."""
    lines = ["".join(c if c.isprintable() else " " for c in e[:500]) for e in errors[:20]]
    # a log reads `##[` as a command, wherever it stands in the line
    return {"status": "failed", "ref": ref, "errors": [e.replace("##[", "# [") for e in lines]}


def _install_errors(result: dict[str, dict]) -> list[str]:
    """One line per host whose install did not pass, ending with its output's last line."""
    errors = []
    for host, r in result.items():
        if r["status"] not in ("pass", "skipped"):
            last = (r["output"].strip().splitlines() or [""])[-1]
            errors.append(f"install on {host}: {r['status']}: {last}")
    return errors


def fill(root: Path, record: dict, checkout: Path) -> list[str]:
    """The fields of LATER that the record has not, read at the commit it lists; the reasons when
    one stays absent, for the next nightly to try again."""
    try:
        gitrepo.clone_at(record["repository"], record["sha"], checkout)
    except gitrepo.RepositoryError as error:
        return [f"repository: {error}"]
    errors: list[str] = []
    filled = dict(record)
    if "skill_list" not in record:
        filled["skill_list"] = skills.read(checkout, record["path"])
    if "hooks" not in record:
        found, errors = hooks.read(checkout, record["path"])
        if not errors:
            filled["hooks"] = found
    if filled != record:
        store.write_record(root, filled)
    return errors


def follow(
    root: Path,
    workdir: Path,
    smoke_fn: SmokeFn | None = None,
    reviews: dict[str, dict] | None = None,
) -> dict[str, dict]:
    """Per record name: status unchanged, updated, held or failed; the ref looked at; the errors;
    for a held release, `ask`, the hooks-review issue it needs.

    A repository with a release tag carrying the plugin is followed by tag: a tag other than
    the record's is a release. Without one, the default branch is followed by manifest
    version: a head with the record's version, or none, is not a release, valid or not, and
    the record keeps its commit. A record on a tag whose plugin is at neither the latest tag
    nor the head is a failure: the plugin vanished.
    With smoke_fn, a release that validates is also installed on the hosts (the intake's
    smoke replayed on the checkout, or what it gave in another job, None when it was not run
    at this commit) and is re-pinned only when every host passes.
    A re-pin reads the derived fields again from the new manifest, the repository's
    metadata filling the gaps as the intake does; a field neither gives keeps its value, and
    the record's values stand in for the repository's when its API cannot be read.
    A release whose schema Codex does not read leaves Codex on the record's previous one,
    until a release it reads.
    Any error on one plugin, or PLUGIN_SECONDS spent on it, is its own failure: the others go on.
    A release with hooks is held until the review accepts its commit in the plugin's open issue
    (hooks_review.collect): that commit is then the one followed, the latest the next night.
    A record without a field of LATER gets it at the release it ends the follow on.
    """
    result: dict[str, dict] = {}
    for name, record in store.load_store(root).items():
        ref = record["ref"]
        review = (reviews or {}).get(name, {})
        accepted = review.get("verdict") == "accepted" and review["sha"] != record["sha"]
        try:
            with _at_most(PLUGIN_SECONDS):
                if accepted:
                    ref, sha, tagged = review["ref"], review["sha"], review["ref"] != ref
                else:
                    ref, sha, tagged = gitrepo.release(record["repository"], record["path"])
                result[name] = _follow_one(
                    root, workdir / name, record, ref, sha, tagged, smoke_fn, accepted
                )
        except gitrepo.RepositoryError as error:
            result[name] = _failed(ref, [f"repository: unreadable ({error})"])
        except Exception as error:
            # whatever one plugin does, the others are followed
            result[name] = _failed(ref, [f"follow: {type(error).__name__}: {error}"])
        finally:
            # its checkout and its installs: the disk is the next plugin's
            shutil.rmtree(workdir / name, ignore_errors=True)
    for name, record in store.load_store(root).items():
        if all(field in record for field in LATER):
            continue
        try:
            with _at_most(PLUGIN_SECONDS):
                errors = fill(root, record, workdir / name / "listed")
        except Exception as error:
            errors = [f"{type(error).__name__}: {error}"]
        finally:
            shutil.rmtree(workdir / name, ignore_errors=True)
        for line in _failed(record["ref"], errors)["errors"]:
            print(f"{name}: skills or hooks not read: {line}", file=sys.stderr)
    return result


def _follow_one(
    root: Path,
    workdir: Path,
    record: dict,
    ref: str,
    sha: str,
    tagged: bool,
    smoke_fn: SmokeFn | None,
    accepted: bool,
) -> dict:
    """The result of one record (see follow), its repository's release being ref at sha, whose
    hooks the review accepted or not."""
    unchanged = {"status": "unchanged", "ref": ref, "errors": []}
    if ref == record["ref"] and (tagged or sha == record["sha"]):
        return unchanged
    name = record["name"]
    check = validate.validate(record["repository"], sha, record["path"], name, "", workdir)
    if any(error.startswith("repository:") for error in check["errors"]):
        # not checked out, too large among others: nothing is known of its version
        return _failed(ref, check["errors"])
    version = check["manifest"].get("version")
    if not tagged and version is None and record["ref"] != ref:
        # the record was on a tag, and the plugin is at neither the latest tag nor the head
        errors = ["plugin.json: at neither the latest release tag nor the default branch"]
        return _failed(ref, errors + check["errors"])
    if not tagged and version in (record["version"], None):
        # the head moved without a release: a work-in-progress commit, valid or not
        return unchanged
    if check["errors"]:
        return _failed(ref, check["errors"])
    repinned = {**record, "ref": ref, "sha": sha, "version": version}
    # a first tag on the listed commit brings no hook the store has not
    if check["hooks"] and not accepted and sha != record["sha"]:
        if errors := store.validate_record(repinned):
            return _failed(ref, [f"plugin.json: {error}" for error in errors])
        ask = hooks_review.request(repinned, check["hooks"])
        return {"status": "held", "ref": ref, "errors": [], "ask": ask}
    if smoke_fn is not None:
        checkout = workdir / "checkout"
        plugin_dir = checkout / record["path"] if record["path"] else checkout
        hosts = smoke_fn(name, sha, plugin_dir, workdir / "smoke")
        errors = [smoke.NOT_RUN] if hosts is None else _install_errors(hosts)
        if errors:
            return _failed(ref, errors)
    if validate.codex_reads(check["manifest"]):
        repinned.pop("codex", None)
    else:
        repinned.setdefault("codex", {key: record[key] for key in store.PIN})
    try:
        meta = derive.fetch_metadata(record["repository"], stats.token_from_env())
    except (OSError, http.client.HTTPException, ValueError):
        # the record's values stand in for the repository's: an unreadable API neither
        # holds a release back nor empties what the repository had given
        meta = derive.from_record(record)
    repinned, _ = derive.resync(repinned, check, meta)
    try:
        store.write_record(root, repinned)
    except ValueError as error:
        # the value the store refuses is the plugin's: the contributor fixes the file named
        source = "mcp.json" if str(error).startswith("mcp") else "plugin.json"
        return _failed(ref, [f"{source}: {error}"])
    return {"status": "updated", "ref": ref, "errors": []}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="follow the admitted plugins' releases")
    parser.add_argument("--root", default=".")
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--smoke", action="store_true", help="also install a release on the hosts")
    parser.add_argument(
        "--installs", type=Path, help="what the hosts said: written with --smoke, read without"
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--reviews", type=Path, help="hooks_review.py's; while it is missing, hooks are held"
    )
    args = parser.parse_args(argv)
    known = args.reviews and args.reviews.exists()
    reviews = json.loads(args.reviews.read_text(encoding="utf-8")) if known else {}
    answers = smoke.said(args.installs) if args.installs and not args.smoke else {}

    def install(name: str, sha: str, plugin_dir: Path, workdir: Path) -> dict[str, dict]:
        # stopped over its limit, an install has failed: only one that was not run is tried again
        stopped = {"status": "fail", "output": "the install did not end"}
        answers[name] = {"sha": sha, "hosts": dict.fromkeys(smoke.HOSTS, stopped)}
        hosts = smoke.smoke(name, plugin_dir, workdir)
        # a job's output is small: the end of each text, whose last line is the one reported
        said = {host: {**r, "output": r["output"].strip()[-500:]} for host, r in hosts.items()}
        answers[name] = {"sha": sha, "hosts": said}
        return hosts

    def heard(name: str, sha: str, plugin_dir: Path, workdir: Path) -> dict[str, dict] | None:
        manifest = json.loads((plugin_dir / "plugin.json").read_text(encoding="utf-8"))
        return smoke.heard(answers.get(name), sha, manifest)

    smoke_fn = install if args.smoke else heard if args.installs else None
    result = follow(Path(args.root), Path(args.workdir), smoke_fn, reviews)
    if args.installs and args.smoke:
        args.installs.write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
    if args.json:
        # the same JSON, in a log that reads `##[` as a command wherever it stands in the line
        print(json.dumps(result, indent=2).replace("##[", "#\\u0023["))
    else:
        for name, r in result.items():
            print(f"{name}: {r['status']} {r['ref']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
