# Journal of the plugin searches

Last search: 2026-11-11

What a search judged and did not list. A listed plugin is in `.store/`, a ruled one in its closed submission issue:
neither is repeated here, except two ruled through an older form, whose issue has no `plugin.json` URL. The date is the
day of the judgment. `recheck` marks an entry the next search judges again, and says what would unblock it or what
changed.

| repository | path | date | reason |
| --- | --- | --- | --- |
| `SYMBaiEX/usagemax` | root | 2026-09-19 | ruled not admissible in #41: proprietary ingestion, no mention of OpenTelemetry |
| `withoneai/one-agent-plugin` | root | 2026-09-19 | ruled not admissible in #33: app integrations, no mention of OpenTelemetry |
| `BANG404/openagent-langfuse` | root | 2026-10-21 | no skill and no MCP server, hooks only |
| `Dancan254/spring-boot-skills` | root | 2026-10-21 | generalist, one OpenTelemetry skill among many |
| `joao-aires/agent-skills-public` | `plugins/ai-python-development` | 2026-10-21 | generalist, one OpenTelemetry skill of 4 |
| `SovaraLabs/sovara-copilot` | root | 2026-10-21 | no mention of OpenTelemetry, not in the vendor registry |
| `SovaraLabs/sovara-plugins` | `sovara` | 2026-10-21 | no mention of OpenTelemetry, not in the vendor registry |
| `honeybadger-io/skills` | root | 2026-10-21 | recheck: no mention of OpenTelemetry then; its instrumentation skill's annex documents OTLP ingestion on 2027-01-02 |
| `flowlines-ai/plugins` | `plugins/flowlines` | 2026-10-21 | recheck: no mention of OpenTelemetry then; its manifest and `flowlines-doctor` name it on 2027-01-02 |
| `elmahio/elmah-io-ai-plugin` | root | 2026-10-21 | recheck: needs a `plugin.json` at the root and a valid `mcp.json`; no mention of OpenTelemetry |
| `openlayer-ai/openlayer-skills` | root | 2026-10-21 | recheck: needs a `plugin.json` at the root |
| `pdhoolia/langfuse-codex-plugin` | `plugins/langfuse-codex-tracing` | 2026-10-21 | recheck: blocked by its `hooks.json`, until the marketplace takes portable hooks (#190) |
| `kedify/skills` | root | 2026-11-11 | recheck: needs a licence, in the manifest or the repository |
| `cameron-doherty/az-mon-ws-plugin` | root | 2026-11-11 | recheck: schema error, unknown key `skills` |
| `gemini-cli-extensions/sre` | root | 2026-11-11 | recheck: wrong `$schema` at 0.1.21; the format passes at 0.1.25 |
| `gjalla/gjalla-plugin` | `codex/.codex-plugin` | 2026-11-11 | recheck: schema error, unknown key `hooks` |
| `aws/agent-toolkit-for-aws` | `plugins/aws-core` | 2026-11-11 | generalist, one observability skill of 27 |
| `bitdriftlabs/bd-skills` | `plugins/bitdrift-cli`, `plugins/bitdrift-mcp`, `plugins/bitdrift-sdk` | 2026-11-11 | no mention of OpenTelemetry, not in the vendor registry |
| `braintrustdata/braintrust-codex-plugin` | `plugins/braintrust` | 2026-11-11 | no mention of OpenTelemetry, not in the vendor registry |
| `rawtreedb/agent-skills` | root | 2026-11-11 | event database, no mention of OpenTelemetry, not in the vendor registry |
| `log-10x/log10x-plugin` | `agent-plugin` | 2026-11-11 | log cost tool, no mention of OpenTelemetry |
| `InteractionLabs/traversal-plugins` | `plugins/codex` | 2026-11-11 | no mention of OpenTelemetry, not in the vendor registry |
| `squaredup/mcp` | `plugins/us` and its regional variants | 2026-11-11 | dashboards, no mention of OpenTelemetry, not in the vendor registry |
| `datarobot-oss/datarobot-agent-skills` | root | 2026-11-11 | generalist, one OpenTelemetry skill of 18 |
| `round3ai/skills` | root | 2026-11-11 | LLM call recording, no mention of OpenTelemetry |
| `evalgate/skills` | root | 2026-11-11 | evaluation tool, no mention of OpenTelemetry |
| `vinipace/datool` | `plugins/datool-trace-explorer` | 2026-11-11 | one MCP server, no mention of OpenTelemetry, not in the vendor registry |
| `Asymptote-Labs/agent-beacon` | `agent-skills` | 2026-11-11 | agent session memory; OTLP named only as a source to filter |
| `jdubois/boot-ui` | `plugins/bootui` | 2026-11-11 | application diagnostics, no mention of OpenTelemetry |
| `Trendyol/stove` | `.agents` | 2026-11-11 | end-to-end test framework |
| `ricochet-rs/skills` | `plugins/ricochet-admin` | 2026-11-11 | server administration, one monitoring skill of 7 |
| `tteschon/skills` | `plugins/agent-performance` | 2026-11-11 | cost tool |

Aggregators and mirrors, skipped as a whole (their plugins are judged at their origin):
`777genius/universal-agent-plugins-registry`, `compozy/plugins`, `github/awesome-copilot`,
`pleasefixai/plugins-official`, `sickn33/agentic-awesome-skills`, `useopencompany/plugins`, and the
forks of `aws/agent-toolkit-for-aws`.
