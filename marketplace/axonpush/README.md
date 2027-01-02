# axonpush

See what your AI agents did and why they failed. Connects the axonpush MCP server to search traces, logs, errors and costs, and adds skills to set up tracing over OpenTelemetry, investigate failed runs, build dashboards and alerts, and check outcomes.

- Repository: [axonpush/skills](https://github.com/axonpush/skills), the plugin at the root of it
- Categories: `instrumentation`, `backend`
- Version: 0.0.13 (`v0.0.13`, commit `ec1aa8a57625`), not on Codex
- Author: [axonpush](https://axonpush.xyz)
- License: MIT
- Skills: `anthropic`, `axonpush-exports`, `axonpush-integrate`, `axonpush-investigate`, `axonpush-outcome-checks`, `axonpush-tailor-dashboard`, `console`, `crewai`, `custom`, `deepagents`, and 25 more
- MCP setup: access to `api.axonpush.xyz`, which may ask you to sign in
- Keywords: `axonpush`, `tracing`, `llm-observability`, `opentelemetry`, `otlp`, `ai-agents`, `exports`, `fine-tuning`, `outcome-checks`, `dashboards`, `alerts`, `mcp`, `langchain`, `langgraph`, `crewai`, `openai-agents`, `anthropic`, `vercel-ai`, `mastra`, `llamaindex`, `google-adk`, `semantic-kernel`, `go`, `sentry`, `logging`
- Homepage: <https://axonpush.xyz>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T15:38:57Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install axonpush@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install axonpush@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install axonpush --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install axonpush@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/axonpush/skills`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install axonpush/skills --ref ec1aa8a57625c5df0973fc68c5b6edf60b6cbcf5
hermes plugins enable axonpush
```

OpenClaw:

```text
git clone https://github.com/axonpush/skills && git -C skills checkout ec1aa8a57625c5df0973fc68c5b6edf60b6cbcf5
openclaw plugins install ./skills --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/axonpush/skills && git -C skills checkout ec1aa8a57625c5df0973fc68c5b6edf60b6cbcf5
mkdir -p ~/.vibe/plugins/axonpush && cp -r ./skills/. ~/.vibe/plugins/axonpush
```

OpenCode:

```text
git clone https://github.com/axonpush/skills ~/.opencode-plugins/axonpush && git -C ~/.opencode-plugins/axonpush checkout ec1aa8a57625c5df0973fc68c5b6edf60b6cbcf5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/axonpush/skills"
    ]
  },
  "mcp": {
    "axonpush": {
      "type": "remote",
      "url": "https://api.axonpush.xyz/mcp"
    }
  }
}
```
