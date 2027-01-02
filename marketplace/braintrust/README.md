# braintrust

Explore Braintrust traces, manage prompts and datasets, and run evaluations.

- Repository: [braintrustdata/braintrust-codex-plugin](https://github.com/braintrustdata/braintrust-codex-plugin), the plugin at `plugins/braintrust` in it
- Categories: `backend`
- Version: 2.2.4 (`v2.2.4`, commit `00451f098432`)
- Author: [Braintrust](https://www.braintrust.dev/)
- License: MIT
- MCP setup: access to `api.braintrust.dev`, which may ask you to sign in
- Keywords: `braintrust`, `evaluations`, `observability`, `mcp`
- Homepage: <https://docs.braintrust.dev/integrations/developer-tools/mcp>
- Stars 0, forks 0, watchers 0 (refreshed 2027-01-02T16:52:56Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install braintrust@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install braintrust@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add braintrust@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install braintrust --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install braintrust@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install braintrustdata/braintrust-codex-plugin/plugins/braintrust --ref 00451f0984327dd4a2c39a0d6a3e2fe071ec68cc
hermes plugins enable braintrust
```

OpenClaw:

```text
git clone https://github.com/braintrustdata/braintrust-codex-plugin && git -C braintrust-codex-plugin checkout 00451f0984327dd4a2c39a0d6a3e2fe071ec68cc
openclaw plugins install ./braintrust-codex-plugin/plugins/braintrust --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/braintrustdata/braintrust-codex-plugin && git -C braintrust-codex-plugin checkout 00451f0984327dd4a2c39a0d6a3e2fe071ec68cc
mkdir -p ~/.vibe/plugins/braintrust && cp -r ./braintrust-codex-plugin/plugins/braintrust/. ~/.vibe/plugins/braintrust
```

OpenCode:

```text
git clone https://github.com/braintrustdata/braintrust-codex-plugin ~/.opencode-plugins/braintrust && git -C ~/.opencode-plugins/braintrust checkout 00451f0984327dd4a2c39a0d6a3e2fe071ec68cc
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "mcp": {
    "braintrust": {
      "type": "remote",
      "url": "https://api.braintrust.dev/mcp"
    }
  }
}
```
