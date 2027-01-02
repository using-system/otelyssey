# last9

Investigate production telemetry and manage Last9 observability resources.

- Repository: [last9/last9-mcp-server](https://github.com/last9/last9-mcp-server), the plugin at `plugins/openai` in it
- Categories: `backend`, `instrumentation`
- Version: 0.1.0 (`v0.29.0`, commit `f063a779b7a6`)
- Author: Last9
- License: Apache-2.0
- Skills: `analyze-slow-queries`, `coding-agent-otel`, `diagnose-error-rate`, `exception-root-cause-investigation`, `go-agent-install`, `investigate-latency-spike`, `last9-api`, `last9-cloudwatch`, `last9-docs`, `last9-emit-telemetry`, and 5 more
- MCP setup: access to `app.last9.io`, which may ask you to sign in
- Keywords: none
- Homepage: <https://last9.io/mcp>
- Stars 64, forks 15, watchers 3 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install last9@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install last9@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add last9@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install last9 --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install last9@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install last9/last9-mcp-server/plugins/openai --ref f063a779b7a6e0227e1b2906be3eea4b4b402c56
hermes plugins enable last9
```

OpenClaw:

```text
git clone https://github.com/last9/last9-mcp-server && git -C last9-mcp-server checkout f063a779b7a6e0227e1b2906be3eea4b4b402c56
openclaw plugins install ./last9-mcp-server/plugins/openai --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/last9/last9-mcp-server && git -C last9-mcp-server checkout f063a779b7a6e0227e1b2906be3eea4b4b402c56
mkdir -p ~/.vibe/plugins/last9 && cp -r ./last9-mcp-server/plugins/openai/. ~/.vibe/plugins/last9
```

OpenCode:

```text
git clone https://github.com/last9/last9-mcp-server ~/.opencode-plugins/last9 && git -C ~/.opencode-plugins/last9 checkout f063a779b7a6e0227e1b2906be3eea4b4b402c56
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/last9/plugins/openai/skills"
    ]
  },
  "mcp": {
    "last9": {
      "type": "remote",
      "url": "https://app.last9.io/api/mcp?ref=openai&toolsets=investigate"
    }
  }
}
```
