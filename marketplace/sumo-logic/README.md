# sumo-logic

Query logs, alerts, dashboards, SIEM insights, and detection rules from Sumo Logic for production debugging, incident response, and security investigation

- Repository: [SumoLogic/sumologic-ai-plugins](https://github.com/SumoLogic/sumologic-ai-plugins), the plugin at the root of it
- Categories: `backend`
- Version: 1.1.0 (`v1.1.0`, commit `0b4cea497496`)
- Author: [Sumo Logic](https://www.sumologic.com)
- License: Apache-2.0
- Skills: `sumo-investigator`, `sumosetup`
- MCP setup: the address to connect to, which you set
- Keywords: `sumo logic`, `observability`, `logs`, `log search`, `monitoring`, `alerts`, `siem`, `insights`, `incidents`, `dashboards`, `detection rules`, `cloud operations`, `root cause analysis`, `security`, `devops`, `error`, `latency`, `troubleshoot`, `investigate`, `sumo-logic`, `mcp`, `copilot`, `search`
- Homepage: <https://www.sumologic.com/help/docs/api/mcp-server/>
- Stars 0, forks 2, watchers 0 (refreshed 2026-12-16T14:28:36Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install sumo-logic@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install sumo-logic@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add sumo-logic@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install sumo-logic --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install sumo-logic@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/SumoLogic/sumologic-ai-plugins`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install SumoLogic/sumologic-ai-plugins --ref 0b4cea497496fad04f6a5d4514b29ef52669b728
hermes plugins enable sumo-logic
```

OpenClaw:

```text
git clone https://github.com/SumoLogic/sumologic-ai-plugins && git -C sumologic-ai-plugins checkout 0b4cea497496fad04f6a5d4514b29ef52669b728
openclaw plugins install ./sumologic-ai-plugins --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/SumoLogic/sumologic-ai-plugins && git -C sumologic-ai-plugins checkout 0b4cea497496fad04f6a5d4514b29ef52669b728
mkdir -p ~/.vibe/plugins/sumo-logic && cp -r ./sumologic-ai-plugins/. ~/.vibe/plugins/sumo-logic
```

OpenCode:

```text
git clone https://github.com/SumoLogic/sumologic-ai-plugins ~/.opencode-plugins/sumo-logic && git -C ~/.opencode-plugins/sumo-logic checkout 0b4cea497496fad04f6a5d4514b29ef52669b728
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/sumo-logic/skills"
    ]
  },
  "mcp": {
    "sumo-logic": {
      "type": "remote",
      "url": "https://not-setup/mcp"
    }
  }
}
```
