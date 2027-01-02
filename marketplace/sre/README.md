# sre

🐉 SRE plugin for AI agents: incident investigation, SLO management, cloud monitoring, and log auditing.

- Repository: [GoogleCloudPlatform/sre-plugin](https://github.com/GoogleCloudPlatform/sre-plugin), the plugin at the root of it
- Categories: `backend`
- Version: 0.1.25 (`0.1.25`, commit `1af0c19efd68`)
- Author: Google Cloud Platform
- License: Apache-2.0
- Skills: `anomaly-detection`, `cloud-logging`, `cloud-monitoring`, `data-ingestion`, `gcp-architecture-discovery`, `gcp-mcp-setup`, `gcp-playbooks`, `gcp-setup`, `gcp-slo-management`, `generic-mitigations`, and 6 more
- Keywords: none
- Homepage: <https://github.com/GoogleCloudPlatform/sre-plugin#readme>
- Stars 162, forks 15, watchers 1 (refreshed 2027-01-02T15:58:16Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install sre@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install sre@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add sre@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install sre --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install sre@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/GoogleCloudPlatform/sre-plugin`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install GoogleCloudPlatform/sre-plugin --ref 1af0c19efd6854e3d818633b1d42830c4a6455bf
hermes plugins enable sre
```

OpenClaw:

```text
git clone https://github.com/GoogleCloudPlatform/sre-plugin && git -C sre-plugin checkout 1af0c19efd6854e3d818633b1d42830c4a6455bf
openclaw plugins install ./sre-plugin --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/GoogleCloudPlatform/sre-plugin && git -C sre-plugin checkout 1af0c19efd6854e3d818633b1d42830c4a6455bf
mkdir -p ~/.vibe/plugins/sre && cp -r ./sre-plugin/. ~/.vibe/plugins/sre
```

OpenCode:

```text
git clone https://github.com/GoogleCloudPlatform/sre-plugin ~/.opencode-plugins/sre && git -C ~/.opencode-plugins/sre checkout 1af0c19efd6854e3d818633b1d42830c4a6455bf
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/sre/skills"
    ]
  }
}
```
