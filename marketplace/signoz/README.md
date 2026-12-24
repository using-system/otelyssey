# signoz

Official SigNoz plugin for MCP setup, docs, queries, dashboards, and alerts

- Repository: [SigNoz/agent-skills](https://github.com/SigNoz/agent-skills), the plugin at `plugins/signoz` in it
- Categories: `backend`
- Version: 2026.12.2200 (`main`, commit `7483a8bdea07`)
- Author: [SigNoz](https://signoz.io)
- License: MIT
- Keywords: `signoz`, `opentelemetry`, `observability`, `mcp`, `clickhouse`, `tracing`, `logging`
- Homepage: <https://signoz.io>
- Stars 23, forks 16, watchers 2 (refreshed 2026-12-22T10:20:59Z)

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
hermes plugins install SigNoz/agent-skills/plugins/signoz --ref 7483a8bdea07bf589a5b2f31f84fa40ddc1f93f1
hermes plugins enable signoz
```

OpenClaw:

```text
git clone https://github.com/SigNoz/agent-skills && git -C agent-skills checkout 7483a8bdea07bf589a5b2f31f84fa40ddc1f93f1
openclaw plugins install ./agent-skills/plugins/signoz --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/SigNoz/agent-skills && git -C agent-skills checkout 7483a8bdea07bf589a5b2f31f84fa40ddc1f93f1
mkdir -p ~/.vibe/plugins/signoz && cp -r ./agent-skills/plugins/signoz/. ~/.vibe/plugins/signoz
```

OpenCode:

```text
git clone https://github.com/SigNoz/agent-skills ~/.opencode-plugins/signoz && git -C ~/.opencode-plugins/signoz checkout 7483a8bdea07bf589a5b2f31f84fa40ddc1f93f1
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
