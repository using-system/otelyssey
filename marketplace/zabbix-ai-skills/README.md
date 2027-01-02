# zabbix-ai-skills

Zabbix workflows as skills: status, incident history, investigation, graphs, reports, capacity, audits, maintenance, onboarding. They work through the Zabbix MCP Server.

- Repository: [initMAX/zabbix-ai-skills](https://github.com/initMAX/zabbix-ai-skills), the plugin at the root of it
- Categories: `backend`
- Version: 2.0.2 (`v2.0.2`, commit `b8fdc6dc9882`)
- Author: [initMAX s.r.o.](https://www.initmax.com)
- License: Apache-2.0
- Skills: `zabbix-ack`, `zabbix-add-check`, `zabbix-add-host`, `zabbix-anomaly`, `zabbix-audit`, `zabbix-audit-security`, `zabbix-backup`, `zabbix-capacity`, `zabbix-changelog`, `zabbix-cleanup`, and 36 more
- Keywords: `zabbix`, `monitoring`, `mcp`, `sre`, `devops`
- Homepage: <https://github.com/initMAX/zabbix-ai-skills>
- Stars 35, forks 5, watchers 0 (refreshed 2027-01-02T19:00:03Z)

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install zabbix-ai-skills@otelyssey
```

GitHub Copilot CLI:

```text
copilot plugin marketplace add using-system/otelyssey
copilot plugin install zabbix-ai-skills@otelyssey
```

Codex CLI:

```text
codex plugin marketplace add using-system/otelyssey
codex plugin add zabbix-ai-skills@otelyssey
```

Grok Build:

```text
grok plugin marketplace add using-system/otelyssey
grok plugin install zabbix-ai-skills --trust
```

APM:

```text
apm marketplace add using-system/otelyssey
apm install zabbix-ai-skills@otelyssey --target copilot
```

VS Code, in `settings.json`:

```json
"chat.plugins.marketplaces": ["using-system/otelyssey"]
```

Kiro: Import power from GitHub, `https://github.com/initMAX/zabbix-ai-skills`.

Hermes Agent:

```text
hermes plugins pack install https://raw.githubusercontent.com/using-system/otelyssey/main/hermes-pack.yaml
hermes plugins install initMAX/zabbix-ai-skills --ref b8fdc6dc98826d1300abe920c2523ae71bcaeb10
hermes plugins enable zabbix-ai-skills
```

OpenClaw:

```text
git clone https://github.com/initMAX/zabbix-ai-skills && git -C zabbix-ai-skills checkout b8fdc6dc98826d1300abe920c2523ae71bcaeb10
openclaw plugins install ./zabbix-ai-skills --force --accept-capabilities
```

Mistral Vibe:

```text
git clone https://github.com/initMAX/zabbix-ai-skills && git -C zabbix-ai-skills checkout b8fdc6dc98826d1300abe920c2523ae71bcaeb10
mkdir -p ~/.vibe/plugins/zabbix-ai-skills && cp -r ./zabbix-ai-skills/. ~/.vibe/plugins/zabbix-ai-skills
```

OpenCode:

```text
git clone https://github.com/initMAX/zabbix-ai-skills ~/.opencode-plugins/zabbix-ai-skills && git -C ~/.opencode-plugins/zabbix-ai-skills checkout b8fdc6dc98826d1300abe920c2523ae71bcaeb10
```

Then merge into `~/.config/opencode/opencode.json`:

```json
{
  "skills": {
    "paths": [
      "~/.opencode-plugins/zabbix-ai-skills/skills"
    ]
  }
}
```
