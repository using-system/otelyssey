# bluebox

Bluebox is the observability agent for AI-native development. It gives your coding agent runtime context: how services behave in production, what a change could affect, and the root cause of past investigations. Features and fixes get built on evidence instead of guesses.

- Repository: [bluebox-hq/skills](https://github.com/bluebox-hq/skills), the plugin at `kiro` in it
- Categories: `backend`, `instrumentation`
- Version: 1.0.0 (`v0.2005.0`, commit `505ef779b36c`)
- Author: [Bluebox](https://bluebox.ai)
- License: Apache-2.0
- Skills: `bluebox-investigation-context`, `bluebox-otel-instrumentation`, `bluebox-otel-instrumentation-guided`, `bluebox-overview`, `bluebox-production-query`
- MCP setup: access to `app.bluebox.ai`, which may ask you to sign in
- Keywords: `bluebox`, `service health`, `error rate`, `p95 latency`, `root cause`, `check production before i ship`, `production context`, `who calls this service`, `bluebox investigation`
- Homepage: <https://bluebox.ai>
- Stars 1, forks 1, watchers 0 (refreshed 2027-01-02T18:19:02Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install bluebox@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install bluebox@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add bluebox@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install bluebox --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install bluebox@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install bluebox-hq/skills/kiro --ref 505ef779b36c434a4dcad32a8b24180218bb0a5a
hermes plugins enable bluebox
```

OpenClaw:

```text
git clone https://github.com/bluebox-hq/skills && git -C skills checkout 505ef779b36c434a4dcad32a8b24180218bb0a5a
openclaw plugins install ./skills/kiro --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/bluebox-hq/skills && git -C skills checkout 505ef779b36c434a4dcad32a8b24180218bb0a5a
mkdir -p ~/.vibe/plugins/bluebox && cp -r ./skills/kiro/. ~/.vibe/plugins/bluebox
```

OpenCode:

```text
git clone https://github.com/bluebox-hq/skills ~/.opencode-plugins/bluebox && git -C ~/.opencode-plugins/bluebox checkout 505ef779b36c434a4dcad32a8b24180218bb0a5a
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/bluebox/kiro/skills"
    ]
  },
  "mcp": {
    "bluebox": {
      "type": "remote",
      "url": "https://app.bluebox.ai/v1/mcp",
      "headers": {
        "X-Bluebox-Install": "kiro-power"
      }
    }
  }
}
```
