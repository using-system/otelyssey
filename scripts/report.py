"""The one comment the intake workflow leaves on a submission, and its verdict."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from scripts import compare, store
from scripts import smoke as hosts

MARK = "<!-- otelyssey-intake -->"
CANDIDATE_MARK = "<!-- otelyssey-candidate "


def _read_json(path: str | None) -> dict | None:
    """The file's JSON, or None when it is absent, empty or not JSON (the step did not run)."""
    if not path or not Path(path).is_file():
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError:
        return None


def one_line(item: str) -> str:
    """A list item on one line: a newline in an error or a note could start a line of the
    comment the pipeline signs, a ruling among them."""
    return " ".join(item.split())


def candidate_block(record: dict) -> str:
    """The record as JSON whose `>` is escaped: no manifest value can close the HTML comment."""
    return json.dumps(record, ensure_ascii=False).replace(">", "\\u003e")


def facts(plugin: dict) -> str:
    """What a ruling is on: the intake states it, the review copies it, the admission compares
    it with the record. `/` is the repository's root, which no path of the store spells."""
    return (
        f"`{plugin['name']}` `{plugin['version']}` of `{plugin['repository']}` "
        f"path `{plugin['path'] or '/'}` at `{plugin['sha']}`"
    )


def hooks(found: dict) -> str:
    """Where a plugin's hooks are and when they run: what the review reads first."""
    declared = ", ".join(f"`{path}`" for path in found["locations"])
    events = ", ".join(f"`{event}`" for event in found["events"]) or "none read"
    return f"**Hooks**: declared in {declared}; events: {events}"


def render(
    candidate: dict,
    errors: list[str],
    validation: dict | None,
    derived: dict | None,
    smoke: dict | None,
    records: dict[str, dict] | None = None,
) -> tuple[str, str]:
    """The comment and its verdict: format-ok, needs-changes or infra-error.

    The derivation (derive.py) gives the record, its errors and the fields the repository's
    metadata filled; it runs after a validation that passed.
    """
    lines = [MARK, "## Intake", ""]
    if errors:
        lines.append("**Form**: needs changes")
        lines += [f"- {one_line(e)}" for e in errors]
        lines += ["", "Edit the issue; the checks run again on every edit."]
        return "\n".join(lines) + "\n", "needs-changes"
    lines.append("**Form**: pass")
    ref = candidate.get("ref", "")
    # the review rules on the visible text, never on the block: the facts it rules on stand
    # here in backticks, the full sha below
    if validation and not validation["errors"]:
        plugin = {**validation["manifest"], "sha": validation["sha"]}
        plugin |= {key: candidate[key] for key in ("repository", "path")}
        lines.append(f"**Plugin**: {facts(plugin)}")
    verdict = "format-ok"
    if validation is None:
        lines.append("**Plugin at the ref**: not run")
        verdict = "infra-error"
    elif validation["errors"]:
        sha = (validation.get("sha") or "")[:12] or "unresolved"
        lines.append(f"**Plugin at `{ref}`**: needs changes (commit `{sha}`)")
        lines += [f"- {one_line(e)}" for e in validation["errors"]]
        verdict = "needs-changes"
    else:
        lines.append(f"**Plugin at `{ref}`**: pass (commit `{validation['sha']}`)")
        if validation.get("servers_elsewhere"):
            named = [
                f"`{s['name']}` in `{s['file']}`" if s["name"] else f"`{s['file']}`"
                for s in validation["servers_elsewhere"]
            ]
            lines.append(f"**Servers outside `mcp.json`**: {', '.join(named)}")
        if validation.get("hooks"):
            lines.append(hooks(validation["hooks"]))
    if validation and validation.get("notes"):
        # a note quotes a directory's name: only characters the review is shown as they are
        notes = [re.sub(r"[&<>`]", "?", one_line(n)) for n in validation["notes"]]
        lines += ["", "Notes (informational):"] + [f"- {n}" for n in notes]
    if verdict == "format-ok":
        if lines[-1].startswith("- "):
            lines.append("")  # closes the notes list: the next line is a paragraph, not a bullet
        if derived is None:
            lines.append("**Record**: not derived")
            verdict = "infra-error"
        elif derived["errors"]:
            lines.append("**Record**: needs changes")
            lines += [f"- {one_line(e)}" for e in derived["errors"]]
            verdict = "needs-changes"
        else:
            filled = derived.get("from_repository") or []
            source = "every field from plugin.json"
            if filled:
                source = (
                    f"{', '.join(filled)} from the repository (plugin.json has none), "
                    "the rest from plugin.json"
                )
            lines.append(f"**Record**: {source}")
            close = compare.line(derived["record"], validation, records or {})
            lines.append(f"**Store**: {close}")
    if verdict == "format-ok":
        if smoke is None:
            lines.append("**Install**: not run")
            verdict = "infra-error"
        else:
            for host, r in smoke.items():
                lines.append(f"**Install on {host}**: {r['status']}")
                if r["status"] == "skipped":
                    lines[-1] += f" ({r['output']})"
                elif r["status"] != "pass":
                    lines += ["", "```text", r["output"].strip().replace("`", "'"), "```", ""]
            statuses = {r["status"] for r in smoke.values()}
            if "fail" in statuses:
                verdict = "needs-changes"
            elif "unavailable" in statuses:
                verdict = "infra-error"
    if verdict == "needs-changes":
        lines += [
            "",
            "Fix the plugin (a new tag, or a new commit on the default branch) and edit the "
            "issue; the checks run again.",
        ]
    elif verdict == "infra-error":
        lines += ["", "The pipeline could not complete on its side; a maintainer re-runs it."]
    else:
        record = derived["record"]
        lines += [
            "",
            "The format holds; the review of relevance, and that it is not a listed plugin "
            "resubmitted, follows on this issue.",
            "",
            f"{CANDIDATE_MARK}{candidate_block(record)} -->",
        ]
    return "\n".join(lines) + "\n", verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="render the intake comment and print its verdict")
    parser.add_argument("--candidate", required=True, help="intake.py --json output")
    parser.add_argument("--validation", default=None, help="validate.py --json output")
    parser.add_argument("--derived", default=None, help="derive.py --out file")
    parser.add_argument(
        "--smoke",
        default=None,
        help="what the job that installs says: smoke.py --json output, and of which sha",
    )
    parser.add_argument("--root", default=".", help="the repository root, for its store")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    intake = _read_json(args.candidate)
    if intake is None:
        print("infra-error")
        Path(args.out).write_text(
            f"{MARK}\n## Intake\n\nThe form could not be parsed.\n", encoding="utf-8"
        )
        return 0
    validation = _read_json(args.validation)
    derived = _read_json(args.derived)
    smoke = None
    if args.smoke and validation and not validation["errors"]:
        answer = hosts.said(Path(args.smoke))
        smoke = hosts.heard(answer, validation["sha"], validation["manifest"])
    records = store.load_store(Path(args.root))
    body, verdict = render(
        intake["candidate"], intake["errors"], validation, derived, smoke, records
    )
    Path(args.out).write_text(body, encoding="utf-8")
    print(verdict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
