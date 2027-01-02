# signoz

Official SigNoz plugin for MCP setup, docs, queries, dashboards, and alerts

Runs its own commands, at least at session start and before tool calls ([.grok-plugin/plugin.json](https://github.com/SigNoz/agent-skills/blob/b906e72a754c987167f3d5d2f0b1928617816c7e/plugins/signoz/.grok-plugin/plugin.json), [hooks/hooks.json](https://github.com/SigNoz/agent-skills/blob/b906e72a754c987167f3d5d2f0b1928617816c7e/plugins/signoz/hooks/hooks.json)).

- Repository: [SigNoz/agent-skills](https://github.com/SigNoz/agent-skills), the plugin at `plugins/signoz` in it
- Categories: `backend`
- Version: 2026.12.2800 (`main`, commit `b906e72a754c`)
- Author: [SigNoz](https://signoz.io)
- License: MIT
- Skills: `signoz-creating-alerts`, `signoz-creating-dashboards`, `signoz-explaining-alerts`, `signoz-explaining-dashboards`, `signoz-generating-queries`, `signoz-investigating-alerts`, `signoz-managing-views`, `signoz-mcp-setup`, `signoz-migrating-datadog-dashboards`, `signoz-migrating-datadog-instrumentation`, and 9 more
- MCP setup: the address to connect to, which you set
- Keywords: `signoz`, `opentelemetry`, `observability`, `mcp`, `clickhouse`, `tracing`, `logging`
- Homepage: <https://signoz.io>
- Stars 24, forks 16, watchers 2 (refreshed 2026-12-29T11:08:21Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install signoz@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install signoz@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add signoz@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install signoz --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install signoz@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install SigNoz/agent-skills/plugins/signoz --ref b906e72a754c987167f3d5d2f0b1928617816c7e
hermes plugins enable signoz
```

OpenClaw:

```text
git clone https://github.com/SigNoz/agent-skills && git -C agent-skills checkout b906e72a754c987167f3d5d2f0b1928617816c7e
openclaw plugins install ./agent-skills/plugins/signoz --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/SigNoz/agent-skills && git -C agent-skills checkout b906e72a754c987167f3d5d2f0b1928617816c7e
mkdir -p ~/.vibe/plugins/signoz && cp -r ./agent-skills/plugins/signoz/. ~/.vibe/plugins/signoz
```

OpenCode:

```text
git clone https://github.com/SigNoz/agent-skills ~/.opencode-plugins/signoz && git -C ~/.opencode-plugins/signoz checkout b906e72a754c987167f3d5d2f0b1928617816c7e
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/signoz/plugins/signoz/skills"
    ]
  },
  "mcp": {
    "signoz": {
      "type": "remote",
      "url": "https://not-setup/mcp"
    }
  }
}
```
