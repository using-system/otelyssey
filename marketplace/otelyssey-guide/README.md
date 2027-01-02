# otelyssey-guide

Reads your project, its languages, OpenTelemetry SDK, Collector configuration and backend, then recommends the two or three plugins of the otelyssey marketplace that fit, with the reason for each and the install command for your agent.

- Repository: [using-system/otelyssey](https://github.com/using-system/otelyssey), the plugin at `plugins/otelyssey-guide` in it
- Categories: `observability`
- Version: 1.0.0 (`main`, commit `6db51694d379`)
- Author: [using-system](https://github.com/using-system)
- License: MIT
- Skills: `recommend-plugins`
- Keywords: `opentelemetry`, `otel`, `observability`, `instrumentation`, `collector`, `marketplace`, `recommendation`
- Homepage: <https://github.com/using-system/otelyssey/tree/main/plugins/otelyssey-guide>
- Stars 193, forks 1, watchers 0 (refreshed 2027-01-02T19:03:11Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install otelyssey-guide@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install otelyssey-guide@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add otelyssey-guide@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install otelyssey-guide --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install otelyssey-guide@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install using-system/otelyssey/plugins/otelyssey-guide --ref 6db51694d379dde92d24e9f558d938e9ef86b1ee
hermes plugins enable otelyssey-guide
```

OpenClaw:

```text
git clone https://github.com/using-system/otelyssey && git -C otelyssey checkout 6db51694d379dde92d24e9f558d938e9ef86b1ee
openclaw plugins install ./otelyssey/plugins/otelyssey-guide --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/using-system/otelyssey && git -C otelyssey checkout 6db51694d379dde92d24e9f558d938e9ef86b1ee
mkdir -p ~/.vibe/plugins/otelyssey-guide && cp -r ./otelyssey/plugins/otelyssey-guide/. ~/.vibe/plugins/otelyssey-guide
```

OpenCode:

```text
git clone https://github.com/using-system/otelyssey ~/.opencode-plugins/otelyssey-guide && git -C ~/.opencode-plugins/otelyssey-guide checkout 6db51694d379dde92d24e9f558d938e9ef86b1ee
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/otelyssey-guide/plugins/otelyssey-guide/skills"
    ]
  }
}
```
