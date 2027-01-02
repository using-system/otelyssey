# instatus

Status pages, uptime monitoring and observability for the app you are building: post incidents, add monitors and send logs, traces and errors to Instatus.

- Repository: [instatushq/instatus-plugin](https://github.com/instatushq/instatus-plugin), the plugin at the root of it
- Categories: `backend`, `instrumentation`
- Version: 1.0.0 (`main`, commit `89189f4385f9`)
- Author: [Instatus](https://instatus.com)
- License: MIT
- Skills: `instatus-monitoring`, `instatus-observability`, `instatus-status-pages`
- MCP setup: access to `mcp.instatus.com`, which may ask you to sign in
- Keywords: `instatus`, `status-page`, `incidents`, `uptime`, `monitoring`, `cron`, `observability`, `opentelemetry`, `errors`, `vercel`, `nextjs`
- Homepage: <https://instatus.com/help/mcp>

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install instatus@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install instatus@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add instatus@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install instatus --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install instatus@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/instatushq/instatus-plugin`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install instatushq/instatus-plugin --ref 89189f4385f982f2f669f501b155847d715bb0e5
hermes plugins enable instatus
```

OpenClaw:

```text
git clone https://github.com/instatushq/instatus-plugin && git -C instatus-plugin checkout 89189f4385f982f2f669f501b155847d715bb0e5
openclaw plugins install ./instatus-plugin --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/instatushq/instatus-plugin && git -C instatus-plugin checkout 89189f4385f982f2f669f501b155847d715bb0e5
mkdir -p ~/.vibe/plugins/instatus && cp -r ./instatus-plugin/. ~/.vibe/plugins/instatus
```

OpenCode:

```text
git clone https://github.com/instatushq/instatus-plugin ~/.opencode-plugins/instatus && git -C ~/.opencode-plugins/instatus checkout 89189f4385f982f2f669f501b155847d715bb0e5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/instatus/skills"
    ]
  },
  "mcp": {
    "instatus": {
      "type": "remote",
      "url": "https://mcp.instatus.com/mcp"
    }
  }
}
```
