# flowlines

Flowlines MCP observability: analyse MCP server usage, investigate sessions, and instrument MCP servers.

- Repository: [flowlines-ai/plugins](https://github.com/flowlines-ai/plugins), the plugin at `plugins/flowlines` in it
- Categories: `backend`
- Version: 0.6.0 (`main`, commit `bf89c0c24b44`)
- Author: [Flowlines](https://flowlines.ai)
- License: MIT
- Skills: `flowlines-cohort-builder`, `flowlines-doctor`, `flowlines-investigate-session`, `flowlines-release-check`, `flowlines-weekly-review`
- MCP setup: access to `api.flowlines.ai`, which may ask you to sign in
- Keywords: `flowlines`, `observability`, `mcp`, `telemetry`, `opentelemetry`, `analytics`
- Homepage: <https://flowlines.ai>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T16:30:58Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install flowlines@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install flowlines@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add flowlines@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install flowlines --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install flowlines@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install flowlines-ai/plugins/plugins/flowlines --ref bf89c0c24b44539409f78410fbb88eb14fcebfad
hermes plugins enable flowlines
```

OpenClaw:

```text
git clone https://github.com/flowlines-ai/plugins && git -C plugins checkout bf89c0c24b44539409f78410fbb88eb14fcebfad
openclaw plugins install ./plugins/plugins/flowlines --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/flowlines-ai/plugins && git -C plugins checkout bf89c0c24b44539409f78410fbb88eb14fcebfad
mkdir -p ~/.vibe/plugins/flowlines && cp -r ./plugins/plugins/flowlines/. ~/.vibe/plugins/flowlines
```

OpenCode:

```text
git clone https://github.com/flowlines-ai/plugins ~/.opencode-plugins/flowlines && git -C ~/.opencode-plugins/flowlines checkout bf89c0c24b44539409f78410fbb88eb14fcebfad
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/flowlines/plugins/flowlines/skills"
    ]
  },
  "mcp": {
    "flowlines": {
      "type": "remote",
      "url": "https://api.flowlines.ai/mcp"
    }
  }
}
```
