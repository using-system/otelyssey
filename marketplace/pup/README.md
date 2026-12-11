# pup

Datadog API CLI with 49 command groups, 300+ subcommands. Skills and domain agents for monitoring, logs, APM, security, and infrastructure.

- Repository: [DataDog/pup](https://github.com/DataDog/pup), the plugin at the root of it
- Categories: `backend`
- Version: 3.2.2 (`v3.2.2`, commit `62d6dd40fad4`)
- Author: Datadog
- License: Apache-2.0
- Keywords: `datadog`, `monitoring`, `logs`, `apm`, `metrics`, `security`, `infrastructure`
- Homepage: <https://github.com/DataDog/pup#readme>
- Stars 1058, forks 143, watchers 4 (refreshed 2026-12-11T19:41:44Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install pup@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install pup@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add pup@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install pup --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install pup@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/DataDog/pup`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install DataDog/pup --ref 62d6dd40fad42e206a7eec1f91e901bf5e771757
hermes plugins enable pup
```

OpenClaw:

```text
git clone https://github.com/DataDog/pup && git -C pup checkout 62d6dd40fad42e206a7eec1f91e901bf5e771757
openclaw plugins install ./pup --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/DataDog/pup && git -C pup checkout 62d6dd40fad42e206a7eec1f91e901bf5e771757
mkdir -p ~/.vibe/plugins/pup && cp -r ./pup/. ~/.vibe/plugins/pup
```

OpenCode:

```text
git clone https://github.com/DataDog/pup ~/.opencode-plugins/pup && git -C ~/.opencode-plugins/pup checkout 62d6dd40fad42e206a7eec1f91e901bf5e771757
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/pup/skills"
    ]
  }
}
```
