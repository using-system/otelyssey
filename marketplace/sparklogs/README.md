# sparklogs

Query and analyze SparkLogs: system and application logs plus device health and state over time, one host or the fleet.

- Repository: [itlightning/sparklogs-ai-plugins](https://github.com/itlightning/sparklogs-ai-plugins), the plugin at `plugins/generic/sparklogs` in it
- Categories: `backend`
- Version: 1.15.0 (`dist`, commit `6adb856485cb`)
- Author: IT Lightning, LLC
- License: Apache-2.0
- Skills: `sparklogs-analyze-cause`, `sparklogs-ask`, `sparklogs-client-review`, `sparklogs-feedback`, `sparklogs-fleet-report`, `sparklogs-investigate`, `sparklogs-onboarding-report`
- MCP setup: access to `mcp.sparklogs.app`, which may ask you to sign in
- Keywords: `observability`, `incident-response`, `rca`, `msp`
- Homepage: <https://sparklogs.com/>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T18:04:41Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install sparklogs@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install sparklogs@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add sparklogs@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install sparklogs --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install sparklogs@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install itlightning/sparklogs-ai-plugins/plugins/generic/sparklogs --ref 6adb856485cbe30418147114a1d52b136b6710c2
hermes plugins enable sparklogs
```

OpenClaw:

```text
git clone https://github.com/itlightning/sparklogs-ai-plugins && git -C sparklogs-ai-plugins checkout 6adb856485cbe30418147114a1d52b136b6710c2
openclaw plugins install ./sparklogs-ai-plugins/plugins/generic/sparklogs --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/itlightning/sparklogs-ai-plugins && git -C sparklogs-ai-plugins checkout 6adb856485cbe30418147114a1d52b136b6710c2
mkdir -p ~/.vibe/plugins/sparklogs && cp -r ./sparklogs-ai-plugins/plugins/generic/sparklogs/. ~/.vibe/plugins/sparklogs
```

OpenCode:

```text
git clone https://github.com/itlightning/sparklogs-ai-plugins ~/.opencode-plugins/sparklogs && git -C ~/.opencode-plugins/sparklogs checkout 6adb856485cbe30418147114a1d52b136b6710c2
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/sparklogs/plugins/generic/sparklogs/skills"
    ]
  },
  "mcp": {
    "sparklogs": {
      "type": "remote",
      "url": "https://mcp.sparklogs.app/mcp"
    }
  }
}
```
