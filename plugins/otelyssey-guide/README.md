# otelyssey-guide

A guide to the [otelyssey](https://github.com/using-system/otelyssey) marketplace that has looked at your code.

Ask your agent, in your project:

```text
Which observability plugins fit this project?
```

It looks at your languages, the OpenTelemetry already there, your Collector's configuration and your backend. Then it
names two or three plugins at most, why each one fits, what it needs, and the command that installs it in your agent.
When nothing fits, it says so.

- **Your project is not sent to otelyssey.** Your own agent makes the comparison: it downloads the whole catalogue, then
  the file of each plugin it would keep.
- **It does not look for secrets.** The name of a variable is enough; `.env` and configuration files stay closed.
- **Nothing is installed without your yes.**
- **One skill, nothing else**: no hook, no server, no script.

The maintainer of otelyssey also wrote this guide and two of the listed plugins, `oddyssey` and `vllm-on-tap`. They get
no preference, and the guide says so when it names one.

## Install

Claude Code:

```text
claude plugin marketplace add using-system/otelyssey
claude plugin install otelyssey-guide@otelyssey
```
