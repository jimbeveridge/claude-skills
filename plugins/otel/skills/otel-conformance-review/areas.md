# Area catalog

Each area has a `key`, the docs a reviewer reads, and a `focus` checklist.
Copy them into the workflow `args.areas`, then **rewrite `focus` to name the
codebase's real files and call sites**. A generic focus makes a generic,
mostly refutable review.

Default round 1: `errors`, `trace-vs-log`, `http`, `db`, `attributes`, `sdk`. Round 2 picks
from the rest. Include an area only if the code produces that kind of
telemetry.

URLs were correct as of 2026-11. If a page 404s, the reviewer should find its
successor from https://opentelemetry.io/docs/specs/semconv/ and say so.

## Language doc roots (pick ONE, plus the neutral specs)

| Language | SDK docs | Zero-code / agent |
|---|---|---|
| JavaScript / Node | https://opentelemetry.io/docs/languages/js/ | https://opentelemetry.io/docs/zero-code/js/ |
| Python | https://opentelemetry.io/docs/languages/python/ | https://opentelemetry.io/docs/zero-code/python/ |
| Java / Kotlin | https://opentelemetry.io/docs/languages/java/ | https://opentelemetry.io/docs/zero-code/java/ |
| Go | https://opentelemetry.io/docs/languages/go/ | — |
| .NET | https://opentelemetry.io/docs/languages/dotnet/ | https://opentelemetry.io/docs/zero-code/dotnet/ |
| Ruby | https://opentelemetry.io/docs/languages/ruby/ | — |
| PHP | https://opentelemetry.io/docs/languages/php/ | https://opentelemetry.io/docs/zero-code/php/ |
| Rust | https://opentelemetry.io/docs/languages/rust/ | — |

Useful sub-pages under each SDK root: `getting-started/`, `instrumentation/`,
`exporters/`, `resources/`, `sampling/`, `propagation/`. Not every language
has every page.

Always out of scope unless the codebase uses them: other languages, the
browser SDK (unless reviewing a browser app), the Collector (unless the code
exports to one, in which case add an area), Kubernetes/Operator, eBPF, the
demo app, and cloud providers other than the one deployed to.

---

## `errors`: Error recording and span status

Docs:
- https://opentelemetry.io/docs/specs/semconv/general/recording-errors/
- https://opentelemetry.io/docs/specs/semconv/exceptions/exceptions-spans/
- https://opentelemetry.io/docs/specs/semconv/exceptions/exceptions-logs/
- https://opentelemetry.io/docs/specs/otel/trace/api/#set-status
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/error/
- https://opentelemetry.io/docs/specs/semconv/http/http-spans/ (status mapping section only)

Focus, at every span-producing site:
- When is status set to ERROR, and when is it left UNSET? Is `Ok` ever set
  (instrumentation should essentially never set it)?
- Is `error.type` set whenever status is ERROR, with low cardinality (class
  name or code, never a message)? Is there an `_OTHER` fallback for non-error
  throws?
- What order does `error.type` use? The useful order is:
  1. the protocol's status (the gRPC status name, the HTTP status code);
  2. without one, a domain category such as `timeout`, `network_error` or
     `malformed` (semconv's own examples include `timeout`);
  3. the exception class only as the last resort.
  A class-first fallback (`TypeError`, `AbortError`) hides what went wrong.
  The class is not lost anyway when the span also records an exception, since
  it lands in `exception.type`.
- Is a status description set, and does it follow the project's recorded
  per-environment decision? (Production: no free text unless scrubbed. Off
  production, raw text with secrets always redacted is a legitimate choice;
  check that DB bound params are dropped, not scrubbed, and that the driver
  `cause` survives.)
- Are exceptions recorded as span events, as log records, or both? The span
  event form is deprecated in favour of logs. Does any event copy free text
  (a message body) that could carry PII?
- Are handled, expected and retried errors kept off the operation's span? This
  covers 4xx refusals, retries that later succeed, transient DB errors,
  best-effort side effects, and exporter or breaker failures.
- Is the same failure recorded more than once up the stack? The rule is once,
  where it is handled.
- Are classified failures treated consistently across jobs and handlers?

## `trace-vs-log`: When to trace and when to log

Docs:
- https://opentelemetry.io/docs/concepts/signals/traces/
- https://opentelemetry.io/docs/concepts/signals/logs/
- https://opentelemetry.io/docs/specs/otel/logs/
- https://opentelemetry.io/docs/specs/otel/logs/data-model/
- https://opentelemetry.io/docs/specs/semconv/general/events/
- https://opentelemetry.io/docs/specs/semconv/general/recording-errors/
- `<language root>/instrumentation/`

Focus:
- Derive the guidance on span vs span attribute vs span event vs log record vs
  both. The answer depends on the backend's storage model, so establish it
  first.
  - **Separate stores** (a trace store plus a log store): keep span attributes
    to low-cardinality, queryable dimensions; free text and unbounded detail
    go to log records or event payloads.
  - **Unified wide-event store** (spans and logs together, any field cheap to
    query): rich span attributes become a valid option. A log line that
    exactly duplicates a span is waste. A project that already splits detail
    into logs is not wrong; do not recommend migrating it for the backend's
    sake alone.
  - **Both, or a migration planned**: say which one the rule is written for.
  See the `attributes` area on cardinality.
- Compare it with what the code does and what the project's logging doc says.
- Check log/trace correlation: are trace_id, span_id and flags on every line
  inside a span? Are vendor trace keys right?
- If log lines are suppressed or deduplicated because a span "covers" them,
  diff the line's fields against the span's attributes, field by field. A
  field on the line but not on the span is lost.
- Background work: does a job outliving its trigger get its own root span?
  Are its log lines inside a span?

Extra deliverable: `proposedRuleText`, a short decision table for the logging
doc plus a source comment. The main model must reconcile it with the
project's existing logging rules (see SKILL.md).

## `http`: HTTP server and client spans, propagation

Docs:
- https://opentelemetry.io/docs/specs/semconv/http/http-spans/
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/http/
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/url/
- https://opentelemetry.io/docs/concepts/context-propagation/
- https://opentelemetry.io/docs/specs/otel/context/api-propagators/
- https://opentelemetry.io/docs/specs/otel/trace/api/#spankind

Focus:
- **SERVER span.** The name is `{method} {http.route}` and never the raw path,
  including at span *creation* and on unmatched routes. Unknown methods become
  `_OTHER`. Check the Required attributes `url.path` and `url.scheme`;
  `url.query` (redacted); and the Recommended `client.address` (trusted hop,
  not the raw XFF), `user_agent.original` and `server.address`. 5xx = ERROR,
  4xx = UNSET.
- **CLIENT spans.** Name and `url.full` (no credentials, scrubbed),
  `server.address`/`port`, 4xx = ERROR (any carve-out documented), and
  `error.type` = the status code string or a component identifier.
- **Propagation.** Is inbound `traceparent` accepted on public endpoints, and is
  that a documented, accepted risk? Is context injected outbound, and only to
  first-party hosts? Is there dead inject code that the docs describe as live?
- **Platform.** On a platform that fronts requests (a serverless platform or a
  load balancer), do server spans join the platform's request trace?

## `db`: Database client spans

Docs:
- https://opentelemetry.io/docs/specs/semconv/database/database-spans/
- https://opentelemetry.io/docs/specs/semconv/database/sql/
- the system page: `https://opentelemetry.io/docs/specs/semconv/database/<mysql|postgresql|mssql|mongodb|redis|...>/`
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/db/
- https://opentelemetry.io/docs/specs/semconv/general/recording-errors/

Focus:
- **Span name**: `db.query.summary`, `{db.operation.name} {target}` or the bare
  operation.
- **`db.system.name`, `db.namespace` and `server.address`/`port`.** Each is set
  if it is known without a network call.
- **`db.collection.name`.** Conditionally Required. Parsed from query text, it
  SHOULD only be set when the query names exactly one collection. A hand-rolled
  "one regex per verb" table parser almost always misses something (a plain
  single-table SELECT is the usual gap). The right shape is one parse feeding
  both `db.query.summary` and `db.collection.name`: collect the distinct tables
  from FROM/JOIN/INTO/UPDATE, set the collection only when there is exactly
  one, and treat a comma list (`FROM a, b`) and a subquery over another table as
  multi-table. A subquery over the SAME table is still one collection.
- **Operation-name parsing**: CTEs (`WITH`), comments, `BEGIN`/`COMMIT`.
- **`db.query.text`.** It is parameterized with no literals (PII), and there is
  a size limit (a SHOULD).
- **Failures**: `db.response.status_code` plus `error.type` from the vendor
  code, not a generic exception class. Set `db.response.status_code` only when
  the database returned a code, which in practice means only on failure, and
  never as a placeholder such as `0` on success. Watch for drivers that put a
  NEGATIVE OS errno on connection errors (mysql2 does, next to a readable
  `code` such as `ECONNREFUSED`): a raw errno used without a `> 0` check
  becomes a wrong status code. Fall back to the driver's string code.
- **Parse cost.** Summary, collection and text are derived from the same SQL
  on every query. Check that the parse runs once per statement (memoized, with
  a bounded cache and a key-length cap) and only when telemetry is on.
- **Transactions and retries.** Is there a span per attempt? A retried error
  belongs on the attempt, not the operation.
- **Volume.** A span per query, whether query log lines duplicate spans, and
  whether timing includes pool-acquire wait.

## `attributes`: Attribute naming, identity and span classification

Docs:
- https://opentelemetry.io/docs/specs/semconv/general/naming/
- https://opentelemetry.io/docs/specs/semconv/general/attribute-requirement-level/
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/ (the index; open the namespaces the code uses)
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/user/
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/enduser/

Focus:
- **Custom keys where a standard key exists.** Each app-namespaced key
  (`exampleapp.*`) that duplicates a registry key is a finding. Typical pairs
  are a row id versus `messaging.message.id`, a table name versus
  `db.collection.name`, a host versus `server.address`, and an error code
  versus `error.type` or `db.response.status_code`. Two less obvious pairs:
  - A custom "which vendor / which call" pair on every outbound span
    (`exampleapp.external.service` / `.operation`) duplicates the span name
    plus `server.address`, `rpc.method`, `messaging.*` or `gen_ai.*`.
  - A custom result enum (`exampleapp.external.outcome`: ok, timeout,
    rate_limited, …) is usually a coarse bucketing of
    `http.response.status_code` / `rpc.status_code`. Whether `error.type` is
    present already says success or failure, and the exact code is more
    precise than the bucket. Check for bucket names that are wrong for some
    transports (an `http_error` bucket on gRPC calls).
  Keep custom keys for facts with no standard name, inside the app's own
  namespace, never squatting in a standard one. Before calling a key a
  duplicate, compare definitions (per system: `db.response.status_code` is
  the errno on MySQL, SQLSTATE on PostgreSQL; `db.response.returned_rows` is
  rows read, not rows written). Also flag keys that are derivable from
  another key on the span, and ids copied onto child spans that the parent
  or trace already carries. A readable alias of a coded value is the
  developer's call: report it as a question, not a defect.
- **Redundancy is per signal.** Removing a key from spans does not mean
  removing it from the log line or the metric. A bounded outcome bucket is a
  good metric label and a useful log field even when the span no longer
  needs it. Recommend the removal for the signal where it is redundant, and
  say what stays elsewhere.
- **Different axes are not redundant.** Before calling a custom key a
  duplicate of a standard one, find a value pair where they disagree. For
  example, a custom "why this process runs" key (dev server, unit tests,
  CLI, e2e, deployed) and `deployment.environment.name` (staging,
  production) look alike, but an e2e runner targeting staging has both, with
  different values. Folding test tiers into `deployment.environment.name`
  misuses it, since a test run is not a deployment. A custom key with no
  standard equivalent is correct, and as a resource attribute it costs
  nothing per span.
- **Classification by standard attributes alone.** Trace viewers and
  pipelines sort spans into streams by the identifying attribute of each
  namespace, in roughly this order:
  1. `gen_ai.*`
  2. `messaging.system.name`
  3. `rpc.system.name`
  4. CLIENT + `db.system.name`
  5. SERVER + `http.request.method`
  6. CLIENT + `http.request.method`
  7. everything else

  Build the matrix of span name × kind × identifying attribute and check two
  things:
  - Every span that IS one of those operations carries its identifier. A
    vendor email send with only `http.*` is invisible as messaging.
  - No span that is NOT that operation carries it. For example, a boot or
    connect span that sets `db.system.name` lands in the database stream. Put
    such facts under the app namespace, or rely on the span kind.
  Namespaces legitimately stack on one CLIENT span (HTTP plus gen_ai, HTTP
  plus messaging, gRPC plus messaging); say which one wins.
- **Identity.** `enduser.id` is the authenticated actor making the request.
  `user.id` is the user the operation is about, such as an email's recipient.
  An invite span can carry both, and they must not be conflated. Prefer an id
  passed in from the caller to a database lookup made only for telemetry. If
  a lookup is the stopgap, it runs only when telemetry is on, never fails the
  operation, and is tracked as debt.
- **Vendor error codes.** `error.type` follows one rule across every external
  call (status code, then error class). A vendor's own numeric code (an
  email API's `ErrorCode`, a payment decline code) is a separate,
  app-namespaced attribute. It does not replace `error.type` for one
  integration.
- **Cardinality is the design axis.** Semconv favours low-cardinality
  values (enums, hosts, ports, system names, operation names, status codes,
  templated routes and summaries) because backends store them cheaply.
  Columnar formats such as Parquet dictionary-encode a repeated value, so a
  column with a few distinct values costs close to nothing per span.
  Consequences for the review:
  - A Recommended low-cardinality attribute is never "waste" because its
    value rarely changes. `server.address`, `server.port`,
    `db.system.name` and `messaging.system.name` all stay. Do not recommend
    dropping one for being constant.
  - Where a convention offers both a low-cardinality form and a
    high-cardinality form, check the low one is present:
    - `http.route` versus `url.path`;
    - `db.query.summary` versus `db.query.text`;
    - `messaging.destination.template` versus `messaging.destination.name`.
  - Span NAMES must be low-cardinality (the spec says so). An id or raw path
    in a name is a finding.
  - High-cardinality values are allowed where the convention defines them
    (ids, `url.full`, `db.query.text`), but should be bounded (capped,
    templated, scrubbed). Unbounded free text has no attribute home at all.
  - This may also settle span versus log, but only for the backend in use.
    In a backend that stores spans and logs separately (a trace store plus a
    log store, each with its own limits and pricing), a span is a timed
    operation described by a small set of mostly low-cardinality, queryable
    dimensions. Free text, per-item detail and unbounded payloads then fit a
    log record (or a span event carrying a fixed name) better than a span
    attribute. A wide-event backend that stores spans and logs together and
    queries any field cheaply (Honeycomb is the usual example) makes the
    opposite style viable: the log's fields can go straight on the span. It
    permits that; it does not require it. An existing, working split is not
    a finding just because the backend would also support the other style.
    Report the observation, not a hard rule, and name the backend it
    assumes; the `trace-vs-log` area owns the decision.
- **Registry and strict mode.** Does the code keep a list of every key it
  emits, with type and cardinality, and can tests fail on an unregistered
  key? If not, recommend one. If so, check new keys are in it.

## `sdk`: SDK setup, resources, sampling, export

Docs:
- `<language root>/getting-started/`, `instrumentation/`, `exporters/`, `resources/`, `sampling/`
- https://opentelemetry.io/docs/concepts/sampling/
- https://opentelemetry.io/docs/specs/semconv/resource/ (service.*)
- https://opentelemetry.io/docs/specs/semconv/resource/cloud/
- the platform page, e.g. `https://opentelemetry.io/docs/specs/semconv/resource/cloud-provider/<gcp|aws|azure>/…`, https://opentelemetry.io/docs/specs/semconv/resource/faas/, https://opentelemetry.io/docs/specs/semconv/resource/k8s/
- https://opentelemetry.io/docs/specs/otel/configuration/sdk-environment-variables/
- https://opentelemetry.io/docs/specs/otel/protocol/exporter/

Focus:
- **Wiring**: auto/`NodeSDK`-style or manual, and whether a manual deviation is
  justified (for example, avoiding double instrumentation from libraries that
  call the API).
- **Lost features**: resource detectors, `OTEL_*` env vars (silently ignored is
  a finding; document it at least), and custom env names squatting in the
  `OTEL_` namespace.
- **Resource**: `service.name`; `service.instance.id` MUST be unique per process,
  so check that a "run id" shared by workers is not being used; `service.version`
  from a build SHA, not a runtime `git` spawn; `deployment.environment.name`;
  the cloud and faas attributes for the platform.
- **Sampler**: parent-based versus always-on, and how an upstream unsampled
  flag is handled.
- **Processor and export**: batch versus simple; serverless flushing (CPU
  throttled after the response); bounded flush timeouts; queue-overflow
  visibility; shutdown on SIGTERM.

---

## Round-2 areas

### `metrics`: Metric names, units, instruments
- https://opentelemetry.io/docs/specs/semconv/general/metrics/
- https://opentelemetry.io/docs/specs/otel/metrics/supplementary-guidelines/
- https://opentelemetry.io/docs/specs/semconv/http/http-metrics/
- https://opentelemetry.io/docs/specs/semconv/database/database-metrics/
- `<language root>/instrumentation/` (metrics section)

Focus: naming (dotted, no unit suffix in the OTel name), UCUM units,
instrument choice (counter, up-down counter, histogram, gauge), attribute
cardinality, histogram buckets, and how a Prometheus bridge maps names.

### `genai`: LLM / generative-AI calls
- https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-spans/
- https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-metrics/
- https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-events/

Focus: span name `{gen_ai.operation.name} {gen_ai.request.model}`;
`gen_ai.provider.name` (or the older `gen_ai.system`); token usage attributes;
prompt and completion content capture is opt-in (PII); `error.type`. All of
it is Development status.

### `messaging`: Queues, pub/sub, task queues, outbound message vendors
- https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/
- https://opentelemetry.io/docs/specs/semconv/registry/attributes/messaging/
- the system page under `https://opentelemetry.io/docs/specs/semconv/messaging/`

**Include this area even when the code has no "messaging" library.** Three
shapes count, and a scoping pass that greps for Kafka or Pub/Sub misses all of
them:
- an outbound message vendor reached over HTTP: email (Postmark, SendGrid,
  Mailgun), SMS, push, realtime pub/sub;
- an in-app durable queue: an outbox table, a delivery ledger drained by a
  task queue or timer, a jobs table;
- a cloud task queue (Cloud Tasks, SQS) used to schedule work.

Focus:
- **Vendor HTTP send.** Its CLIENT span keeps the HTTP attributes and adds
  `messaging.system.name` (the vendor), `messaging.operation.type=send` and
  `messaging.message.id` (the vendor's message id, on success). Do not copy
  attribute lists written for a different transport: an HTTPS API is not
  `network.protocol.name=smtp`, and `messaging.message.envelope.size` is
  wrong when the vendor renders the message server-side and the code never
  sees its size. Only the send gets messaging attributes; a search or status
  lookup on the same vendor stays a plain HTTP client span.
- **In-app queue.** The enqueue is PRODUCER `send {destination}` and the
  worker that handles one row is CONSUMER `process {destination}`. Both carry
  `messaging.system.name` (an app-namespaced value such as `exampleapp.outbox`),
  `messaging.destination.name` (the table or queue) and
  `messaging.message.id` = the row id. When the consumer runs in a different
  trace (a timer, a task queue), the shared message id (or a span link) is the
  only join, so check that both sides carry the same value. A custom
  `exampleapp.delivery_id` that duplicates the message id should go.
- **Do not force the convention.** A wrapper whose underlying adapter is a
  queue in one configuration and an in-memory fake in another is not a
  producer; leave it INTERNAL and let the real producer span inside it carry
  the attributes. Likewise a generic timer or cron dispatcher whose transport
  differs between environments. Semconv has no job/cron convention: an
  INTERNAL span with app-namespaced keys is correct, and better than a
  misleading standard attribute.
- **Batches**: links versus parent-child for batch consumers;
  `messaging.batch.message_count`.
- **Context**: is context carried in message headers or attributes, or only
  by message id?
- **Recipients**: `messaging.destination.name` is the queue, never the
  recipient address (PII, and unbounded cardinality).

### `rpc`: gRPC and other RPC
- https://opentelemetry.io/docs/specs/semconv/rpc/rpc-spans/
- https://opentelemetry.io/docs/specs/semconv/rpc/grpc/

Focus: `rpc.system`/`service`/`method`, the status code mapping, and which
gRPC codes count as errors on client versus server.

### `faas`: Function / serverless invocations
- https://opentelemetry.io/docs/specs/semconv/faas/faas-spans/

Focus: trigger type, cold start, and invocation id, for code running as a
function (rather than as a server on a serverless platform).
