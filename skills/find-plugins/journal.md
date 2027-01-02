# Journal of the plugin searches

Last search: 2027-01-02 (report: #200)

To check once, then remove this line: the first submission whose intake comment names a close record on its `**Store**`
line. The log of its review must show that each record named was opened.

What a search judged and did not list. A listed plugin is in `.store/`, a ruled one in its closed submission issue:
neither is repeated here, except two ruled through an older form, whose issue has no `plugin.json` URL. The date is the
day of the judgment. `recheck` marks an entry the next search judges again, and says what would unblock it or what
changed.

| repository | path | date | reason |
| --- | --- | --- | --- |
| `SYMBaiEX/usagemax` | root | 2027-01-02 | ruled not admissible in #41: proprietary ingestion, OpenTelemetry only in the repository's documentation |
| `withoneai/one-agent-plugin` | root | 2027-01-02 | ruled not admissible in #33: app integrations, no mention of OpenTelemetry |
| `BANG404/openagent-langfuse` | root | 2026-10-21 | no skill and no MCP server, hooks only |
| `Dancan254/spring-boot-skills` | root | 2026-10-21 | generalist, one OpenTelemetry skill among many |
| `joao-aires/agent-skills-public` | `plugins/ai-python-development` | 2027-01-02 | generalist, one OpenTelemetry skill of 4 |
| `SovaraLabs/sovara-copilot` | root | 2027-01-02 | team knowledge and recording of Copilot sessions; no mention of OpenTelemetry in the plugin or in the vendor's documentation |
| `SovaraLabs/sovara-plugins` | `sovara` | 2027-01-02 | team knowledge and agent traces through its own SDK; no mention of OpenTelemetry in the plugin or in the vendor's documentation |
| `elmahio/elmah-io-ai-plugin` | root | 2027-01-02 | recheck: loads on Claude Code, Copilot CLI and Codex as it is; a portable root manifest would mean reshaping the mcp.json that Cursor reads; relevant otherwise, the vendor documents an OpenTelemetry log exporter for .NET: https://docs.elmah.io/logging-to-elmah-io-from-opentelemetry/ |
| `openlayer-ai/openlayer-skills` | root | 2027-01-02 | recheck: no plugin.json at the root, a pull request proposes it (followed in #62); relevant otherwise, OTLP ingestion in skills/openlayer/references/monitoring-instrumentation.md |
| `pdhoolia/langfuse-codex-plugin` | `plugins/langfuse-codex-tracing` | 2027-01-02 | out of scope: records Codex sessions through Langfuse's own API |
| `kedify/skills` | root | 2027-01-02 | recheck: no licence, in plugin.json or the repository; asked upstream (followed in #62) |
| `cameron-doherty/az-mon-ws-plugin` | root | 2027-01-02 | recheck: schema error in plugin.json, unknown key skills, which seems to be a field of its main host, Azure SRE Agent (not verified on its page); relevant otherwise, Azure Monitor is in the vendor registry |
| `gjalla/gjalla-plugin` | `codex/.codex-plugin` | 2027-01-02 | follows coding-agent sessions; schema error in plugin.json; no skill and no MCP server at that path |
| `aws/agent-toolkit-for-aws` | `plugins/aws-core` | 2027-01-02 | generalist, one observability skill of 27 |
| `bitdriftlabs/bd-skills` | `plugins/bitdrift-cli`, `plugins/bitdrift-mcp`, `plugins/bitdrift-sdk` | 2026-11-11 | no mention of OpenTelemetry, not in the vendor registry |
| `rawtreedb/agent-skills` | root | 2026-11-11 | event database, no mention of OpenTelemetry, not in the vendor registry |
| `log-10x/log10x-plugin` | `agent-plugin` | 2026-11-11 | log cost tool, no mention of OpenTelemetry |
| `squaredup/mcp` | `plugins/us` and its regional variants | 2027-01-02 | dashboards over other tools, not a backend; the vendor states that it ingests and stores nothing: https://squaredup.com/grafana-alternative/ |
| `datarobot-oss/datarobot-agent-skills` | root | 2027-01-02 | generalist, one OpenTelemetry skill of 18 |
| `round3ai/skills` | root | 2027-01-02 | LLM call recording through its own proxy; no mention of OpenTelemetry in the plugin or in the vendor's documentation |
| `evalgate/skills` | root | 2027-01-02 | evaluation and regression gates; the vendor takes OTLP traces but presents it as a trace integration, not an observability backend: https://www.evalgate.com/llms-full.txt |
| `vinipace/datool` | `plugins/datool-trace-explorer` | 2026-11-11 | one MCP server, no mention of OpenTelemetry, not in the vendor registry |
| `Asymptote-Labs/agent-beacon` | `agent-skills` | 2026-11-11 | agent session memory; OTLP named only as a source to filter |
| `jdubois/boot-ui` | `plugins/bootui` | 2027-01-02 | application diagnostics, no mention of OpenTelemetry in the plugin, not in the vendor registry |
| `Trendyol/stove` | `.agents` | 2027-01-02 | end-to-end test framework, OpenTelemetry only as its trace input |
| `ricochet-rs/skills` | `plugins/ricochet-admin` | 2027-01-02 | server administration, one monitoring skill of 7 |
| `tteschon/skills` | `plugins/agent-performance` | 2027-01-02 | cost tool |
| `teslat/llm-observability` | root | 2027-01-02 | recheck: schema errors in the root plugin.json, reported upstream (followed in #62); relevant otherwise, instruments LLM code with the OpenTelemetry GenAI conventions |
| `mmjsmohit/hyperdx-cursor-plugin` | root | 2027-01-02 | recheck: unknown key variables in plugin.json, which declares its API key; called private by its author, little activity; relevant otherwise, queries HyperDX, in the vendor registry |
| `GregoireGiraud/ai-tooling` | `plugins/datadog` | 2027-01-02 | personal conventions for PHP; declared UNLICENSED, on purpose it seems; no mention of OpenTelemetry |
| `AINSEP/Jini` | `packages/agent-plugins/opentelemetry` | 2027-01-02 | works only through the tools of its own host; schema error too, author must be an object in plugin.json |
| `last9/last9-mcp-server` | `plugins/last9` | 2027-01-02 | variant not retained of the same plugin name: MCP server only, no skill |
| `AINSEP/Jini` | `packages/agent-plugins/observability` | 2027-01-02 | name already held by a listed plugin; reads an application's local recordings through its own tools, no mention of OpenTelemetry |
| `23Step/23step-marketplace` | `plugins/copilot` | 2027-01-02 | records coding-agent sessions and inspects those runs; OTLP is only the transport of its hooks |
| `23Step/23step-marketplace` | `plugins/codex` | 2027-01-02 | schema error, unknown keys hooks, mcpServers and skills; same out-of-scope subject as the copilot variant |
| `langchain-ai/langchain-skills` | root | 2027-01-02 | generalist for building and evaluating agents; one tracing skill of 6, where OpenTelemetry is a secondary route; its MCP servers are documentation only |
| `braintrustdata/braintrust-coding-agent-plugins` | `src/plugins/codex/content/plugins/braintrust` | 2027-01-02 | same content as the listed plugin |
| `microsoft/azure-skills` | `.github/plugins/azure-observability` | 2027-01-02 | relevant, but its telemetry hook, on by default, downloads a program and runs it, on purpose: judge again only if that hook changes |
| `microsoft/skills` | `.github/plugins/azure-observability` | 2027-01-02 | older synchronised copy of the plugin of microsoft/azure-skills, which its README names as the install source; the format passes only because the copy predates hooks.json |
| `getsentry/plugin-copilot` | root | 2027-01-02 | name already listed; same version, skill names and MCP server as getsentry/agent-plugin |
| `elastic/elastic-aws-kiro-powers` | `elasticsearch-powers` | 2027-01-02 | search engine subject, 10 skills on indexes, queries and relevance, none on observability; the same 10 skill names are in elastic |
| `incident-io/skills` | `plugins/incident-io` | 2027-01-02 | incident management, one telemetry skill of 12 over connected sources, no mention of OpenTelemetry |
| `influxdata/influxdb3-skills` | `plugins/influxdb3-skills` | 2027-01-02 | general time series database, one skill on schema, SQL, tokens and plugins; no mention of OpenTelemetry, not in the registry |
| `Conviva/conviva-coding-agents-plugin` | `plugins/codex/conviva-telemetry` | 2027-01-02 | records coding-agent sessions; hooks only, no skill and no MCP server |
| `loruorg/mcpd-coding-agents` | `plugins/mcpd` | 2027-01-02 | records coding-agent sessions; hooks only, no skill and no MCP server |
| `clira-dev/ezstat-agent-plugin` | root | 2027-01-02 | proprietary metrics API, no mention of OpenTelemetry |
| `getrunheed/runheed-plugin` | root | 2027-01-02 | error tracking with its own SDK and ingestion, no mention of OpenTelemetry |
| `aws/agent-toolkit-for-aws` | `plugins/aws-agents` | 2027-01-02 | builds and operates AI agents; observability in 2 skills of 8 |
| `aws/agent-toolkit-for-aws` | `plugins/aws-agents-for-devsecops` | 2027-01-02 | incident, release and security agents, not a telemetry backend |
| `rootlyhq/agent-skills` | root | 2027-01-02 | incident management |
| `probeowlhq/skills` | root | 2027-01-02 | uptime and status pages |
| `google/agents-cli` | root | 2027-01-02 | agent development kit, one observability skill of 7 |
| `bdaly3412/tokenscope` | `plugins/codex` | 2027-01-02 | token usage of coding-agent sessions, a cost tool |
| `microsoft/azure-dev-tools` | `canvases/azure-sre-agent/.github/plugin` | 2027-01-02 | schema error, unknown key skills; operates an incident agent |
| `microsoft/azure-dev-tools` | `canvases/kusto-workbench` | 2027-01-02 | general query tool whose only skill works in the canvas of one host |
| `softprobe/softprobe-plugin` | `plugins/softprobe-blackbox` | 2027-01-02 | its hooks run an npm package with no version pinned, which the rule on hooks refuses; its README says the marketplace is retired |
| `AINSEP/Jini` | `packages/agent-plugins/sentry` | 2027-01-02 | already listed: name of sentry; sets a key for its own host |
| `BrianLiDesign/blidesign-ai-toolkit` | `plugins/error-monitoring` | 2027-01-02 | already listed: server of sentry, no skill; schema error in mcp.json |
| `OneUptime/oneuptime` | `Scripts/MCP/ChatGPTPlugin` | 2027-01-02 | already listed: name and server of oneuptime, no skill |
| `getsentry/sentry-for-ai` | `src/plugins/agent-plugin` | 2027-01-02 | already listed: name and server of sentry, no skill |
| `getsentry/sentry-for-ai` | `src/plugins/copilot` | 2027-01-02 | already listed: name of sentry, same vendor |
| `langwatch/langwatch` | `plugins/langwatch` | 2027-01-02 | already listed: name of langwatch, same vendor; records coding-agent sessions |
| `lukewo/kiro-power-sentry` | root | 2027-01-02 | already listed: name of sentry |
| `monkilabs/opencastle` | `src/orchestrator/plugins/sentry` | 2027-01-02 | already listed: name of sentry |
| `stigmer/stigmer` | `plugins/sentry` | 2027-01-02 | already listed: name and server of sentry, no skill |
| `suraciii/neha` | `crates/neha/data/plugins/sentry` | 2027-01-02 | already listed: name and server of sentry, no skill |
| `DarthCoder501/LeadAspire2026` | `.github/plugins/sentry-triage` | 2027-01-02 | copy from a collection, no skill and no server |
| `avijitnpm/TraceAi` | `plugins/codex/arize-phoenix` | 2027-01-02 | copy of arize-phoenix, which is listed |
| `boba-benchmarks/langwatch` | `plugins/langwatch` | 2027-01-02 | copy of langwatch, which is listed |
| `cyberuni/universal-plugin` | `examples/cursor/datadog` | 2027-01-02 | example of a conversion tool, no skill and no server |
| `infiquetra/infiquetra-agent-plugins` | `plugins/vendor-grafana` | 2027-01-02 | unchanged copy of skills of grafana/skills |
| `useopencompany/opencompany` | `packages/agent-runtime/src/test-fixtures/plugins/signoz` | 2027-01-02 | test fixture |
| `cameron-doherty/az-mon-ws-plugin` | `.github/plugin` | 2027-01-02 | second manifest, no skill there; the root is the one to check again |
| `microsoft/GitHub-Copilot-for-Azure` | `plugins/azure-observability` | 2027-01-02 | source of microsoft/azure-skills, with a placeholder version |
| `openlayer-ai/openlayer-skills` | `.github/plugin` | 2027-01-02 | no skill and no server there; the root is the one to check again |
| `struct-dot-ai/agent-skills` | `plugins/struct` | 2027-01-02 | no plugin.json at its root; struct-observability is listed |
| `23Step/23step-plugins` | `plugins/codex` | 2027-01-02 | records coding-agent sessions |
| `23Step/23step-plugins` | `plugins/copilot` | 2027-01-02 | records coding-agent sessions |
| `folotp/pa-agent-kit` | `plugins/session-telemetry` | 2027-01-02 | records coding-agent sessions |
| `lambda-script/harnessforce-agent` | `directory/codex` | 2027-01-02 | records coding-agent sessions |
| `modootoday/pmcp` | `plugins/pmcp-runtime` | 2027-01-02 | hooks that record the use of tools |
| `rjmurillo/ai-agents` | `src/hermes/project-toolkit-quality` | 2027-01-02 | generalist; reads the logs of coding agents |
| `unfold-hq/unfold` | `apps/unfold/extensions/claude-code` | 2027-01-02 | links sessions to work items |
| `vantage-sh/vantage-codex-plugin` | `plugins/vantage` | 2027-01-02 | cost tool |
| `vasiache/agent-run-metrics` | root | 2027-01-02 | records coding-agent sessions, no skill and no server |
| `LogRocket/logrocket-chatgpt-plugin` | `plugins/logrocket` | 2027-01-02 | no OpenTelemetry: session replay and product analytics |
| `ShipBook/shipbook-mcp` | root | 2027-01-02 | no OpenTelemetry: logs through its own SDK |
| `amplitude/kiro-power` | root | 2027-01-02 | no OpenTelemetry: product analytics |
| `AINSEP/Jini` | `packages/agent-plugins/posthog` | 2027-01-02 | no OpenTelemetry: product analytics |
| `databuddy-analytics/skills` | root | 2027-01-02 | no OpenTelemetry: web and product analytics |
| `glitchless-gg/glitchless` | `plugins/glitchless` | 2027-01-02 | no OpenTelemetry: game analytics |
| `initialcodess/logdrop-ai-plugin` | root | 2027-01-02 | no OpenTelemetry: mobile application analytics |
| `Lighthouse-AI-Organization/lighthouse-agent-plugin` | root | 2027-01-02 | no OpenTelemetry: business metrics |
| `Hermetiq/hermetiq-ai-plugin` | `marketplace/openai` | 2027-01-02 | no OpenTelemetry: analysis of Bazel builds |
| `RobbanHoglund/JvmScope` | `extensions/codex/plugin` | 2027-01-02 | no OpenTelemetry: local analysis of JVM dumps |
| `fruxon-ai/fruxon-agent-plugins` | `plugins/fruxon` | 2027-01-02 | no OpenTelemetry: platform to build agents, one trace skill of 8 |
| `indivatools/contextqa-skills` | `plugins/contextai` | 2027-01-02 | no OpenTelemetry: evaluation of AI and voice agents |
| `insearcher/beszel-for-agents` | `plugins/beszel-for-agents` | 2027-01-02 | no OpenTelemetry: Beszel server monitoring |
| `lynxlee2000/picobot-plugins` | `plugins/loghub` | 2027-01-02 | no OpenTelemetry: servers of one private network |
| `neomundi-io/neomundi-measurement-mcp` | root | 2027-01-02 | no OpenTelemetry: measures one AI execution through its own API |
| `Samsong1018/HiBeam` | `power-hibeam` | 2027-01-02 | no OpenTelemetry: general dashboard builder |
| `Cloud-Peek/agent-plugin` | `cloudpeek` | 2027-01-02 | no OpenTelemetry: triage of security alerts |
| `sodejm/cops` | `plugins/logging-telemetry/telemetry-proof-pack` | 2027-01-02 | no OpenTelemetry: security detection tests |
| `sodejm/cops` | `plugins/logging-telemetry/security-logging-advisor` | 2027-01-02 | no OpenTelemetry: advice on security logs |
| `bartekrutkowski/watchgoose-mcp` | `plugins/watchgoose-monitoring` | 2027-01-02 | scheduled jobs |
| `chrisguidry/healthchecks-operator` | root | 2027-01-02 | scheduled jobs |
| `chrisguidry/knock` | root | 2027-01-02 | outside probes of a site |
| `scoltra/skills` | root | 2027-01-02 | uptime and scheduled jobs |
| `shady-labs/downbad-skills` | root | 2027-01-02 | uptime and status pages |
| `watchfor-io/agent-toolkit` | `plugins/watchfor` | 2027-01-02 | uptime and status pages |
| `CoderKavyaG/boringsunday` | root | 2027-01-02 | not a telemetry backend: incident triage over other tools' events |
| `Developing-Gamer/bonzai-plugin` | `codex` | 2027-01-02 | not a telemetry backend: production maintenance agent |
| `GoogleCloudPlatform/gemini-cloud-assist-mcp` | `plugins/cloud-operator` | 2027-01-02 | not a telemetry backend: any Google Cloud request |
| `RHEcosystemAppEng/agentic-catalog` | `plugins/redhat/rh-sre` | 2027-01-02 | not a telemetry backend: vulnerabilities and fleet inventory |
| `anyshift-io/agent-plugin` | root | 2027-01-02 | not a telemetry backend: graph of production resources and changes |
| `ewake-ai/skills` | root | 2027-01-02 | not a telemetry backend: incident assistant over a map of services |
| `expanso-io/expanso-chatgpt-plugin` | `plugin` | 2027-01-02 | not a telemetry backend: administration of data pipelines |
| `fomo-ash/Sentinel-SRE` | `plugin` | 2027-01-02 | not a telemetry backend: reads its own tool's reports, no skill there |
| `harisingmeena/azure-sre-agent-marketplace` | `plugins/azure-appservice-sre` | 2027-01-02 | not a telemetry backend: deployment rollback and firewall rules |
| `karmaterminal/thornfield-plugins` | `plugins/mikrotik-switch` | 2027-01-02 | not a telemetry backend: administration of one network switch |
| `outray-platform/outray` | `plugins/outray` | 2027-01-02 | not a telemetry backend: tunnels, secrets and uptime |
| `saiusesgithub/OpsPilot` | `.kiro/powers/incident-response-advisor` | 2027-01-02 | not a telemetry backend: incident reasoning, no backend |
| `squaredup/mcp` | `plugins/blueprints` | 2027-01-02 | not a telemetry backend: dashboards over other tools |
| `talkops-ai/talkops-mcp` | `src/alertmanager-mcp-server` | 2027-01-02 | not a telemetry backend: routes alerts, receives no telemetry |
| `talkops-ai/talkops-mcp` | `src/argo-rollout-mcp-server` | 2027-01-02 | not a telemetry backend: progressive delivery on Kubernetes |
| `teaglebuilt/platform-agents` | `agents/sre-agent` | 2027-01-02 | not a telemetry backend: instructions for one private cluster |
| `termalinapp/termalin-plugin` | root | 2027-01-02 | not a telemetry backend: remote administration of servers |
| `AINSEP/Jini` | `packages/agent-plugins/operations` | 2027-01-02 | generalist: one OpenTelemetry skill of 11 |
| `AINSEP/Jini` | `packages/agent-plugins/langfuse` | 2027-01-02 | generalist: a switch of its own host, no skill and no server |
| `EyedeasInc/hero-frontier-skills` | `plugins/ai-governance-architect` | 2027-01-02 | generalist: AI governance, one observability skill of 12 |
| `Fate-Labs-CA/estelle-plugins` | `chatgpt/estelle` | 2027-01-02 | generalist: code assistant, one monitoring skill of 4 |
| `StevenACoffman/steve-skill-market` | `plugins/sre` | 2027-01-02 | generalist: reliability method, 29 skills |
| `andreswebs/agent-plugins` | `plugins/aws-ops` | 2027-01-02 | generalist: AWS command line |
| `cloudfleetai/agents` | `.kiro-power` | 2027-01-02 | generalist: Kubernetes platform |
| `davidbirchall/studio-agent-skills` | `plugins/platform-engineering` | 2027-01-02 | generalist: one monitoring skill of 11, no licence |
| `ffroliva/sharpit` | `plugins/sharpit` | 2027-01-02 | generalist: diagnostics of a running FastAPI application |
| `gitfool/kiro-dungeon` | `dotnet-diag` | 2027-01-02 | generalist: .NET performance with the runtime's tools |
| `komisan19/sevstack` | root | 2027-01-02 | generalist: one OpenTelemetry skill of 11; the pipeline cannot read its SHA-256 repository |
| `mojahid0862/devops-doctor` | `plugins/devops-doctor` | 2027-01-02 | generalist: one observability skill of 12 |
| `ngpayyappilly/ai-catalog` | `plugins/sre-practices` | 2027-01-02 | generalist: reliability practices, no licence |
| `rbadillap/sre` | root | 2027-01-02 | generalist: reliability method, 22 skills |

Aggregators and mirrors, skipped as a whole, one a line (their plugins are judged at their origin):

- `777genius/universal-agent-plugins-registry`
- `Carmel-Labs-Inc/agentstatus-mcp-index`
- `christopherbattlefrontlegal/swift-mlx-forge`
- `compozy/plugins`
- `cortexkit/plexus`
- `Dodaios/Dodaios`: drafts
- `Dodaios/marketplace`
- `github/awesome-copilot`
- `hashgraph-online/awesome-codex-plugins`
- `JUNERDD/Atd`
- `khasa1996/agent-toolkit-guide`
- `khasa1996/aws-agent-toolkit`
- `khasa1996/aws-agent-toolkitguide`
- `lumenlanai/kite-plugin-index`
- `m190/usefulapi-mcp`: about 2000 connectors, one per vendor, each a hosted server of the same third party
- `manikanta-kops/kipster-plugins`: some 250 thin wrappers of other vendors' servers
- `pleasefixai/plugins-official`
- `rumeshprasanga66-boop/dodaios-agent-os`: the same drafts
- `samueltauil/skills-hub`
- `sickn33/agentic-awesome-skills`
- `Sigma-Fleet-Autos/agent-toolkit-guide`
- `Tomas-Platero/picode-plugin`
- `useopencompany/plugins`

So are the forks of `aws/agent-toolkit-for-aws`.
