# glassray

Set up tracing, investigate traces, create and calibrate Glassray evaluators, test fixes and write their pull requests with your coding agent.

- Repository: [glassray/agent-plugin](https://github.com/glassray/agent-plugin), the plugin at `plugins/glassray` in it
- Categories: `backend`, `instrumentation`, `observability`
- Version: 0.6.0 (`main`, commit `fe6fa7708056`)
- Author: Glassray
- License: MIT
- Skills: `glassray-calibrate-evaluator`, `glassray-create-evaluator`, `glassray-investigate`, `glassray-setup-tracing`, `glassray-test-fix`, `glassray-write-fix-pr`, `good-agent-tracing`
- MCP setup: access to `app.glassray.ai`, which may ask you to sign in
- Keywords: none
- Homepage: <https://glassray.ai>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T16:20:03Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install glassray@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install glassray@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add glassray@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install glassray --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install glassray@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install glassray/agent-plugin/plugins/glassray --ref fe6fa7708056ed4af58b2ae16f21d6756be75733
hermes plugins enable glassray
```

OpenClaw:

```text
git clone https://github.com/glassray/agent-plugin && git -C agent-plugin checkout fe6fa7708056ed4af58b2ae16f21d6756be75733
openclaw plugins install ./agent-plugin/plugins/glassray --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/glassray/agent-plugin && git -C agent-plugin checkout fe6fa7708056ed4af58b2ae16f21d6756be75733
mkdir -p ~/.vibe/plugins/glassray && cp -r ./agent-plugin/plugins/glassray/. ~/.vibe/plugins/glassray
```

OpenCode:

```text
git clone https://github.com/glassray/agent-plugin ~/.opencode-plugins/glassray && git -C ~/.opencode-plugins/glassray checkout fe6fa7708056ed4af58b2ae16f21d6756be75733
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/glassray/plugins/glassray/skills"
    ]
  },
  "mcp": {
    "glassray": {
      "type": "remote",
      "url": "https://app.glassray.ai/api/public/mcp"
    }
  }
}
```
