---
name: adding-otel-instrumentation
description: Use when adding OpenTelemetry (traces, metrics or logs) to an existing codebase that does not have it, extending partial instrumentation to new signals or environments, capturing crashes, worker deaths and stack or diagnostic dumps (Node.js reports, test-runner unhandled errors), or wiring OTel export to a cloud backend (Google Cloud Trace / Cloud Monitoring, Honeycomb, Grafana, Datadog, a Collector) or to local developer tooling.
---

# Adding OpenTelemetry instrumentation

## Overview

The plumbing is the easy part. What goes wrong is **shape** (span names and
attributes that a later conformance pass rewrites) and **the platform**
(export that silently stalls, gets refused, or costs every request a round
trip). Settle both before the first span; then build behind a seam that costs
nothing when off.

## 1. Decide first, write it down (ask the team)

These answers change the design. Ask the ones you can't read from the repo,
each with a recommended answer, and record the result in the design doc.

1. **Where does each signal go, per environment?** Desktop, CI, staging,
   production. On platforms with a log agent (Cloud Run, GKE, Fluent Bit),
   logs usually stay JSON on stdout with trace ids added; only traces and
   metrics go over OTLP.
2. **What reads today's log lines?** Alerts, Error Reporting, log sinks,
   dashboards. Nothing may stop printing until its span carries the same
   fields, and ERROR+ keeps printing.
3. **Is the trace backend a split trace/log store or a wide-event store?**
   That decides the **span-or-log rule**: facts as span attributes, a message
   as a log record emitted inside the active span (it carries the span's
   `trace_id`/`span_id`), never a new span event. Write the rule in the
   logging doc. OpenTelemetry is deprecating the span-event API
   (`Span.AddEvent`, `Span.RecordException`) in favour of correlated log
   records ([blog, 2026-03-17](https://opentelemetry.io/blog/2026/deprecating-span-events/),
   OTEP 4430). Existing span-event data stays valid OTLP, so don't rip it out
   in a hurry, but don't build a log-to-span-event bridge or new tooling that
   reads only span events. A wide-event backend that shows a span's log
   records in its trace view needs no events.
4. **Billing and CPU model** (request-billed serverless vs always-on) and
   **cold-start sensitivity**: these decide the flush policy and whether the
   SDK may load at boot. **Before answering this or writing any
   infrastructure, flush or sampler code, read `platforms.md` in this
   directory** for the section matching each platform the project deploys to.
5. **Error text and PII per environment.** Before deciding, read
   `error-text.md` in the `deciding-otel-attributes` skill directory.
6. **Per test tier:** what each tier records, and which tier is timing
   sensitive (a race-condition tier must not pay synchronous I/O per query).
7. **Who flips the cloud switch, and when.**
8. **Where may the data live?** Vendor region (EU endpoints) and agreements
   come before the first export. PII already in today's logs is an existing
   problem: don't carry it into the new backend.

## 2. Fix the vocabulary before the first span

Most rework comes from shape, so the first span written must already:
- use semantic-convention names (look them up in the registry for the pinned
  semconv version; never from memory);
- have a low-cardinality name: `{METHOD} {route template}` (rename once the
  route is known; never the raw path), `{operation} {table}` from one SQL
  parse that also yields `db.collection.name`;
- set `error.type` through ONE helper (status → domain category → class);
  `Ok` is never set; a retried failure marks the attempt span only;
- record a thrown error through ONE helper, never as `exception.*` span
  attributes; it does not set status, so set ERROR + `error.type` too. Today
  that helper calls `span.recordException` (an `exception` span event); since
  span events are being deprecated, it is the one place that later switches to
  an exception log record inside the span (semconv opt-in
  `OTEL_SEMCONV_EXCEPTION_SIGNAL_OPT_IN=logs/dup`, then `logs`). On log
  records `exception.*` stay record attributes. Rules and a wrong/right
  example: `deciding-otel-attributes` § Exceptions and stack traces;
- register every key in an **attribute registry** (type, unit, cardinality),
  checked strictly in tests, so a new column costs a reviewed line.
  Custom keys: REQUIRED SUB-SKILL `deciding-otel-attributes`.

## 3. Build the seam

- All SDK imports in ONE module, loaded lazily only when a destination is
  named (`OTEL_EXPORTER_OTLP_ENDPOINT`, a file dir). Everything else calls a
  tiny facade whose functions are no-ops when off.
- Prefer the standard SDK and auto-instrumentation **unless** cold start,
  double instrumentation (libraries that already trace), or serverless billing
  argue for hand-placed spans at existing choke points (request logger, DB
  logger, outbound-call wrapper, job runner). Either way honour
  `OTEL_SERVICE_NAME` and `OTEL_RESOURCE_ATTRIBUTES`, and prefix your own
  knobs (`APP_OTEL_*`), never the `OTEL_*` namespace.
- Telemetry must never change what it observes: export errors are swallowed
  with one warning, return values and thrown errors pass through unchanged.
- It bootstraps before the app's config loader; read its env directly.

**Prove it** with three tests before adding spans: *off is off* (nothing
outside the SDK module imports it; a bundle with telemetry off registers no
globals); *endpoint down* with a timing assertion (a dead collector once
added 2 s to every test file, silently); *wiring* (deleting a span call fails
a test).

## 4. Spans, by kind

SERVER per request; CLIENT for DB, HTTP and RPC calls; PRODUCER/CONSUMER for
queues, outboxes and delivery ledgers (join by message id, no schema change);
INTERNAL root spans for jobs, timers and boot. Watch for:
- **Async work:** a queued task that is long, retried or fanned out gets a
  span LINK to its producer, not a child (a child stretches the request's
  trace for minutes); a short in-process task may be a child.
- **Background work started from a request inherits its trace** (the span's
  context store is not the app's request context). Start such work as a root.
- Emit the request's own log line inside its span, or it has no trace id.
- Spans record what actually happened: a relay must not report "processed"
  for a failed publish; a producer span runs after commit, not before.
- Never send `traceparent` to third parties.
- Resource: `service.name`, `service.version` from the build (not a runtime
  `git`), `service.instance.id` unique per process, `deployment.environment.name`.

## 5. Export, then roll out

Local: OTLP/JSON **files** per process and signal (zero infrastructure; a
viewer or Collector can import them later). A local daemon that must be up is
a silent-loss risk. Expect gigabytes per integration run; write per-tier policy.

Cloud: if you have not yet read `platforms.md`, read it now, before writing
any infrastructure. Roll out as **infra (API, IAM) → new image → flip a gated
variable**, and verify each revision by exercising DB, outbound, error and
background paths, not just a health check.

## 6. Crashes and stack dumps

Spans and logs describe a process that lived. The failures that cost the
most time leave nothing in them: the process died before its batch exported,
the error belonged to no request or test, or the OS killed it outright. Plan
for these explicitly. **For Node.js, read `crash-dumps-node.md` in this
directory** (flags, the hook traps, vitest's error paths).

- **Record from the process that survives.** A dying process can't be
  trusted to export. The supervisor (test runner's main process, a job
  runner, the orchestrator) sees the exit code and signal and should write
  the record: which child, which signal, what it was running.
- **Errors outside any unit of work are a signal of their own.** Unhandled
  rejections, errors after teardown, setup/hook failures and worker deaths
  belong to no request or test. Give each a record (e.g. `test.run.error`,
  `test.module.error`) and count them in the run summary: a run that lost a
  worker can still report "passed".
- **Some deaths can't be caught in-process.** A `SIGKILL` (OOM killer,
  container limit, CI timeout) runs no handler and writes no dump; only the
  parent knows. A V8/runtime fatal error runs no application code but the
  runtime can still write a report if enabled before it happens.
- **Write crash evidence synchronously, to a file**, not through the batch
  exporter: `stderr` (where the platform's log agent and error reporting read
  it) or a dump directory. Ship that directory beside the telemetry (the same
  CI artifact, `if: always()`), stamped so it joins the run: pid, time, run id.
- **Dumps are the most sensitive output a process makes.** Diagnostic reports
  copy environment variables and the command line; heap snapshots and core
  files hold every live value. Exclude env by flag, never pass secrets as
  arguments, keep heap snapshots opt-in for one investigation, and give dump
  artifacts short retention.
- **Hangs give no crash.** Arrange a way to get a stack from a live process
  (a signal-triggered report, a watchdog, the test runner's hanging-process
  report) before you need it.
- **Prove each path with a real failure**: a fixture that really rejects,
  throws in setup, exhausts its heap, or kills itself, then assert the record
  or file exists. A mocked error list proves the record's shape, not that the
  runtime delivers it.

## 7. Audit after the first working version

Ask the user to run `/otel-conformance-review` (user-invoked only, so you
can't start it) once spans exist, not before: it floods a half built system.
Fix, and keep a **Recorded deviations** section so later
reviews stop re-raising deliberate choices. Then a whole-branch review: the
expensive defects here are compositions (timers vs. flush) that per-task
review cannot see.

## Common mistakes

| Mistake | Correction |
|---|---|
| Spans first, naming rules later | §2 before any span; retrofits touch every site |
| Logs moved to OTLP on a platform with a log agent | stdout JSON + trace ids; inventory consumers first |
| Suppressing a log stream whose fields aren't on the span | Copy the fields, then suppress |
| A local Collector/viewer container as the only sink | File exporter; push optional |
| `ParentBased` sampler behind a platform that sends unsampled parents | See `platforms.md` |
| Export config shipped before the image that can authenticate | Gate variable, flipped last |
| Claiming a switch is on/off from app code | Read the infra config |
| Thresholds (flush timeout, breaker) picked before measuring | Ship a duration histogram first |
| `exception.stacktrace` set as a span attribute | `exception` span event; status set separately |
| Test reporter records only per-test results | Also record run-level and module-level errors and worker deaths (§ 6) |
| Crash handler that exports through the batch processor | Synchronous write to stderr or a dump file; supervisor records the exit |
| Diagnostic reports or heap snapshots shipped with env/secrets | Exclude env, no secrets in argv, snapshots opt-in only |
| An `unhandledRejection` listener added "just to log" (Node) | It suppresses the crash; see `crash-dumps-node.md` |

---

Copyright (c) 2026 James E Beveridge. MIT License; see LICENSE.
