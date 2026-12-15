---
name: deciding-otel-attributes
description: Use when adding, renaming or reviewing an OpenTelemetry span, resource or log attribute, choosing between a custom app-namespaced key and a semantic-convention key, or deciding what error text (exception.message, span status description, DB or vendor error messages) a span may carry in each environment.
---

# Deciding OpenTelemetry attributes

## Overview

Every attribute is a decision the developer owns: a column someone pays for,
queries, and must trust. Your job is to run the questions below, then hand the
developer **a recommendation plus the trade-off**, and ask only where the
answer is genuinely theirs (marked ⚖ below). Don't legislate a judgment call;
don't ask about one that has a right answer.

## The five questions for a key

Run all five before writing a custom key, and again when reviewing one.
Look every standard key up in the semantic-convention registry for the
semconv version the project pins (names and meanings changed across
releases); a key written from memory is unverified, so say so if you can't
look it up.

| # | Question | Typical outcome |
|---|---|---|
| 1 | Does a standard key **mean the same thing**? Compare the definition, not the name, and read the per-system page. | `db.response.status_code` is the errno on MySQL but SQLSTATE on PostgreSQL. `db.response.returned_rows` counts rows a read returned, NOT rows a write changed, so a custom `app.db.rows_affected` is correct. A repository method name is `code.function.name`. |
| 2 | Can it be **derived** from something already on the span, with nothing gained in readability? | Drop it. MySQL SQLSTATE follows from the errno and is just another code. (A derived value that IS easier to read is Q4, not Q2.) |
| 3 | Does a **parent span or the trace context** already carry it? | Drop it from children. A request id on DB spans duplicates the server span; where the request id IS the trace id (Cloud Run), it duplicates the trace. "Simpler to query" is not a reason to keep a duplicate. |
| 4 | Is it a **readable alias** of a coded value? ⚖ | `ER_LOCK_DEADLOCK` beside `1213`, an app enum `UNIQUE_VIOLATION` beside `23505`. Storage vs. readability: present both sides, let the developer choose. |
| 5 | What **shape** does the standard require? | `http.request.header.<name>` / `http.response.header.<name>` are string ARRAYS, keep the header's hyphens, and the request/response form must match where the value actually is (an id you generate and echo is a response header). A snake_case key-format check will reject them; fix the check. |

`error.type` is never free text: one project-wide helper fills it (the
protocol's status code, e.g. the DB status code or HTTP status, else a domain
category such as `timeout`, else the exception class, else `_OTHER`). Don't
invent a per-integration rule; vendor codes get their own key.

Then: is the value **low cardinality**? Low-cardinality attributes are cheap in
columnar backends; keep every Recommended one even if constant. Span NAMES must
be low cardinality; attribute values may not be. If a key survives all five and
nobody will query or group by it, it is a span event or a log field, not an
attribute.

A custom key replaced by a standard one is removed **in the same change**,
with its registry entry, tests and doc mentions. Grep every consumer first:
alerts, metric filters, dashboards, saved queries.

## Error text on spans

**Before deciding what `exception.message`, a span status description, or a
DB or vendor error message may contain in any environment, read
`error-text.md` in this directory.** It covers per-environment rules, secrets
a scrubber cannot recognise, DB params, and the driver cause chain.

## Exceptions and stack traces

**Direction: span events are being deprecated.** OpenTelemetry is deprecating
`Span.AddEvent` and `Span.RecordException` in favour of log records emitted
inside the active span, joined to it by `trace_id`/`span_id`
([blog, 2026-03-17](https://opentelemetry.io/blog/2026/deprecating-span-events/),
OTEP 4430). The exceptions-on-spans semantic conventions are deprecated behind
`OTEL_SEMCONV_EXCEPTION_SIGNAL_OPT_IN` (`logs/dup` emits both, `logs` only the
log record; the default still emits span events). Existing span events stay
valid OTLP. For new code: put every exception through one helper so the switch
happens in one place, emit messages and moments as correlated log records, and
never add a new `addEvent` call. Until a codebase makes that switch, the rules
below for the `exception` span event still hold.

**On a span, an exception is a span EVENT named `exception`**, never span
attributes. The event carries `exception.type`, `exception.message` and
`exception.stacktrace`. Write it with `span.recordException(err)`, or with
`span.addEvent('exception', attrs)` when a wrapper builds and scrubs the
attributes first. Never put `exception.*` attributes on the span itself:
trace tools look for stack traces on exception events and miss them, and a
second exception on the same span overwrites the first.

`recordException` does **not** set the span's status. Set status ERROR and
`error.type` separately (through the one `error.type` helper).

On a **log record**, `exception.type`, `exception.message` and
`exception.stacktrace` are attributes of that record. That is correct for
logs; don't turn them into events there.

The per-environment scrubbing rules for `exception.message` (`error-text.md`)
apply unchanged to the event's attributes. A span with an event-count limit
evicts its OLDEST event when full; a wrapper that adds the event itself should
check the count first rather than silently lose an older event.

```ts
// ✗ WRONG: exception.* as span attributes. Invisible to exception-event
// lookups, overwritten by the next exception, and no status set.
span.setAttributes({
  'exception.type': err.constructor.name,
  'exception.message': err.message,
  'exception.stacktrace': err.stack,
})

// ✓ RIGHT: an "exception" event, plus status and error.type set separately.
span.recordException(err)                       // or: span.addEvent('exception', scrubbed(err))
span.setAttribute('error.type', errorTypeOf(err))
span.setStatus({ code: SpanStatusCode.ERROR })
```

## Presenting the decision

For each attribute: the recommended key (or "drop"), which question decided
it, and what is lost. Collect the ⚖ items into one question for the developer
with a recommended option. Everything else, just do.

## Common mistakes

| Mistake | Correction |
|---|---|
| New custom key because the standard one "is awkward to query" | Q3/Q1 decide, not query ergonomics; fix the query |
| Name match taken as meaning match | Read the definition and the per-system page (Q1) |
| Treating an alias as redundant, or as required | It's the developer's call (Q4) |
| `http.*.header.*` as a plain string | String array (Q5) |
| `span.setAttributes({'exception.stacktrace': …})` | An `exception` span event (§ Exceptions and stack traces) |
| Expecting `recordException` to mark the span failed | Set status ERROR and `error.type` yourself |

For auditing a whole codebase against the spec, use `otel-conformance-review`;
for building instrumentation from scratch, `adding-otel-instrumentation`.

---

Copyright (c) 2026 James E Beveridge. MIT License; see LICENSE.
