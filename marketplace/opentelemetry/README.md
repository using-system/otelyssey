# opentelemetry

OpenTelemetry on Kubernetes — collector provisioning, workload auto-instrumentation, eBPF/OBI zero-code telemetry, OTTL processing, tail sampling, spanmetrics/servicegraph connectors, pipeline diagnostics, and security auditing.

- Repository: [talkops-ai/talkops-mcp](https://github.com/talkops-ai/talkops-mcp), the plugin at `src/opentelemetry-mcp-server` in it
- Categories: `collector`, `instrumentation`, `observability`
- Version: 0.2.1 (`main`, commit `b293ef8cf679`)
- Author: TalkOps
- License: Apache-2.0
- Skills: `auditing-observability-security-posture`, `controlling-telemetry-cardinality-and-noise`, `instrumenting-kubernetes-workloads`, `provisioning-opentelemetry-collectors`, `troubleshooting-telemetry-pipelines`, `tuning-sampling-and-trace-derived-metrics`, `upgrading-opentelemetry-components`
- MCP setup: `uvx` on your machine
- Keywords: none
- Homepage: <https://github.com/talkops/talkops-mcp>
- Stars 4, forks 4, watchers 1 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install opentelemetry@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install opentelemetry@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add opentelemetry@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install opentelemetry --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install opentelemetry@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install talkops-ai/talkops-mcp/src/opentelemetry-mcp-server --ref b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
hermes plugins enable opentelemetry
```

OpenClaw:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
openclaw plugins install ./talkops-mcp/src/opentelemetry-mcp-server --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/talkops-ai/talkops-mcp && git -C talkops-mcp checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
mkdir -p ~/.vibe/plugins/opentelemetry && cp -r ./talkops-mcp/src/opentelemetry-mcp-server/. ~/.vibe/plugins/opentelemetry
```

OpenCode:

```text
git clone https://github.com/talkops-ai/talkops-mcp ~/.opencode-plugins/opentelemetry && git -C ~/.opencode-plugins/opentelemetry checkout b293ef8cf679efb1e0af2455aa9edc1e48d1a5f5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/opentelemetry/src/opentelemetry-mcp-server/skills"
    ]
  },
  "mcp": {
    "opentelemetry": {
      "type": "local",
      "command": [
        "uvx",
        "--from",
        "talkops-opentelemetry-mcp-server==0.2.1",
        "opentelemetry-mcp-server",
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
