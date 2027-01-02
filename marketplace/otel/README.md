# otel

OpenTelemetry (SemConv v1.29+ & GenAI), polyglot structured logging best practices, trace-log-metric correlation, PII/secret log redaction, Collector pipelines, and multi-window burn-rate SRE alerts across Python, .NET, TypeScript, Go, Java, and Kubernetes with live PostToolUse AST & Collector YAML guardrails.

Runs its own commands, at least after tool calls ([hooks/hooks.json](https://github.com/Sahib-Sawhney-WH/sahibs-plugin-marketplace/blob/de66a9c8eb3614a1297e1e737a59c53112b3bf47/plugins/otel/hooks/hooks.json)).

- Repository: [Sahib-Sawhney-WH/sahibs-plugin-marketplace](https://github.com/Sahib-Sawhney-WH/sahibs-plugin-marketplace), the plugin at `plugins/otel` in it
- Categories: `instrumentation`, `collector`, `backend`, `observability`
- Version: 1.1.0 (`master`, commit `de66a9c8eb36`)
- Author: Sahib Sawhney
- License: MIT
- Skills: `otel-cloud-backends`, `otel-collector-and-pipelines`, `otel-genai-and-agents`, `otel-logging-best-practices`, `otel-metrics-and-cardinality`, `otel-review-and-validate`, `otel-sdk-instrumentation`, `otel-shared`, `otel-sre-slos-and-dashboards`
- Keywords: `opentelemetry`, `otel`, `logging`, `structured-logging`, `structlog`, `tracing`, `metrics`, `collector`, `genai`, `sre`, `slo`, `prometheus`, `grafana`, `python`, `dotnet`, `typescript`, `go`, `java`
- Homepage: <https://opentelemetry.io/docs/>
- Stars 4, forks 2, watchers 0 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install otel@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install otel@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add otel@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install otel --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install otel@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install Sahib-Sawhney-WH/sahibs-plugin-marketplace/plugins/otel --ref de66a9c8eb3614a1297e1e737a59c53112b3bf47
hermes plugins enable otel
```

OpenClaw:

```text
git clone https://github.com/Sahib-Sawhney-WH/sahibs-plugin-marketplace && git -C sahibs-plugin-marketplace checkout de66a9c8eb3614a1297e1e737a59c53112b3bf47
openclaw plugins install ./sahibs-plugin-marketplace/plugins/otel --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/Sahib-Sawhney-WH/sahibs-plugin-marketplace && git -C sahibs-plugin-marketplace checkout de66a9c8eb3614a1297e1e737a59c53112b3bf47
mkdir -p ~/.vibe/plugins/otel && cp -r ./sahibs-plugin-marketplace/plugins/otel/. ~/.vibe/plugins/otel
```

OpenCode:

```text
git clone https://github.com/Sahib-Sawhney-WH/sahibs-plugin-marketplace ~/.opencode-plugins/otel && git -C ~/.opencode-plugins/otel checkout de66a9c8eb3614a1297e1e737a59c53112b3bf47
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/otel/plugins/otel/skills"
    ]
  }
}
```
