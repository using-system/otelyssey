"""The record's fields, from the validated manifest first and the repository's metadata next.

The form gives the repository and the path only: the manifest at the validated commit is the
source of every other field, the repository's GitHub metadata fills what it leaves out, and
what neither gives is an error the contributor fixes in plugin.json. No text of the form
enters the record. A text past the store's limits is cut or left out, never an error.
"""

from __future__ import annotations

import argparse
import http.client
import json
import sys
from pathlib import Path

from scripts import stats, store, validate

# the store's field, the manifest's key, the repository metadata's key
FALLBACKS = (("description", "description", "description"), ("license", "license", "license"))
# what the store adds at the admission, so its rules can be run on the record here
PLACEHOLDERS = {
    "categories": [store.CATEGORIES[0]],
    "admitted_at": "1970-01-01",
    "stats": {"stars": 0, "forks": 0, "watchers": 0, "refreshed_at": "1970-01-01T00:00:00Z"},
}


def metadata(raw: dict) -> dict:
    """What the repository's GitHub API object gives the record: description, license, homepage,
    topics, and its owner as an author."""
    license_ = raw.get("license") or {}
    spdx = license_.get("spdx_id") if isinstance(license_, dict) else None
    owner = raw.get("owner") or {}
    return {
        "description": raw.get("description") or "",
        "license": spdx if isinstance(spdx, str) and spdx != "NOASSERTION" else "",
        "homepage": raw.get("homepage") or "",
        "topics": [t for t in raw.get("topics") or [] if isinstance(t, str)],
        "owner": {
            "name": owner.get("login") or "",
            "url": owner.get("html_url") or "",
        },
    }


def from_record(record: dict) -> dict:
    """The metadata shape from what an admitted record carries: the repository's last answer
    stands in when its API cannot be read (an email it once gave is not carried, the shape
    has none)."""
    author = record["author"]
    return {
        "description": record["description"],
        "license": record["license"],
        "homepage": record["homepage"],
        "topics": list(record["keywords"]),
        "owner": {"name": author["name"], "url": author.get("url", "")},
    }


def fetch_metadata(repository: str, token: str | None) -> dict:
    return metadata(stats.fetch_raw(repository, token))


def _text(value: object) -> str:
    return " ".join(value.split()) if isinstance(value, str) else ""


def _url(value: object, field: str) -> str:
    text = _text(value)
    fits = len(text) <= store.TEXT_LIMITS[field]
    return text if fits and store.URL_RE.match(text) else ""


def _author(raw: dict) -> dict:
    """The name, cut; the email and the url it has, when they fit: cut, they lead nowhere."""
    author = {"name": store.cut(_text(raw.get("name")), store.TEXT_LIMITS["author.name"])}
    email = _text(raw.get("email"))
    if email and len(email) <= store.TEXT_LIMITS["author.email"]:
        author["email"] = email
    if url := _url(raw.get("url"), "author.url"):
        author["url"] = url
    return author


def _keywords(raw: object) -> list[str]:
    words = [_text(k).lower() for k in raw] if isinstance(raw, list) else []
    return [k for k in words if 0 < len(k) <= store.KEYWORD_LENGTH][: store.KEYWORDS]


def derive(candidate: dict, validation: dict, meta: dict) -> tuple[dict, list[str], list[str]]:
    """The record (without categories, admitted_at, stats), its errors, and one line per field
    that the repository's metadata gave instead of the manifest."""
    manifest = validation["manifest"]
    errors: list[str] = []
    from_repository: list[str] = []
    record = {
        "name": manifest["name"],
        "repository": candidate["repository"],
        "path": candidate["path"],
        "ref": candidate["ref"],
        "sha": validation["sha"],
        "version": manifest["version"],
        "skills": validation["skills"],
        "mcp": validation["mcp"],
        "hooks": validation["hooks"],
        "submitted_in": candidate["submitted_in"],
    }
    if not validate.codex_reads(manifest):
        # a first release Codex does not read: the store has no earlier one to give it
        record["codex"] = None
    for field, key, meta_key in FALLBACKS:
        value = _text(manifest.get(key))
        if not value and _text(meta.get(meta_key)):
            value = _text(meta[meta_key])
            from_repository.append(field)
        record[field] = store.cut(value, store.TEXT_LIMITS[field])
    # a homepage is an https url or nothing, from either source: GitHub's field is free text
    record["homepage"] = _url(manifest.get("homepage"), "homepage")
    if not record["homepage"] and (homepage := _url(meta.get("homepage"), "homepage")):
        record["homepage"] = homepage
        from_repository.append("homepage")
    author = manifest.get("author")
    if isinstance(author, dict) and _text(author.get("name")):
        record["author"] = _author(author)
    else:
        record["author"] = _author(meta.get("owner") or {})
        if record["author"]["name"]:
            from_repository.append("author")
    record["keywords"] = _keywords(manifest.get("keywords"))
    if not record["keywords"]:
        # the topics describe the whole repository: not a plugin in a subdirectory of it
        record["keywords"] = [] if record["path"] else _keywords(meta.get("topics"))
        if record["keywords"]:
            from_repository.append("keywords")
    for field in ("description", "license"):
        if not record[field]:
            errors.append(
                f"plugin.json: no {field}, and the repository has none either: add a {field}"
            )
    if not record["author"]["name"]:
        errors.append("plugin.json: no author, and the repository's owner could not be read")
    ordered = {field: record[field] for field in store.FIELDS if field in record}
    # the store's own rules (a control character, a version, an email), so a record the
    # admission would refuse is a needs-changes here, not a failed admission after a ruling
    if not errors:
        errors += [
            f"{'mcp.json' if line.startswith('mcp') else 'plugin.json'}: {line}"
            for line in store.validate_record({**ordered, **PLACEHOLDERS})
        ]
    return ordered, errors, from_repository


DERIVED = ("description", "license", "homepage", "author", "keywords", "skills", "mcp", "hooks")
MISSING = "plugin.json: no "


def resync(record: dict, check: dict, meta: dict) -> tuple[dict, list[str]]:
    """An admitted record with its derived fields read again from the plugin at its sha (the
    validation: its manifest, its skills and what they say, its MCP servers, its hooks) and its
    repository's metadata. A description, a license or an author that neither gives keeps the
    record's value, and is reported; an empty homepage or keywords is a derived value.

    What the record pins (name, version, ref, sha) and what the pipeline decided (categories,
    submitted_in, admitted_at, stats) are untouched.
    """
    candidate = {k: record[k] for k in ("repository", "path", "ref", "submitted_in")}
    # the name and the version are the record's, pinned; the manifest gives the rest
    pinned = {**check["manifest"], "name": record["name"], "version": record["version"]}
    derived, errors, _ = derive(
        candidate, {**check, "sha": record["sha"], "manifest": pinned}, meta
    )
    kept = [e for e in errors if e.startswith(MISSING)]
    missing = {e.removeprefix(MISSING).split(",", 1)[0] for e in kept}
    updated = {**record, **{f: derived[f] for f in DERIVED if f not in missing}}
    # here and not in derive(): the intake's record goes into a comment, whose size is limited
    # and which the review reads
    updated["skill_list"] = check["skill_list"]
    return updated, kept


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="derive the record from the validated manifest")
    parser.add_argument("--candidate", required=True, help="intake.py --json output")
    parser.add_argument("--validation", required=True, help="validate.py --json output")
    parser.add_argument("--out", required=True, help="{record, errors, from_repository} JSON")
    args = parser.parse_args(argv)
    candidate = json.loads(Path(args.candidate).read_text(encoding="utf-8"))["candidate"]
    validation = json.loads(Path(args.validation).read_text(encoding="utf-8"))
    if validation["errors"]:
        print("the plugin does not validate: nothing to derive", file=sys.stderr)
        return 2
    try:
        meta = fetch_metadata(candidate["repository"], stats.token_from_env())
    except (OSError, http.client.HTTPException, ValueError) as error:
        # URLError and timeouts are OSErrors; a dropped response is an HTTPException
        print(f"{candidate['repository']}: metadata unreadable ({error})", file=sys.stderr)
        return 2
    record, errors, from_repository = derive(candidate, validation, meta)
    Path(args.out).write_text(
        json.dumps(
            {"record": record, "errors": errors, "from_repository": from_repository}, indent=2
        )
        + "\n",
        encoding="utf-8",
    )
    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
