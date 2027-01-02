# langwatch

Records which repository and branch each coding-agent session worked in, and teaches the agent to read its own traces back from LangWatch.

Runs its own commands, at least at session start, on each prompt, after tool calls, when the agent stops and at session end ([hooks/hooks.json](https://github.com/langwatch/agent-plugin/blob/77bbc00b699e47510becc7e500aef9e521c71153/hooks/hooks.json)).

- Repository: [langwatch/agent-plugin](https://github.com/langwatch/agent-plugin), the plugin at the root of it
- Categories: `backend`
- Version: 1.4.0 (`v1.4.0`, commit `77bbc00b699e`)
- Author: [LangWatch](https://langwatch.ai)
- License: MIT
- Skills: `langwatch`
- Keywords: `langwatch`, `observability`, `telemetry`, `traces`, `coding-agent`
- Homepage: <https://docs.langwatch.ai>
- Stars 0, forks 0, watchers 0 (refreshed 2026-09-20T00:09:29Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install langwatch@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install langwatch@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add langwatch@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install langwatch --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install langwatch@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/langwatch/agent-plugin`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install langwatch/agent-plugin --ref 77bbc00b699e47510becc7e500aef9e521c71153
hermes plugins enable langwatch
```

OpenClaw:

```text
git clone https://github.com/langwatch/agent-plugin && git -C agent-plugin checkout 77bbc00b699e47510becc7e500aef9e521c71153
openclaw plugins install ./agent-plugin --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/langwatch/agent-plugin && git -C agent-plugin checkout 77bbc00b699e47510becc7e500aef9e521c71153
mkdir -p ~/.vibe/plugins/langwatch && cp -r ./agent-plugin/. ~/.vibe/plugins/langwatch
```

OpenCode:

```text
git clone https://github.com/langwatch/agent-plugin ~/.opencode-plugins/langwatch && git -C ~/.opencode-plugins/langwatch checkout 77bbc00b699e47510becc7e500aef9e521c71153
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/langwatch/skills"
    ]
  }
}
```
