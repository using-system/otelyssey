# talkops-loki

Operational Agent Skills and MCP execution server for Grafana Loki 3.x and Loki Operator (loki.grafana.com/v1): discovery-first LogQL authoring, structured metadata & Bloom filter optimization, service error triage, release regression comparison, cross-pillar trace correlation, FinOps volume attribution, Loki Ruler alerting/recording rules, Compactor log deletion, and Kubernetes LokiStack management.

- Repository: [talkops-ai/talkops-mcp](https://github.com/talkops-ai/talkops-mcp), the plugin at `src/loki-mcp-server` in it
- Categories: `backend`
- Version: 0.2.1 (`main`, commit `b293ef8cf679`)
- Author: TalkOps Team
- License: Apache-2.0
- Skills: `authoring-logql-and-analyzing-logs`, `authoring-loki-alerting-and-recording-rules`, `discovering-loki-schema-and-log-structure`, `operating-loki-deployments-and-ingestion`, `optimizing-loki-cardinality-and-finops`, `triaging-loki-incidents-and-errors`
- MCP setup: `uvx` on your machine
- Keywords: none
- Homepage: <https://talkops.ai>
- Stars 4, forks 4, watchers 1 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install talkops-loki@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install talkops-loki@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add talkops-loki@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install talkops-loki --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install talkops-loki@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install talkops-ai/talkops-mcp/src/loki-mcp-server --ref b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
hermes plugins enable talkops-loki
```

OpenClaw:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
openclaw plugins install ./talkops-mcp/src/loki-mcp-server --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
mkdir -p ~/.vibe/plugins/talkops-loki && cp -r ./talkops-mcp/src/loki-mcp-server/. ~/.vibe/plugins/talkops-loki
```

OpenCode:

```text
git clone https://github.com/talkops-ai/talkops-mcp ~/.opencode-plugins/talkops-loki && git -C ~/.opencode-plugins/talkops-loki checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/talkops-loki/src/loki-mcp-server/skills"
    ]
  },
  "mcp": {
    "loki": {
      "type": "local",
      "command": [
        "uvx",
        "--from",
        "talkops-loki-mcp-server==0.2.1",
        "loki-mcp-server",
        "--transport",
        "stdio"
      ],
      "environment": {
        "FASTMCP_LOG_LEVEL": "ERROR",
        "MCP_ALLOW_WRITE": "false"
      }
    }
  }
}
```
