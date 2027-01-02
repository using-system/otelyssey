# observability-assets

Prometheus and Grafana plugin with practical skills for alert-rule design, recording-rule support, promtool validation, dashboard JSON authoring, and Grafana mixin workflows for version-controlled observability assets.

- Repository: [ririnto/sinon](https://github.com/ririnto/sinon), the plugin at `plugins/observability-assets` in it
- Categories: `backend`
- Version: 2027.1.1-1 (`main`, commit `8272254c6311`)
- Author: ririnto
- License: MIT
- Skills: `alert-rule-testing`, `alertmanager`, `dashboard-provisioning`, `grafana-dashboards`, `prometheus-alert-rules`, `promql`
- Keywords: none
- Stars 3, forks 0, watchers 0 (refreshed 2027-01-02T19:03:11Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install observability-assets@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install observability-assets@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add observability-assets@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install observability-assets --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install observability-assets@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install ririnto/sinon/plugins/observability-assets --ref 8272254c6311700b7e3e4d9fdccb86e49c92b6e8
hermes plugins enable observability-assets
```

OpenClaw:

```text
git clone https://github.com/ririnto/sinon && git -C sinon checkout 8272254c6311700b7e3e4d9fdccb86e49c92b6e8
openclaw plugins install ./sinon/plugins/observability-assets --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/ririnto/sinon && git -C sinon checkout 8272254c6311700b7e3e4d9fdccb86e49c92b6e8
mkdir -p ~/.vibe/plugins/observability-assets && cp -r ./sinon/plugins/observability-assets/. ~/.vibe/plugins/observability-assets
```

OpenCode:

```text
git clone https://github.com/ririnto/sinon ~/.opencode-plugins/observability-assets && git -C ~/.opencode-plugins/observability-assets checkout 8272254c6311700b7e3e4d9fdccb86e49c92b6e8
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/observability-assets/plugins/observability-assets/skills"
    ]
  }
}
```
