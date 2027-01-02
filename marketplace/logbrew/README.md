# logbrew

Error tracking, logs, distributed traces, metrics, OpenTelemetry (OTLP), and product analytics your AI agent can read. Connects the hosted LogBrew MCP server and adds 4 skills to debug a production error, add error tracking to an app, read product analytics, and check a release.

- Repository: [LogBrewCo/observability](https://github.com/LogBrewCo/observability), the plugin at `plugins/logbrew` in it
- Categories: `backend`, `instrumentation`
- Version: 0.3.26 (`v0.3.26`, commit `f352b02e46c4`)
- Author: [LogBrew](https://logbrew.co)
- License: MIT
- Skills: `debug-production`, `instrument-app`, `product-analytics`, `verify-release`
- MCP setup: access to `logbrew.co`, which may ask you to sign in
- Keywords: `observability`, `error-tracking`, `logging`, `distributed-tracing`, `metrics`, `opentelemetry`, `product-analytics`, `debugging`, `mcp`, `ai-agents`
- Homepage: <https://logbrew.co>
- Stars 5, forks 1, watchers 2 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install logbrew@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install logbrew@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add logbrew@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install logbrew --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install logbrew@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install LogBrewCo/observability/plugins/logbrew --ref f352b02e46c4203157313d7d8b4c8147e14894f0
hermes plugins enable logbrew
```

OpenClaw:

```text
git clone https://github.com/LogBrewCo/observability && git -C observability checkout f352b02e46c4203157313d7d8b4c8147e14894f0
openclaw plugins install ./observability/plugins/logbrew --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/LogBrewCo/observability && git -C observability checkout f352b02e46c4203157313d7d8b4c8147e14894f0
mkdir -p ~/.vibe/plugins/logbrew && cp -r ./observability/plugins/logbrew/. ~/.vibe/plugins/logbrew
```

OpenCode:

```text
git clone https://github.com/LogBrewCo/observability ~/.opencode-plugins/logbrew && git -C ~/.opencode-plugins/logbrew checkout f352b02e46c4203157313d7d8b4c8147e14894f0
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/logbrew/plugins/logbrew/skills"
    ]
  },
  "mcp": {
    "logbrew": {
      "type": "remote",
      "url": "https://logbrew.co/mcp"
    }
  }
}
```
