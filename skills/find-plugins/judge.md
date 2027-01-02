# Judge

The rules of [SKILL.md](SKILL.md) hold here. `B` is the batch's number. What its candidates share (the vendor registry,
the trees) goes in `$W/cB-0`.

First, clone nothing: read the manifest's description and the skills' names, and rule `no` on what cannot be relevant.

```bash
gh api 'repos/OWNER/REPO/git/trees/HEAD?recursive=1' --jq '.tree[].path|select(startswith("PATH/") and endswith("/SKILL.md"))'
```

Then run the intake's own steps on the others, one directory `C` a candidate (batch 1: `$W/c1-1`...). At the repository's
root, `PATH/` is left out.

```bash
C="$W/c1-1"; rm -rf "${C:?}"; mkdir -p "$C"
repo=$(gh api 'repos/OWNER/REPO' --jq .full_name) && printf '### plugin.json URL\n\nhttps://github.com/%s/blob/HEAD/%s\n' "$repo" 'PATH/plugin.json' > "$C/body.md"
python3 -m scripts.intake --body-file "$C/body.md" --issue 1 --json > "$C/candidate.json" && {
  python3 -m scripts.validate --repository "$(jq -r .candidate.repository "$C/candidate.json")" --ref "$(jq -r .candidate.sha "$C/candidate.json")" --path "$(jq -r .candidate.path "$C/candidate.json")" --workdir "$C/plugin" --json > "$C/validation.json"; ok=$?
  find "$C/plugin/checkout" -type l -delete
  [ "$ok" -eq 0 ] && { GH_TOKEN=$(gh auth token) python3 -m scripts.derive --candidate "$C/candidate.json" --validation "$C/validation.json" --out "$C/derived.json"; echo "derive: $?"; jq -c '.record|{version,license,skills,mcp:(.mcp|length),hooks}' "$C/derived.json"; python3 -m scripts.compare --submission "$C/derived.json" "$C/validation.json"; }
  [ "$ok" -eq 0 ] && test -e ".store/$(jq -r .manifest.name "$C/validation.json").json" && echo 'name already listed'
}
jq -r '.errors[]?' "$C"/*.json
```

- It passes when it prints `derive: 0`, the record's line and the comparison with the store, nothing else. The last one
  names the listed plugins close to this one: compare them, as **Resubmission** says. The first request gives the
  repository's present name: GitHub still answers to the old one, and the record would keep it.
- Each step exits 1 with its `errors`; what is printed after them counts for nothing.
- `derive` lets two things pass, to rule on from the record's line. `skills` false and `mcp` 0: nothing is in the plugin,
  rule `no`, or look for it at the repository's root. A licence `UNLICENSED` or proprietary is no licence: `recheck`.
- `derive: 2`, no `body.md`, or an error that starts with `repository:` or `GitHub repository: cannot be read`: the network
  or the quota, or a repository that is gone. Run it again after a minute, twice at most, then it is `not-judged`. But if
  `git ls-remote 'https://github.com/OWNER/REPO'` answers with ids of 64 characters, it is a SHA-256 repository,
  which the pipeline does not support: `no`.
- The intake judges the latest release, whose version can differ from the manifest of the default branch that the search
  saw. For a `recheck`, look at both: what is corrected but not released stays a `recheck`.

Then apply **Relevance**, **Resubmission** and, when `hooks` names a file, **Hooks** of `.github/workflows/review.md` as
written, to the plugin's directory in `$C/plugin/checkout`: `plugin.json`, `skills/*/SKILL.md`, `mcp.json`, a skill's
annex files if needed. What only the repository's README says does not count, except on who runs a server. For a backend
that the vendor registry does not list, the plugin's files or the vendor's own documentation must show that it ingests
OpenTelemetry: write the page's address and the passage in `$C/answer.md`, since the review asks for exactly that, and
name the page in the verdict. Without such a proof, rule `no`.

- **Submit** when the steps pass and the plugin is relevant: note the file that proves it. Serving the same need as a
  listed plugin is no obstacle. In any other doubt on the relevance, submit: the
  review rules.
- **Do not submit**, and journal why: a format error, no licence, a generalist with one OpenTelemetry skill among
  many, a proprietary ingestion only, a cost tool, a name a listed plugin already has, a connector from the
  catalogue of a third party, as **Relevance** describes it: the whole catalogue goes in the journal's collections.
- **Retired**: `no`. Before `submit`, `gh api 'repos/OWNER/REPO' --jq .archived` is `false` and the repository's README
  announces no end of the plugin.
- **Skip** a mirror, an aggregator, a fork whose skills have not diverged: judge the original.
- **One plugin, one record.** One name at two paths, a variant per host: submit the variant with the most of its
  components, at the most portable path; the other goes in the report. Several addresses: judge the one its vendor tells
  users to install from, which is no mirror even when it is generated from another repository. If it fails on the format
  and another address of the same vendor, as current, passes, judge that one. Never take an older copy, nor another address
  for a plugin refused for its hooks: that would get round the refusal.
- **A listed plugin that moved** needs its withdrawal first, in an issue the main agent opens. The proof comes from the
  listed repository, and the verdict names it: `gh api 'repos/OLD_OWNER/OLD_REPO' --jq .full_name` answers the new name, or
  a file on its default branch says the plugin moved there. What the new repository says proves nothing: without that
  proof, `no`, its name is listed.
- **A withdrawn plugin** is judged as a new one if the cause that `git log --diff-filter=D -- .store/NAME.json` names is
  gone, else `recheck`.

Write one line a plugin in `$W/verdict-B.tsv`, seven columns separated by a tab, none empty (`-`): the verdict
(`submit`, `no`, `recheck`, `not-judged`), the name, the repository, the path (`.` for the root), the version, the
directory (`c1-1`), the reason in a short neutral fact. `recheck` is for what its author or the marketplace can unblock.
