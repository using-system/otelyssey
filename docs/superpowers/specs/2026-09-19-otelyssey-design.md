# otelyssey - a self-run marketplace of OpenTelemetry agent plugins

Date: 2026-09-19. Status: in production, kept in step with the pipeline.

## Purpose

A marketplace of agent plugins whose subject is OpenTelemetry, in the
[Agent Plugins](https://agent-plugins.org/) format (`plugin.json` at
schema 1.0.0 or 1.1.0), readable by Claude Code and GitHub Copilot CLI today
(Copilot CLI and VS Code look for `marketplace.json` at the repository
root first, Claude Code reads `.claude-plugin/marketplace.json`: the
generator writes the same entries at both places, Claude Code's sources
and MCP servers apart), Codex CLI
(`.agents/plugins/marketplace.json`, the same generator, with the
git-backed sources Codex accepts), Grok Build
(`.grok-plugin/marketplace.json`, the shape of Codex's: it reads that
place only, verified on 1.0.34), APM (`apm marketplace add`, the
Claude Code schema, an Agent Plugins package for its `copilot` target),
Kiro (a plugin at its repository's root, imported by url), Hermes Agent
(`hermes plugins install owner/repo[/path] --ref <sha>`; `--ref` and
the pack command are in Hermes's releases since v2026.8.13 (0.20.1),
not in the PyPI package, still 0.19.0; the `owner/repo/path` shorthand
is in both), OpenClaw (a clone at the commit, its directory installed
with `openclaw plugins install ./<dir>[/<path>] --force
--accept-capabilities`: the `git:` route wants a native OpenClaw
package, "missing package.json" on an Agent Plugins bundle, and its
marketplace route installs the root of a `url` entry, the `path`
dropped; verified 2026-09-21 on 2026.9.5), Mistral Vibe (a
directory under `~/.vibe/plugins/`, copied from a clone at the commit)
and OpenCode (no marketplace, and `opencode plugin` installs npm
modules only: a clone at the commit under `~/.opencode-plugins/<name>`,
and an `opencode.json` block naming its skills directory in
`skills.paths` and its MCP servers in `mcp`, OpenCode's shape; its
agents, commands and hooks are not read; verified 2026-09-26 on
1.18.31) through the install lines on each plugin's page.

The existing marketplaces are curated by hand and age. This one is run
by the repository: a contributor submits a plugin **once**, through
an issue; deterministic workflows validate its format and install it;
an agentic workflow judges its relevance and its novelty, talks with
the contributor on the issue, and admits it; a nightly workflow keeps
every admitted plugin at its latest release and refreshes its
repository statistics; every listing artifact is generated from one
store.

## Decisions taken with the maintainer

- **Admission is the agent's.** The agentic workflow admits or rejects
  on its own once the deterministic gates are green; a listed
  plugin can still be withdrawn (deleting its store record through a
  pull request removes it).
- **Engine: GitHub Copilot** for every agentic workflow (gh-aw's
  default engine, billed in premium requests, no engine secret to
  hold). One secret exists anyway: the private key of the GitHub App
  that chains the workflows (see the guard rails), because GitHub
  emits no workflow event for what the repository's own `GITHUB_TOKEN`
  does.
- **Scope: OpenTelemetry, directly or through a backend that ingests
  it.** A plugin is admissible when its main subject is instrumentation,
  the Collector, the semantic conventions, or the operation of an
  observability backend that ingests OpenTelemetry telemetry, over OTLP
  or through a Collector exporter. A backend plugin need not name
  OpenTelemetry: the backend's compatibility, from the plugin's text or
  OpenTelemetry's vendor registry, is the criterion, and the
  rule names no vendor. A plugin whose subject is neither is rejected,
  with the reason. So is a plugin without a skill that only declares
  remote servers for a backend its author does not make: a criterion of
  content, not a protection against a malicious author (#209).
- **Releases are followed automatically.** The nightly workflow reads
  each admitted plugin's latest release (a tag, or a new version on the
  default branch when there is no tag or the latest one lacks the
  plugin), replays the format and install validation on it, and re-pins
  the marketplace only when it
  passes; a failure opens an issue for the contributor. The
  contributor never re-submits for a new version.
- **Two layers, one owner each.** What the format fixes is
  deterministic Python with no dependency: parsing the submission,
  validating `plugin.json`, installing the plugin on the runner,
  reading statistics, generating the artifacts. What takes a judgment
  is an agentic workflow: relevance, duplicates, the conversation, the
  admission.

## Repository layout

```text
.store/<plugin>.json                 one record per admitted plugin - the only source of truth
marketplace.json                     generated: the marketplace Copilot CLI reads first
.claude-plugin/marketplace.json      generated: the same entries, sources and MCP servers apart, the one Claude Code reads
.agents/plugins/marketplace.json     generated: Codex's catalog, url and git-subdir sources at the sha
.grok-plugin/marketplace.json        generated: the same shape, the one Grok Build reads
hermes-pack.yaml                     generated: Hermes Agent's pack, every plugin pinned at its sha
marketplace/<plugin>/README.md       generated: the plugin's page
README.md                            intro, then the generated plugin list
scripts/                             the deterministic layer, Python 3.11+, standard library only
tests/                               pytest on recorded fixtures
skills/<skill>/SKILL.md              instructions for the maintainer's agents, listed in AGENTS.md
.github/ISSUE_TEMPLATE/submit-plugin.yml
.github/workflows/intake.yml         deterministic gates on the submission issue
.github/workflows/review.md          gh-aw: judgment, conversation, the ruling
.github/workflows/admission.yml      writes the record, opens and merges the admission pull request, rebuilds, closes the issue
.github/workflows/nightly.yml        statistics, releases, rebuild
.github/workflows/duplicates.md      gh-aw, weekly audit of the store
.github/workflows/ci.yml             lint and tests of the scripts, checks of the store, the artifacts and the compiled workflows
```

`skills/` is not part of the pipeline: no workflow reads it. A run of
`find-plugins` has a report issue and updates its `journal.md` (#198).

### The store record

`.store/<name>.json`, `<name>` the plugin's `plugin.json` name:

| field | content |
| --- | --- |
| `name` | the `plugin.json` name (the Agent Plugins pattern) |
| `description` | `plugin.json`'s, else the repository's description; neither is a `needs-changes` |
| `categories` | a non-empty ordered list of distinct values among instrumentation, collector, backend, observability, the principal first, ruled by the review from the plugin's content (every category a named skill justifies) |
| `repository` | `owner/repo`, public GitHub |
| `path` | the plugin's directory inside the repository, empty at the root; plain characters only, letters, digits and `. _ @ + -` between slashes, as in `ref` and `version` |
| `ref` | the release tag admitted or last followed, or the default branch when there is no tag or the latest one lacks the plugin |
| `sha` | the 40-hex commit `ref` resolved to when admitted or last followed |
| `version` | `plugin.json`'s version at that sha |
| `codex` | optional, present when Codex does not read the schema of that release (1.1.0, openai/codex#68670): the `ref`, `sha` and `version` of the last release it reads, or null when the store never had one |
| `author`, `license`, `homepage`, `keywords` | from `plugin.json` at that sha, the repository's metadata filling the gaps (its owner, its license, its homepage, its topics for a plugin at the root); a license from neither is a `needs-changes`, an author from neither too; keywords may be empty |
| `skills` | whether the plugin has a skill (`skills/<x>/SKILL.md`) at that sha |
| `skill_list` | optional: absent until the pipeline read the skills of that release, empty when it has none; else, for each one, its `name`, its `description` and, when its frontmatter has one, its `compatibility` (see Skills) |
| `mcp` | the servers of the plugin's `mcp.json` at that sha, the keys of the Agent Plugins MCP schema only; no backtick, no control character, no `{env:` or `{file:` (OpenCode would substitute them) in any value; empty without `mcp.json` |
| `hooks` | optional: absent until the pipeline looked for hooks in that release, null when none was found; else `locations` (the files that declare them) and `events` (see Hooks) |
| `submitted_in` | the issue number |
| `admitted_at` | UTC date |
| `stats` | `stars`, `forks`, `watchers`, `refreshed_at` |

The plugin formats bound none of these texts, the store does (#307), well
above what the listed plugins use, so that one plugin cannot fill the
pages and the catalogs: `description` 1000 characters, `license` and the
author's name 100, `homepage` and the author's url 500, the author's email
254, 50 `keywords` of 64. `derive.py` keeps to them: it cuts a
text at a word and leaves out a link, an address or a keyword that is too
long, so none holds a submission or a release back. What cannot be cut
without changing what is installed is refused: a `version` over 100
characters, `mcp` over 20,000 as JSON.

The record is written by the pipeline only: the admission pull request
creates it, the nightly workflow updates `ref`, `sha`, `version`,
`codex`, the fields derived from the plugin, and `stats`. It is edited
by hand only to withdraw a plugin (delete the file).

### Skills

`skills` says whether the plugin has one; `skill_list` says which, for the
plugin's page and whoever reads the store (#303). `scripts/skills.py`
reads the frontmatter of each `skills/<x>/SKILL.md` as text:

- `name` is the directory `<x>`, which the Agent Skills format wants to
  be the skill's name: 64 characters at most, no backtick, none twice;
- `description` is cut to 300 characters, at a word; empty when there is
  none;
- `compatibility`, what the skill needs on the machine, is there only when
  the frontmatter has one: 500 characters at most, the format's maximum.

It is the plugin's text: one line of printable characters each, 100
skills at most, escaped by whoever shows it, never an instruction. A link
is followed inside the repository's checkout only. What cannot be read is
empty, never an error: a submission does not fail on it.

It is not in the intake's comment, whose size GitHub limits and which the
review reads: the admission reads it from the checkout it validates, or,
when that fails, the nightly does. The agentic workflows see it in the
records they open.

### Hooks

A hook is a command a host runs by itself during a session, without the
user asking. The policy (#190): a plugin with hooks is accepted when they
are shown, reviewed, and reviewed again when they change. The review
agent rules on them, no human does (#221).

The record says where a plugin's hooks are and when they run, not what
they launch: following that in a script is never complete, and a record
that seemed to would mislead. So a ruling covers one sha, and every new
release with hooks waits for its own.

`scripts/hooks.py` reads, as text:

- a file of the hosts, which counts by being there: a hook file at the
  plugin's root, in `hooks/`, in `.apm/hooks/` or in a reverse-domain
  directory (`com.github.copilot/`, `ai.mistral.vibe/`); OpenClaw's
  `hooks/<name>/HOOK.md`; and what a host starts by itself under another
  name: the monitors, the language servers, Copilot CLI's `extensions/`,
  Claude Code's `settings.json`, another host's own plugin format
  (`openclaw.plugin.json`, `plugin.yaml`, `apm.yml`);
- a manifest (`plugin.json`, each host's, `package.json`) with the key of
  one of them and a value;
- a text file, wherever it is, with `hooks` in its frontmatter.

The MCP servers are not hooks: they have their own field.

- In doubt a file counts: above 256 KB, a letter written as an escape, a
  spelling of YAML that can hide the key, a Git LFS pointer, UTF-16, a
  submodule. It is a location, with no event when none was read, and the
  page then says "May run".
- A link is read as a host would read it, under its own name: a skill
  shared from the repository's own `skills/` is a skill of the plugin. It
  counts unread when it stands for a directory where a host looks for
  hooks (`hooks/`), and when it cannot be followed: out of the
  repository, to nothing, or behind another link.
- The plugin's author controls these files: nothing outside the
  repository's checkout is opened.
- More than 100 locations or events, or a path a page cannot carry, is an
  error, a `needs-changes`. So is, for a plugin with hooks, a file whose
  `.gitattributes` makes git install another text than the one the review
  reads (an encoding, `ident`, `eol=crlf` except for a Windows file): the
  plugin's files, or the whole repository's when a link of the plugin
  leads out of it. So is a `.gitattributes` in another case, which only
  some systems read.

### Generated artifacts

`scripts/build.py` reads `.store/` and writes, deterministically and
idempotently:

- `.agents/plugins/marketplace.json`, Codex's catalog: one entry per
  record with `source: {"source": "url" | "git-subdir", "url":
  https://github.com/<repository>.git, "path": ./<path> when set,
  "ref", "sha"}`, the default policy, the principal category's title, and
  `description`, `version`, `keywords`, `author`, `homepage` as the
  manifest fields Codex lists before the install; `ref`, `sha` and
  `version` are the record's `codex` ones when it has them, and a
  record whose `codex` is null has no entry (#185);
- `.grok-plugin/marketplace.json`, the same shape, every record at its
  current release: Grok Build reads that place only, and only the `url` and `git-subdir` sources (a copy
  of the Claude Code manifest lists nothing, verified on 1.0.34);
- `hermes-pack.yaml`, Hermes Agent's plugin pack (`hermes plugins pack
  install <url>` installs every entry after a review screen): one entry
  per record with `repo: <repository>`, `subdir: "<path>"` when set
  (double-quoted: a JSON string is a YAML one),
  `ref: "<sha>"` (a tag or a branch is refused; quoted, a sha of decimal
  digits reading as an int); not written for an empty
  store, which Hermes refuses;
- `marketplace.json` and `.claude-plugin/marketplace.json`, the same
  entries, Claude Code's sources and MCP servers apart: `name: otelyssey`, `owner: {"name": "using-system", "url":
  ...}`, one entry per record with
  `source: {"source": "url", "url": https://github.com/<repository>.git,
  "path": <path> when set, "ref": <ref>, "sha": <sha>}` (cloned
  over https, the sha checked out; a `github` source Claude Code clones
  over ssh, which fails without a GitHub key; verified 2026-09-21 under
  an isolated HOME without a key: a wrong sha fails on Claude Code and
  Copilot CLI, a wrong ref with the right sha installs on Claude Code
  and fails on Copilot, which fetches the ref too). In
  `.claude-plugin/marketplace.json` the source of a plugin in a
  subdirectory is `git-subdir`, the same fields: Claude Code ignores
  `path` on a `url` source and installs the repository's root, with no
  skill (#192, on 2.1.278 and 2.1.358). Copilot CLI rejects that form;
  it reads the root catalog, as VS Code and APM do. The same file
  carries each record's MCP servers as `mcpServers`, with
  `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}`: Claude Code does
  not read `mcp.json` (#194). It ignores them for a plugin with a
  `.claude-plugin/plugin.json`, which keeps its own; without that
  manifest, a `.mcp.json` is merged with them, and they win on the same
  name (`arize-phoenix`; on 2.1.278 and 2.1.358). The smoke keeps a
  local source and never clones; `scripts/loads.py`, in CI, installs one
  such plugin from the generated catalog on Claude Code and counts its
  skills and servers
  (as `claude plugin details` lists them, which includes servers it
  ignores),
  `strict: true` (Claude Code's default, the plugin's `plugin.json` is
  the authority; declared for the scanners that want it explicit, and
  installed by hand on 2026-09-23 with no change on Claude Code 2.1.280 and
  Copilot CLI 1.0.88; declared at the catalog's root as well, where the
  HOL plugin scanner reads it and Claude Code ignores it with a
  `claude plugin validate` warning),
  `description`, `version`, `category` (the principal), `keywords`, `license`,
  `author`, `homepage`;
- `marketplace/<name>/README.md`: the plugin's page: description, one
  sentence when it has hooks (when they run, and a link to at most three
  hook files at the pinned commit; an event's name only picks a moment,
  and is never printed), repository link, categories, version and tag,
  author, license, the names of its skills (ten at most), what its MCP
  servers need when it has one (a program, a remote host or an
  address to set, and the environment variables the user may have to
  set: only what the record knows, and of the plugin's text only a bare
  program name, a host and a variable's name, #255), keywords,
  statistics (unless they are all zero), the install lines for Claude Code, Copilot CLI, Codex CLI,
  Grok Build, APM, VS Code, Hermes Agent, OpenClaw,
  Mistral Vibe, OpenCode (when the plugin has a skill or an MCP server
  OpenCode reads: stdio a `local` command, streamable-http a `remote`
  url, sse left out; `./` and `${PLUGIN_ROOT}` resolved to the clone,
  `${NAME}` to `{env:NAME}`) and, for a plugin at its repository's
  root, Kiro;
- the README's plugin list, between two markers: one subsection per
  principal category holding plugins, headed by a pictogram and a
  one-line tagline; one entry per plugin (the repository owner's GitHub
  avatar, the plugin linked to its page, the author, the description,
  its other categories) and a line of four live shields.io badges below
  it, each its own color, anchored at `#` (GitHub links a bare image to
  itself, and drops an anchor without href): stars, version, last
  commit, license. The counts the store carries refresh the plugin's
  page, not the README, which changes only when a record does.

A run of `build.py` on a store that did not change produces no diff.

## The submission

`.github/ISSUE_TEMPLATE/submit-plugin.yml`, labels `submission`: one
field, the URL of the plugin's `plugin.json` on GitHub
(`https://github.com/<owner>/<repo>/blob/<ref>/<path>/plugin.json`, or
the `raw.githubusercontent.com` form). It gives the repository and the
path, nothing else: nothing typed into the form enters the store, the
pages or the catalogs, only the manifest and the repository's metadata,
validated. The URL's ref is ignored: the ref reviewed is
the repository's latest release (`X.Y.Z` or `vX.Y.Z`, the highest by
semver) carrying the plugin, else its default branch, resolved by the
intake, and the sha is derived from it; every other field is read from
`plugin.json` at that sha, the repository's metadata filling the gaps.
The categories are the review's. A branch whose name carries a slash
cannot be told from the path: the ref is one segment (or GitHub's
`refs/heads/<branch>` and `refs/tags/<tag>`), and a wrong split is a
`needs-changes` naming the missing directory.

## Admission

### intake (deterministic, on `issues: opened, edited, reopened` carrying `submission`)

1. `scripts/intake.py` parses the issue body's one field, the manifest
   URL, into the repository and the path, and names a malformed URL;
   on a clean one it resolves the repository's latest release tag
   (`git ls-remote --tags`, semver-sorted) carrying the plugin, else
   its default branch, and its sha into the candidate, and names an
   unreadable repository as an error.
2. `scripts/validate.py` resolves the ref to a sha, clones the
   repository at that sha (shallow, no credentials, LFS files left as
   pointers, refused above 1 GB or 100,000 entries, #225), checks that
   `<path>/plugin.json` exists and validates against the Agent Plugins
   schema it declares, 1.0.0 or 1.1.0 (#185), and
   that it carries a `name` and a `version` (the record's, read from
   `plugin.json`). A `skills/<x>/`
   without `SKILL.md` (not a skill; a client skips it, #63) and the
   directories the format does not define (`agents/`, `commands/`,
   `hooks/`, a `.claude-plugin/` carried next to `plugin.json`) are
   reported as notes, never as errors: real plugins ship them; a plain
   file next to `plugin.json` is never noted (a plugin at its
   repository's root sits next to all of the repository's files, #31).
   A `plugin.json`
   missing at the root is an error, named as the legacy layout when
   `.claude-plugin/plugin.json` exists. Either file is an error when it
   is not JSON, a symbolic link or larger than 64 KB, and so are an
   `mcp.json` whose servers are not of the Agent Plugins MCP schema's
   shape, two paths of the plugin that differ only by case or by the
   encoding of an accent (some systems open both as one file) and hooks
   that cannot be shown (see Hooks): a `needs-changes` (at the nightly, a
   release that stays on the previous one). `scripts/servers.py` reads the servers a host
   loads from another file (`.mcp.json`, the `mcpServers` of a host's
   manifest): the comment names each one that is not in `mcp.json`, and
   its file, for the review to rule on what the hosts install (#215);
   a Copilot agent's or a skill's file that may declare one is named
   alone. A difference is not an error; a file that cannot be read, or
   shown under its exact path, is. The record keeps the servers of
   `mcp.json`.
3. `scripts/derive.py` builds the record: the manifest first
   (`name`, `version`, `description`, `license`, `homepage`, `author`,
   `keywords`), the repository's GitHub metadata next (its description,
   `license.spdx_id`, homepage, owner as the author, topics as the
   keywords of a plugin at the root), through the REST API with the
   job's read-only token; a description,
   a license or an author from neither is an error the contributor
   fixes in `plugin.json`, a `needs-changes`. The comment says which
   fields the repository filled. `skills`, `mcp` and `hooks` come from
   the validation; `skill_list` is read at the admission (see Skills). When
   these rules change, `scripts/resync.py` reads the derived fields of the
   admitted records again, each at its sha, the same way: the nightly run
   by hand with its `resync` input.
4. `scripts/smoke.py` writes a temporary marketplace holding a copy
   of the checked-out plugin (a relative source: no second clone, no
   network in the smoke) and installs the plugin with Copilot CLI (`copilot plugin
   marketplace add`, `copilot plugin install`), with Claude Code's
   headless plugin install, with Codex CLI (`codex plugin
   marketplace add`, `codex plugin add`, reading the marketplace's
   `.agents/plugins/marketplace.json` with a local source) and with
   Grok Build (`grok plugin marketplace add`, `grok plugin install
   <name> --trust`, reading `.grok-plugin/marketplace.json` with a
   local source), each under an isolated HOME (and CODEX_HOME); the
   install must exit 0 and list it as installed. Codex is skipped for a
   schema it does not read (1.1.0), a plugin its catalog then gives at
   an earlier release or not at all. No plugin code is executed
   beyond the host's install. This step has a job of its own (see Errors
   and guard rails, #274): when it gives no answer for this commit, the
   comment says the install was not run, `infra-error`.
5. The workflow comments one result on the issue: each check with pass
   or the exact reason, and sets `format-ok` or `needs-changes`. A
   re-edit re-runs it (concurrency per issue, cancel in progress).
6. On `format-ok` the derived record is attached to the issue as a
   hidden comment block (`<!-- otelyssey-candidate ... -->`), the input
   of the admission workflow, which reads it through the REST API. The
   agent can see it and never rules on it: the comment also states in
   backticks what the review rules on - name, version, repository,
   path, ref, full sha - and the agent never re-derives what the gates
   established.

The comment's `**Store**` line says which listed plugins are close to the
submission (#318). `scripts/compare.py` compares it with every record: a
prompt that asks an agent to read the whole store does not guarantee that
it does. The reasons, each to compare the
two and none a proof:

- the same repository and path;
- a skill described in nearly the same words (half of them in common; two
  listed plugins share 34 % at most), or the plugin itself;
- several skill names in common, half of the smaller plugin's at least:
  one alone is a common word;
- the same MCP server: the address, or the package, image or program it
  starts, whatever its version and its options. An address each user sets
  names none, and a server declared outside `mcp.json` is not compared;
- the same name, or nearly.

It prints no text of a plugin, only the records' names and numbers. A
record whose skills are not in the store yet is named too, and the line
says how many of the submission's skills have no description to compare.
It does not say how many records there are: the comment would change with
every admission, and a ruling older than the comment is refused.

A review can come days after the intake. So `admission.yml` compares once
more, with the store of that moment: a close record the comment does not
name stops the admission and starts the checks again, like a ruling on
another record.

### review (gh-aw, engine copilot, on `format-ok` labelled)

Inputs: the intake comment's facts (name, version, repository, path,
ref, sha), the plugin at the sha (`plugin.json`, the README, every
`SKILL.md`, `mcp.json` when it exists, the other files the comment
names for their servers, and a skill's annex files when
the manifest, the README, the `SKILL.md` files and `mcp.json` leave
the relevance unsettled: Markdown and JSON under the skill's directory
only, at most twenty files, two hundred lines and 64 KB each), the
records the `**Store**` line names, the open and closed submission
issues, and the vendor registry,
`data/ecosystem/vendors.yaml` of `open-telemetry/opentelemetry.io`, read
through the GitHub tools by its path (its page on opentelemetry.io now
redirects to a site that lists no vendor, #212). The agent:

- rules on **relevance** to OpenTelemetry in the broad sense, from the
  plugin's own description, skills, `mcp.json` and README, and states the
  evidence;
- rules on **resubmission**, on the records the intake found close and on
  a listed plugin the submission itself names as its source. The same
  plugin under another name has the same repository and path, the same
  skills' content at any version or, when neither side has a skill, the same
  `mcp.json` servers; two plugins of one repository, each at its own
  path, are compared on their content (#183); scope is not a
  criterion, two distinct plugins that serve the same need are both
  listed;
- **converses** on the issue through safe outputs (`add-comment`,
  `add-labels` / `remove-labels`, bounded): what is missing, what
  would make the plugin admissible, an answer to the contributor's
  replies (the workflow also triggers on `issue_comment` from the
  submitter while `format-ok` holds);
- **rules the categories**, one or several of the store's four, from
  the plugin's content, every one a named skill justifies, the
  principal first;
- **rules on the hooks**, when the intake found any: it reads the files
  that declare them and every script they launch, at the sha, as text.
  Refused: a program or code downloaded and run, checked or not, since
  nobody can read what it does and the user did not choose to install it
  (the plugin's own vendor's command line, installed by the user, may be
  launched); code the review cannot read at that sha; prompts, code or
  tool outputs sent elsewhere without the plugin saying so; permissions
  approved beyond the plugin's own; anything hidden. Documented telemetry
  with a way to turn it off is accepted;
- **admits** by commenting the rulings with their evidence and
  labelling `admissible`; or **rejects** with `rejected` and the
  reason, closing the issue. The agent writes no file and opens no
  pull request: the agents rule, the scripts write (settled by the
  first run, #5: a record would not cross the output sanitizer
  exactly).
  The categories are the one value it contributes to the record, on the
  ruling's first line, an enum the admission reads and bounds. A second
  line accepts the hooks at the sha.

The same workflow starts on the label `hooks-review`, on an issue the app
opened about a listed plugin (see Nightly): it then rules on the hooks
only, in one comment.

Bounds: `max-ai-credits` per run, one comment at most per run, a
read-only shell, network limited to gh-aw's defaults, GitHub,
agent-plugins.org and opentelemetry.io, the contributor's content
treated as untrusted (the agentic workflows read below gh-aw's
`approved` integrity on purpose, since a submission is external by
definition; no shell execution of plugin content).

### admission (deterministic, on `admissible` labelled)

`admission.yml` reads the intake comment through the REST API, writes
`.store/<name>.json` from its candidate block plus the ruling's
categories, `admitted_at` and the repository's counts from the GitHub API
(`scripts/admission.py`; zeros, which no page shows, when it does not
answer: that never stops an admission, nor does a `skill_list` that
cannot be read, #314),
refuses a record the review's latest ruling is not on (the ruling's
first line copies the name, the version, the repository, the path and
the sha the intake states, then gives the categories, so an issue edited
after the ruling is not admitted, and the label alone admits nothing; a
ruling whose run was created before the intake's comment last changed is
refused too; a refusal takes `admissible` and `format-ok` off and
reopens the issue, which starts the intake again, once, then waits for
an edit), refuses one with hooks without the line that accepts them at
its sha, checks the plugin still validates at the record's sha, pushes
`admission/<name>`, opens the pull request labelled `admission`
(`ci.yml` validates the record against the store schema), waits for
`ci`, squash-merges (a merge GitHub refuses is tried again for a minute),
runs `build.py`, commits the generated artifacts to `main`, and closes
the submission issue with `admitted` and a comment linking the plugin's
page. One workflow chains the whole admission explicitly: no workflow
listens to every pull request event to find the admission one.

## Nightly

`nightly.yml`, once a day:

1. `scripts/stats.py`: for each record, stars, forks and watchers from
   the GitHub API (the job's read-only token); when one moved, the
   counts and `refreshed_at` are written.
2. `scripts/releases.py`: for each record, the latest release tag of
   the repository (`git ls-remote --tags`, semver-sorted, the reading
   oddyssey-actions does) when it carries the plugin, else the head of
   the default branch; when the tag differs from `ref`, or the head has
   another version than the record, the format
   validation and the install on the hosts are replayed on it (the
   same scripts as intake; the install first, in a job of its own,
   `releases.py --smoke`, which this one reads, #274); on pass, `ref`,
   `sha` and `version` are updated and the derived fields read again
   from the new manifest, the repository's metadata filling the gaps
   as the intake does (a field neither gives keeps its value; an
   unreadable API lets the record's values stand in for the
   repository's, never holds a release back); on failure, an issue is
   opened for the contributor (not repeated while one is open for the
   same plugin and ref; closed by the nightly once it follows the
   plugin without error, #242; once closed, a new failure opens a new
   one, #184) and the record stays. Any error on one plugin, or more than
   five minutes spent on it, is that plugin's failure: the others are
   followed all the same, and nothing of it stays on disk (#225).
   A release with hooks is followed only once the review accepted it, at
   its commit. Until then it is `held`: the record stays, and an issue
   labelled `hooks-review`, one open at a time for a plugin, asks for the
   ruling. That issue is the only state: `scripts/hooks_review.py` reads
   the open ones and the app's rulings on them before the releases. A
   ruling is a comment's first line; one that gh-aw's threat detection
   flagged, or could not check, is none. An accepted commit is the one
   followed that night, the latest release the next. After the releases
   it replaces the issue of a plugin held on another commit, starts the
   review again on one left without a ruling, and closes the others,
   except the one of a refused version, which waits for the next version,
   and the one of an accepted release whose install was not run that
   night, which is followed the next.
   Rulings that cannot be read hold every release with hooks and touch no
   issue.
   A record without `skill_list` (its admission could not read it) or `hooks`
   (one from before it existed) then gets it, read at the
   commit it is on, under the same limit; when that fails, the log says why and the next night tries again.
3. `build.py`, then one commit by the workflow's bot on `main`,
   `chore(store): nightly refresh`, only when something changed. The
   checkout persists no credential: the plugins are cloned in the
   same job; the app's token is minted after the releases, and the push
   authenticates through `gh` once the plugin checkouts are
   gone; the admission, likewise, checks out with the token only after its `rm -rf work`.

`duplicates.md` (gh-aw, weekly): audits the store for the same plugin
listed twice, among the close pairs `scripts/compare.py` gives it before
it starts, on the review's definition (the same repository and
path, the same skills' content at any version or, when neither record
has a skill, the same `mcp.json` servers, a placeholder `url` the user
configures naming none), and opens one review issue with the
evidence, nothing else; pairs the owner ruled `keep both` or
`not duplicates` in a comment on a closed issue are not reported
again: the owner rules and closes, the next audits read the ruling.

## Errors and guard rails

- Every deterministic failure names the rule and the value: the
  contributor fixes the issue and the gates re-run.
- Actions pinned by commit SHA with the version in a comment;
  permissions minimal per job; the install smoke runs under an
  isolated HOME with no credential. In `intake.yml` and `nightly.yml` a
  job that installs on the hosts, `installs`, gets only what it uses: a
  read-only token, no secret, no cache. The job that writes reads the
  plugin again itself and takes the other's output as data
  (`smoke.heard`): our four hosts, the statuses we know, the same commit.
  It can hold a release back, never change a record; missing, garbled or
  too long, it reads as an install that was not run (#274).
  A GitHub App installed on this repository only (Contents, Issues and Pull requests read and write,
  Checks read, Metadata read) is the pipeline's identity, `otelyssey-bot[bot]`:
  `intake.yml`, `admission.yml` and `nightly.yml` mint a one-hour
  installation token (the first and the last once the plugin's own checks
  are done), the agentic workflows sign their safe outputs with it, and it labels the submission issue,
  merges the admission and pushes the bot commits as the `main`
  ruleset's bypass actor, the app `otelyssey-bot` (the maintainer's
  own pushes are refused): an event produced with `GITHUB_TOKEN` starts no
  workflow, so the chain intake → review → admission needs it. Its
  client id is the repository variable `OTELYSSEY_APP_CLIENT_ID`, its
  private key the one secret, `OTELYSSEY_APP_PRIVATE_KEY`, whose value
  is never written anywhere.
- gh-aw workflows are compiled to `.lock.yml` and committed with their
  `.md`; `gh aw compile` in `ci.yml` refuses a drift.
- A plugin's own code is never executed by the pipeline beyond the
  host's install; a `plugin.json` is data, never instructions.

## Tests

- `tests/`: pytest, one module per script, on recorded fixtures (issue
  bodies well-formed and malformed, `plugin.json` samples valid and
  invalid, GitHub API answers, `ls-remote` outputs); `build.py`
  end-to-end on a fixture store, asserting the artifacts it
  writes and idempotence.
- The store shipped empty. The first record, `oddyssey`
  (`using-system/oddyssey`, the Agent Plugins manifest it ships in
  `marketplace/oddyssey/`), was written by the pipeline itself on the
  first real submission, the end-to-end test of the whole
  chain; a fixture copy of it drives the unit tests.
- `ci.yml`: ruff at a pinned version, pytest, `store.py --check`, `build.py --check`
  (regenerate and diff), `loads.py` (one plugin in a subdirectory,
  installed on Claude Code), gh-aw compile check.

## Out of scope for the first version

Plugins hosted outside GitHub, private repositories, a website, a
rating or a comment system, any signing of plugins.
