# neatlogs

Set up application tracing and verify finalized traces in NeatLogs.

Runs its own commands, at least when the agent stops ([hooks/codex.json](https://github.com/neatlogs/skills/blob/a722b57945ca4b0faa0640bfe55359d5653c343e/plugins/neatlogs/hooks/codex.json), [plugin.json](https://github.com/neatlogs/skills/blob/a722b57945ca4b0faa0640bfe55359d5653c343e/plugins/neatlogs/plugin.json)).

- Repository: [neatlogs/skills](https://github.com/neatlogs/skills), the plugin at `plugins/neatlogs` in it
- Categories: `backend`, `instrumentation`
- Version: 1.2.44 (`main`, commit `a722b57945ca`)
- Author: [neatlogs](https://github.com/neatlogs)
- License: MIT
- Skills: `alerts`, `datasets`, `detections`, `evaluations`, `experiments`, `incidents`, `maintain`, `neatlogs-go`, `neatlogs-ingest`, `neatlogs-local-testing`, and 26 more
- MCP setup: `sh` on your machine; environment variables you may have to set: `XDG_CONFIG_HOME`
- Keywords: none
- Stars 0, forks 2, watchers 0 (refreshed 2027-01-02T19:27:01Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install neatlogs@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install neatlogs@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add neatlogs@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install neatlogs --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install neatlogs@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install neatlogs/skills/plugins/neatlogs --ref a722b57945ca4b0faa0640bfe55359d5653c343e
hermes plugins enable neatlogs
```

OpenClaw:

```text
git clone https://github.com/neatlogs/skills && git -C skills checkout a722b57945ca4b0faa0640bfe55359d5653c343e
openclaw plugins install ./skills/plugins/neatlogs --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/neatlogs/skills && git -C skills checkout a722b57945ca4b0faa0640bfe55359d5653c343e
mkdir -p ~/.vibe/plugins/neatlogs && cp -r ./skills/plugins/neatlogs/. ~/.vibe/plugins/neatlogs
```

OpenCode:

```text
git clone https://github.com/neatlogs/skills ~/.opencode-plugins/neatlogs && git -C ~/.opencode-plugins/neatlogs checkout a722b57945ca4b0faa0640bfe55359d5653c343e
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/neatlogs/plugins/neatlogs/skills"
    ]
  },
  "mcp": {
    "NeatLogs": {
      "type": "local",
      "command": [
        "sh",
        "-c",
        "if [ -n \"$NEATLOGS_SETUP_CLI_ENTRY\" ]; then exec \"$NEATLOGS_SETUP_CLI_NODE\" \"$NEATLOGS_SETUP_CLI_ENTRY\" mcp-proxy; fi; f=\"${XDG_CONFIG_HOME:-$HOME/.config}/neatlogs/cli-entry\"; if [ -r \"$f\" ]; then { read -r n; read -r e; } < \"$f\"; if [ -x \"$n\" ] && [ -f \"$e\" ]; then exec \"$n\" \"$e\" mcp-proxy; fi; fi; echo \"NeatLogs CLI not found. Run setup once with the NeatLogs CLI (see its README), then restart the agent.\" >&2; exit 1"
      ]
    }
  }
}
```
