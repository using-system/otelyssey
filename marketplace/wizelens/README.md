# wizelens

Ask your AI what broke. WizeLens gives it read-only access to your traces, errors, slow queries, N+1s, security risks, logs, and metrics, for only the projects you pick.

- Repository: [wizeworksllc/wizelens-plugins](https://github.com/wizeworksllc/wizelens-plugins), the plugin at `openai` in it
- Categories: `backend`
- Version: 1.0.0 (`v1.0.0`, commit `d87a3a71724f`)
- Author: [WizeWorks LLC](https://wizelens.com)
- License: MIT
- Skills: `investigate`
- MCP setup: access to `mcp.wizelens.com`, which may ask you to sign in
- Keywords: `observability`, `tracing`, `opentelemetry`, `apm`, `errors`, `performance`, `n+1`, `sql`, `security`, `logs`, `metrics`, `mcp`
- Homepage: <https://wizelens.com/ai/>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T16:44:46Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install wizelens@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install wizelens@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add wizelens@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install wizelens --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install wizelens@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install wizeworksllc/wizelens-plugins/openai --ref d87a3a71724f39da1f4ce8794ff5d1bda9728821
hermes plugins enable wizelens
```

OpenClaw:

```text
git clone https://github.com/wizeworksllc/wizelens-plugins && git -C wizelens-plugins checkout d87a3a71724f39da1f4ce8794ff5d1bda9728821
openclaw plugins install ./wizelens-plugins/openai --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/wizeworksllc/wizelens-plugins && git -C wizelens-plugins checkout d87a3a71724f39da1f4ce8794ff5d1bda9728821
mkdir -p ~/.vibe/plugins/wizelens && cp -r ./wizelens-plugins/openai/. ~/.vibe/plugins/wizelens
```

OpenCode:

```text
git clone https://github.com/wizeworksllc/wizelens-plugins ~/.opencode-plugins/wizelens && git -C ~/.opencode-plugins/wizelens checkout d87a3a71724f39da1f4ce8794ff5d1bda9728821
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/wizelens/openai/skills"
    ]
  },
  "mcp": {
    "wizelens": {
      "type": "remote",
      "url": "https://mcp.wizelens.com"
    }
  }
}
```
