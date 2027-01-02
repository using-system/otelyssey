# elastic

Skills for building with the Elastic Stack and an MCP connection to Elastic Cloud Serverless projects.

- Repository: [elastic/agent-plugin](https://github.com/elastic/agent-plugin), the plugin at the root of it
- Categories: `backend`
- Version: 0.1.1 (`v0.1.1`, commit `e08fe1d91aa1`)
- Author: [Elastic](https://www.elastic.co)
- License: Apache-2.0
- Skills: `cloud-onboarding`, `cloud-provisioning`, `elasticsearch-anomaly-detection`, `elasticsearch-anomaly-detection-explainer`, `elasticsearch-cluster-health`, `elasticsearch-esql`, `elasticsearch-index-design`, `elasticsearch-ingest`, `elasticsearch-onboarding`, `elasticsearch-query-optimization`, and 21 more
- MCP setup: access to `mcp.elastic.co`, which may ask you to sign in
- Keywords: `elastic`, `elasticsearch`, `kibana`, `observability`, `security`, `cloud`, `esql`, `search`
- Homepage: <https://github.com/elastic/agent-plugin>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T15:09:18Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install elastic@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install elastic@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add elastic@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install elastic --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install elastic@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/elastic/agent-plugin`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install elastic/agent-plugin --ref e08fe1d91aa19b2cd0f1e1474cc0261d935be698
hermes plugins enable elastic
```

OpenClaw:

```text
git clone https://github.com/elastic/agent-plugin && git -C agent-plugin checkout e08fe1d91aa19b2cd0f1e1474cc0261d935be698
openclaw plugins install ./agent-plugin --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/elastic/agent-plugin && git -C agent-plugin checkout e08fe1d91aa19b2cd0f1e1474cc0261d935be698
mkdir -p ~/.vibe/plugins/elastic && cp -r ./agent-plugin/. ~/.vibe/plugins/elastic
```

OpenCode:

```text
git clone https://github.com/elastic/agent-plugin ~/.opencode-plugins/elastic && git -C ~/.opencode-plugins/elastic checkout e08fe1d91aa19b2cd0f1e1474cc0261d935be698
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/elastic/skills"
    ]
  },
  "mcp": {
    "elastic": {
      "type": "remote",
      "url": "https://mcp.elastic.co/mcp"
    }
  }
}
```
