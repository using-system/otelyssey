# issue-tracing

On-call triage assistant that turns a Grafana or Kibana/ELK URL into a structured Root Cause / Impact / How to Resolve / Unknowns report

- Repository: [bingeli1379/eli-marketplace](https://github.com/bingeli1379/eli-marketplace), the plugin at `plugins/issue-tracing` in it
- Categories: `observability`
- Version: 1.15.3 (`main`, commit `d387882be86b`)
- Author: [Eli](https://github.com/bingeli1379)
- License: MIT
- Skills: `issue-tracing`
- Keywords: `issue-tracing`, `on-call`, `grafana`, `kibana`, `incident`, `observability`
- Homepage: <https://github.com/bingeli1379/eli-marketplace>
- Stars 2, forks 0, watchers 0 (refreshed 2027-01-02T19:12:08Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install issue-tracing@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install issue-tracing@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add issue-tracing@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install issue-tracing --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install issue-tracing@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install bingeli1379/eli-marketplace/plugins/issue-tracing --ref d387882be86b2c9c88c2ca947fb11b38ddb938e5
hermes plugins enable issue-tracing
```

OpenClaw:

```text
git clone https://github.com/bingeli1379/eli-marketplace && git -C eli-marketplace checkout d387882be86b2c9c88c2ca947fb11b38ddb938e5
openclaw plugins install ./eli-marketplace/plugins/issue-tracing --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/bingeli1379/eli-marketplace && git -C eli-marketplace checkout d387882be86b2c9c88c2ca947fb11b38ddb938e5
mkdir -p ~/.vibe/plugins/issue-tracing && cp -r ./eli-marketplace/plugins/issue-tracing/. ~/.vibe/plugins/issue-tracing
```

OpenCode:

```text
git clone https://github.com/bingeli1379/eli-marketplace ~/.opencode-plugins/issue-tracing && git -C ~/.opencode-plugins/issue-tracing checkout d387882be86b2c9c88c2ca947fb11b38ddb938e5
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/issue-tracing/plugins/issue-tracing/skills"
    ]
  }
}
```
