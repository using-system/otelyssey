# observability

Opinionated guidance for clear and operationally useful OpenTelemetry instrumentation.

- Repository: [BastiDood/skills](https://github.com/BastiDood/skills), the plugin at `plugins/observability` in it
- Categories: `instrumentation`
- Version: 0.3.0 (`main`, commit `a7a73ba33594`), 0.2.3 on Codex
- Author: [Basti Ortiz](https://bastidood.dev/)
- License: MPL-2.0
- Skills: `otel-best-practices`
- Keywords: `opentelemetry`, `instrumentation`, `tracing`, `metrics`, `logging`
- Homepage: <https://github.com/BastiDood/skills#observability>
- Stars 16, forks 0, watchers 0 (refreshed 2026-12-03T02:26:30Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install observability@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install observability@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add observability@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install observability --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install observability@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install BastiDood/skills/plugins/observability --ref a7a73ba335947e9318fe34a736bafd49f2eb3243
hermes plugins enable observability
```

OpenClaw:

```text
git clone https://github.com/BastiDood/skills && git -C skills checkout a7a73ba335947e9318fe34a736bafd49f2eb3243
openclaw plugins install ./skills/plugins/observability --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/BastiDood/skills && git -C skills checkout a7a73ba335947e9318fe34a736bafd49f2eb3243
mkdir -p ~/.vibe/plugins/observability && cp -r ./skills/plugins/observability/. ~/.vibe/plugins/observability
```

OpenCode:

```text
git clone https://github.com/BastiDood/skills ~/.opencode-plugins/observability && git -C ~/.opencode-plugins/observability checkout a7a73ba335947e9318fe34a736bafd49f2eb3243
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/observability/plugins/observability/skills"
    ]
  }
}
```
