# struct-observability

Onboard a service to Struct, investigate alerts, add telemetry and monitor coverage after a PR merges, and review observability health.

- Repository: [struct-dot-ai/struct](https://github.com/struct-dot-ai/struct), the plugin at `docs/skill-bundles/struct-observability` in it
- Categories: `backend`, `instrumentation`
- Version: 0.3.2 (`main`, commit `1eec15b15f50`)
- Author: [struct-dot-ai](https://github.com/struct-dot-ai)
- License: MIT
- Skills: `struct-observability`
- Keywords: none
- Homepage: <https://struct.ai>
- Stars 25, forks 1, watchers 0 (refreshed 2027-01-02T18:19:02Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install struct-observability@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install struct-observability@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add struct-observability@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install struct-observability --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install struct-observability@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install struct-dot-ai/struct/docs/skill-bundles/struct-observability --ref 1eec15b15f50cd76a2266877d8877431872ca68d
hermes plugins enable struct-observability
```

OpenClaw:

```text
git clone https://github.com/struct-dot-ai/struct && git -C struct checkout 1eec15b15f50cd76a2266877d8877431872ca68d
openclaw plugins install ./struct/docs/skill-bundles/struct-observability --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/struct-dot-ai/struct && git -C struct checkout 1eec15b15f50cd76a2266877d8877431872ca68d
mkdir -p ~/.vibe/plugins/struct-observability && cp -r ./struct/docs/skill-bundles/struct-observability/. ~/.vibe/plugins/struct-observability
```

OpenCode:

```text
git clone https://github.com/struct-dot-ai/struct ~/.opencode-plugins/struct-observability && git -C ~/.opencode-plugins/struct-observability checkout 1eec15b15f50cd76a2266877d8877431872ca68d
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/struct-observability/docs/skill-bundles/struct-observability/skills"
    ]
  }
}
```
