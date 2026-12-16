# otel

Three skills for adding OpenTelemetry to a codebase and keeping it correct.

| Skill | Use it to |
|---|---|
| `adding-otel-instrumentation` | Add traces, metrics and logs to a codebase that has none, or extend partial instrumentation. It decides where each signal goes in each environment (desktop, CI, staging, production), captures crashes, worker deaths and diagnostic dumps, and wires export to a backend such as Google Cloud, Honeycomb, Grafana, Datadog or a Collector. |
| `deciding-otel-attributes` | Choose an attribute key: a semantic-convention key or a custom, app-namespaced one. It also decides what error text (exception messages, span status descriptions, database and vendor errors) a span may carry in each environment, so secrets and personal data stay out. |
| `otel-conformance-review` | Compare a codebase's tracing, logging and metrics against the opentelemetry.io documentation and semantic conventions, and produce a prioritized report of what to change. Each finding quotes both the spec and the code, and a second pass tries to refute it. Run it only when you ask for it by name. |

## Install

```
/plugin marketplace add jimbeveridge/claude-skills
/plugin install otel@jimbeveridge-skills
```

Then, for example: *"Add OpenTelemetry tracing to this service"*, or *"Run an OTel conformance review of this repo."*

## Requirements

- Claude Code. `otel-conformance-review` runs as a multi-agent workflow and fetches pages from opentelemetry.io; it costs noticeably more tokens than the other two.

## Data handling

The skills read your code. `otel-conformance-review` fetches public documentation pages from opentelemetry.io. Nothing from your codebase is sent anywhere beyond the normal Claude Code session.

## License

MIT. Each skill folder has its own `LICENSE`. The skills refer to the OpenTelemetry documentation (CC BY 4.0) and semantic conventions (Apache 2.0) by link and reproduce no text from them. OpenTelemetry is a trademark of The Linux Foundation; this plugin is not affiliated with or endorsed by the OpenTelemetry project.
