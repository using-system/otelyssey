# talkops-prometheus

Operational skills and MCP execution server for Prometheus 3.0+, Thanos, Mimir, Cortex, and VictoriaMetrics: PromQL authoring, RED/SLO triage, trace exemplar pivoting, rule simulation & testing, TSDB cardinality FinOps, Kubernetes Operator scrape CRDs, and exporter lifecycle management.

- Repository: [talkops-ai/talkops-mcp](https://github.com/talkops-ai/talkops-mcp), the plugin at `src/prometheus-mcp-server` in it
- Categories: `backend`
- Version: 0.2.1 (`main`, commit `b293ef8cf679`)
- Author: TalkOps Team
- License: Apache-2.0
- Skills: `authoring-and-testing-prometheus-rules`, `authoring-promql-and-analyzing-metrics`, `configuring-prometheus-scraping-and-discovery`, `onboarding-exporters-and-instrumentation`, `optimizing-tsdb-cardinality-and-finops`, `triaging-prometheus-incidents-and-slos`
- MCP setup: `uvx` on your machine
- Keywords: none
- Homepage: <https://talkops.ai/docs/category/integrations--mcp-servers>
- Stars 4, forks 4, watchers 1 (refreshed 2027-01-02T18:19:02Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install talkops-prometheus@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install talkops-prometheus@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add talkops-prometheus@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install talkops-prometheus --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install talkops-prometheus@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install talkops-ai/talkops-mcp/src/prometheus-mcp-server --ref b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
hermes plugins enable talkops-prometheus
```

OpenClaw:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
openclaw plugins install ./talkops-mcp/src/prometheus-mcp-server --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
mkdir -p ~/.vibe/plugins/talkops-prometheus && cp -r ./talkops-mcp/src/prometheus-mcp-server/. ~/.vibe/plugins/talkops-prometheus
```

OpenCode:

```text
git clone https://github.com/talkops-ai/talkops-mcp ~/.opencode-plugins/talkops-prometheus && git -C ~/.opencode-plugins/talkops-prometheus checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/talkops-prometheus/src/prometheus-mcp-server/skills"
    ]
  },
  "mcp": {
    "prometheus": {
      "type": "local",
      "command": [
        "uvx",
        "--from",
        "talkops-prometheus-mcp-server==0.2.1",
        "prometheus-mcp-server",
        "--transport",
        "stdio"
      ],
      "environment": {
        "FASTMCP_LOG_LEVEL": "ERROR",
        "MCP_ALLOW_WRITE": "false",
        "PROMETHEUS_AUDIT_LOG_PATH": "{env:HOME}/.opencode-plugins/.data/talkops-prometheus/prometheus-audit.jsonl"
      }
    }
  }
}
```
