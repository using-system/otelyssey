# traversal

Investigate production incidents with Traversal's AI root cause analysis from Codex.

- Repository: [InteractionLabs/traversal-plugins](https://github.com/InteractionLabs/traversal-plugins), the plugin at `plugins/codex` in it
- Categories: `backend`
- Version: 0.1.0 (`v0.1.2`, commit `9980649e14f3`)
- Author: Traversal
- License: Apache-2.0
- Skills: `investigate`
- MCP setup: access to `api.prod.traversal.com`, which may ask you to sign in
- Keywords: `incident-response`, `root-cause-analysis`, `observability`, `sre`
- Homepage: <https://docs.traversal.com/using-traversal/mcp>
- Stars 27, forks 0, watchers 0 (refreshed 2027-01-02T17:12:29Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install traversal@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install traversal@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add traversal@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install traversal --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install traversal@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install InteractionLabs/traversal-plugins/plugins/codex --ref 9980649e14f351943c2d0639e7faec43e455d752
hermes plugins enable traversal
```

OpenClaw:

```text
git clone https://github.com/InteractionLabs/traversal-plugins && git -C traversal-plugins checkout 9980649e14f351943c2d0639e7faec43e455d752
openclaw plugins install ./traversal-plugins/plugins/codex --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/InteractionLabs/traversal-plugins && git -C traversal-plugins checkout 9980649e14f351943c2d0639e7faec43e455d752
mkdir -p ~/.vibe/plugins/traversal && cp -r ./traversal-plugins/plugins/codex/. ~/.vibe/plugins/traversal
```

OpenCode:

```text
git clone https://github.com/InteractionLabs/traversal-plugins ~/.opencode-plugins/traversal && git -C ~/.opencode-plugins/traversal checkout 9980649e14f351943c2d0639e7faec43e455d752
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/traversal/plugins/codex/skills"
    ]
  },
  "mcp": {
    "traversal": {
      "type": "remote",
      "url": "https://api.prod.traversal.com/mcp/"
    }
  }
}
```
