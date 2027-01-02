# honeybadger

Set up Honeybadger, debug errors, investigate incidents from logs, build dashboards, create alarms, monitor cron jobs, and decide what to log, with live account access via the Honeybadger MCP server.

- Repository: [honeybadger-io/skills](https://github.com/honeybadger-io/skills), the plugin at the root of it
- Categories: `backend`, `instrumentation`
- Version: 0.5.0 (`v0.5.0`, commit `b53e91320667`)
- Author: [Honeybadger Industries LLC](https://www.honeybadger.io)
- License: MIT
- Skills: `honeybadger-alarms`, `honeybadger-dashboards`, `honeybadger-debug-errors`, `honeybadger-get-started`, `honeybadger-instrumentation`, `honeybadger-investigate`, `honeybadger-monitor-jobs`
- MCP setup: access to `mcp.honeybadger.io`, which may ask you to sign in
- Keywords: `error-tracking`, `debugging`, `monitoring`, `observability`, `logging`, `alarms`, `honeybadger`
- Homepage: <https://www.honeybadger.io>
- Stars 3, forks 0, watchers 0 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install honeybadger@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install honeybadger@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add honeybadger@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install honeybadger --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install honeybadger@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/honeybadger-io/skills`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install honeybadger-io/skills --ref b53e91320667550fa2ce8656429d93967ccb4509
hermes plugins enable honeybadger
```

OpenClaw:

```text
git clone https://github.com/honeybadger-io/skills && git -C skills checkout b53e91320667550fa2ce8656429d93967ccb4509
openclaw plugins install ./skills --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/honeybadger-io/skills && git -C skills checkout b53e91320667550fa2ce8656429d93967ccb4509
mkdir -p ~/.vibe/plugins/honeybadger && cp -r ./skills/. ~/.vibe/plugins/honeybadger
```

OpenCode:

```text
git clone https://github.com/honeybadger-io/skills ~/.opencode-plugins/honeybadger && git -C ~/.opencode-plugins/honeybadger checkout b53e91320667550fa2ce8656429d93967ccb4509
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/honeybadger/skills"
    ]
  },
  "mcp": {
    "honeybadger": {
      "type": "remote",
      "url": "https://mcp.honeybadger.io/mcp"
    }
  }
}
```
