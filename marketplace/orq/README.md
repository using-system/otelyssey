# orq

Agent skills for building, deploying, evaluating, and monitoring LLM pipelines on the orq.ai platform.

- Repository: [orq-ai/assistant-plugins](https://github.com/orq-ai/assistant-plugins), the plugin at the root of it
- Categories: `backend`, `instrumentation`
- Version: 6.11.2 (`v6.11.2`, commit `e6b5c38a2645`)
- Author: [orq.ai](https://orq.ai)
- License: MIT
- Skills: `evaluatorq`, `orq-admin`, `orq-analyze-traces`, `orq-build-agent`, `orq-build-benchmark`, `orq-build-evaluator`, `orq-cli`, `orq-create-skill`, `orq-evaluator-alignment`, `orq-generate-synthetic-dataset`, and 17 more
- Keywords: `orq`, `llm`, `agents`, `prompts`, `deployments`, `evaluation`, `monitoring`, `rag`, `experiments`, `traces`
- Homepage: <https://orq.ai>
- Stars 8, forks 0, watchers 1 (refreshed 2027-01-02T18:19:02Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install orq@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install orq@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add orq@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install orq --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install orq@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/orq-ai/assistant-plugins`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install orq-ai/assistant-plugins --ref e6b5c38a264598a7305f425600aed1e946242843
hermes plugins enable orq
```

OpenClaw:

```text
git clone https://github.com/orq-ai/assistant-plugins && git -C assistant-plugins checkout e6b5c38a264598a7305f425600aed1e946242843
openclaw plugins install ./assistant-plugins --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/orq-ai/assistant-plugins && git -C assistant-plugins checkout e6b5c38a264598a7305f425600aed1e946242843
mkdir -p ~/.vibe/plugins/orq && cp -r ./assistant-plugins/. ~/.vibe/plugins/orq
```

OpenCode:

```text
git clone https://github.com/orq-ai/assistant-plugins ~/.opencode-plugins/orq && git -C ~/.opencode-plugins/orq checkout e6b5c38a264598a7305f425600aed1e946242843
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/orq/skills"
    ]
  }
}
```
