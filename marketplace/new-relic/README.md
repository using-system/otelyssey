# new-relic

Use New Relic directly in GitHub Copilot through the hosted New Relic MCP server. Query telemetry with NRQL, investigate errors, alerts, and deployments, and explore logs, traces, and dashboards in natural language.

- Repository: [newrelic-partners/Github-Copilot-plugin](https://github.com/newrelic-partners/Github-Copilot-plugin), the plugin at the root of it
- Categories: `backend`
- Version: 0.3.0 (`v0.3.0`, commit `20232c0f125f`)
- Author: [New Relic](https://newrelic.com)
- License: Apache-2.0
- Skills: `kafka`, `nrinvestigate`, `nrql`, `nrsetup`
- MCP setup: access to `mcp.newrelic.com`, which may ask you to sign in
- Keywords: `new-relic`, `observability`, `monitoring`, `apm`, `nrql`, `logs`, `traces`, `alerts`, `incidents`, `kubernetes`, `kafka`, `finops`, `mcp`
- Homepage: <https://docs.newrelic.com/docs/agentic-ai/mcp/overview/>
- Stars 1, forks 1, watchers 1 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install new-relic@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install new-relic@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add new-relic@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install new-relic --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install new-relic@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/newrelic-partners/Github-Copilot-plugin`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install newrelic-partners/Github-Copilot-plugin --ref 20232c0f125f0fd9939677c4c249e46c612ac583
hermes plugins enable new-relic
```

OpenClaw:

```text
git clone https://github.com/newrelic-partners/Github-Copilot-plugin && git -C Github-Copilot-plugin checkout 20232c0f125f0fd9939677c4c249e46c612ac583
openclaw plugins install ./Github-Copilot-plugin --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/newrelic-partners/Github-Copilot-plugin && git -C Github-Copilot-plugin checkout 20232c0f125f0fd9939677c4c249e46c612ac583
mkdir -p ~/.vibe/plugins/new-relic && cp -r ./Github-Copilot-plugin/. ~/.vibe/plugins/new-relic
```

OpenCode:

```text
git clone https://github.com/newrelic-partners/Github-Copilot-plugin ~/.opencode-plugins/new-relic && git -C ~/.opencode-plugins/new-relic checkout 20232c0f125f0fd9939677c4c249e46c612ac583
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/new-relic/skills"
    ]
  },
  "mcp": {
    "newrelic": {
      "type": "remote",
      "url": "https://mcp.newrelic.com/mcp/"
    }
  }
}
```
