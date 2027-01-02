# tempo

Grafana Tempo 2.x/3.x and Tempo Operator (v1alpha1) plugin for TalkOps: TraceQL search, TraceQL Metrics (RED & compare() cohorts), cross-pillar exemplar/log trace pivots, service topology, per-tenant /api/overrides, and Kubernetes TempoStack/TempoMonolithic management.

- Repository: [talkops-ai/talkops-mcp](https://github.com/talkops-ai/talkops-mcp), the plugin at `src/tempo-mcp-server` in it
- Categories: `backend`
- Version: 0.2.1 (`main`, commit `b293ef8cf679`)
- Author: TalkOps Contributors
- License: Apache-2.0
- Skills: `authoring-traceql-and-metrics-queries`, `diagnosing-tempo-ingestion-and-health`, `investigating-tempo-latency-regressions`, `mapping-tempo-topology-and-alerts`, `operating-tempo-deployments-and-tenants`, `triaging-tempo-service-errors`
- MCP setup: `uvx` on your machine
- Keywords: `tempo`, `grafana`, `opentelemetry`, `traceql`, `distributed-tracing`, `observability`, `kubernetes`, `mcp`
- Homepage: <https://talkops.ai/docs/category/integrations--mcp-servers>
- Stars 4, forks 4, watchers 1 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install tempo@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install tempo@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add tempo@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install tempo --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install tempo@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install talkops-ai/talkops-mcp/src/tempo-mcp-server --ref b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
hermes plugins enable tempo
```

OpenClaw:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
openclaw plugins install ./talkops-mcp/src/tempo-mcp-server --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
mkdir -p ~/.vibe/plugins/tempo && cp -r ./talkops-mcp/src/tempo-mcp-server/. ~/.vibe/plugins/tempo
```

OpenCode:

```text
git clone https://github.com/talkops-ai/talkops-mcp ~/.opencode-plugins/tempo && git -C ~/.opencode-plugins/tempo checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/tempo/src/tempo-mcp-server/skills"
    ]
  },
  "mcp": {
    "tempo": {
      "type": "local",
      "command": [
        "uvx",
        "--from",
        "talkops-tempo-mcp-server==0.2.1",
        "tempo-mcp-server",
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
