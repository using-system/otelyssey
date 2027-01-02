# impact-sdk-setup

Connect your app to Impact AI with Codex. Set up supported model and tool tracing, preserve existing telemetry, and verify your first Trace.

- Repository: [Impact-AI/foundry-agents](https://github.com/Impact-AI/foundry-agents), the plugin at `plugins/impact-sdk-setup` in it
- Categories: `instrumentation`, `backend`
- Version: 0.1.0-rc.7 (`v0.1.0`, commit `6f38fd2dabcd`)
- Author: [Impact AI](https://impact.ai)
- License: Apache-2.0
- Skills: `sdk-setup`
- Keywords: `telemetry`, `opentelemetry`, `sdk`, `instrumentation`
- Homepage: <https://docs.impact.ai/quickstart>
- Stars 1, forks 0, watchers 0 (refreshed 2027-01-02T18:19:02Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install impact-sdk-setup@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install impact-sdk-setup@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add impact-sdk-setup@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install impact-sdk-setup --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install impact-sdk-setup@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install Impact-AI/foundry-agents/plugins/impact-sdk-setup --ref 6f38fd2dabcda48dafb135d221aef34e12944d4b
hermes plugins enable impact-sdk-setup
```

OpenClaw:

```text
git clone https://github.com/Impact-AI/foundry-agents && git -C foundry-agents checkout 6f38fd2dabcda48dafb135d221aef34e12944d4b
openclaw plugins install ./foundry-agents/plugins/impact-sdk-setup --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/Impact-AI/foundry-agents && git -C foundry-agents checkout 6f38fd2dabcda48dafb135d221aef34e12944d4b
mkdir -p ~/.vibe/plugins/impact-sdk-setup && cp -r ./foundry-agents/plugins/impact-sdk-setup/. ~/.vibe/plugins/impact-sdk-setup
```

OpenCode:

```text
git clone https://github.com/Impact-AI/foundry-agents ~/.opencode-plugins/impact-sdk-setup && git -C ~/.opencode-plugins/impact-sdk-setup checkout 6f38fd2dabcda48dafb135d221aef34e12944d4b
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/impact-sdk-setup/plugins/impact-sdk-setup/skills"
    ]
  }
}
```
