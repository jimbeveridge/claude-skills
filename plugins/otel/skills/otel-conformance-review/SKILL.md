---
name: otel-conformance-review
description: Use when the user explicitly asks to compare a codebase's OpenTelemetry tracing, logging or metrics against the opentelemetry.io docs and semantic conventions — "OTel conformance review", "check our telemetry against the spec", "does our error recording match recording-errors". Produces a prioritized written report of what to change.
disable-model-invocation: true
argument-hint: "[areas, e.g. errors,http,db] [report path]"
---

# OpenTelemetry conformance review

Compare a codebase's telemetry with the official OpenTelemetry guidance and
produce a **report of what to change**. No code is edited. Parallel reviewers
(one per area) each read the relevant opentelemetry.io pages and the code. An
adversarial checker per area then tries to refute every finding. You (the main
model) verify the top findings by hand and write the report.

**Core principle:** a finding is a claim about two texts, the spec and the
code. It is real only when both are quoted exactly, its level and stability are
known, and a checker failed to refute it. Reviewers left unchecked overcount,
paraphrase, and recommend fixes that break the project's own rules. In a
measured run the checkers refuted or corrected about half of 33 findings.

## Step 1: Scope it yourself (no agents yet)

Spend a few tool calls, not a subagent:

1. **Language and SDK.** Which packages import OpenTelemetry, and at which
   versions? Is it auto-instrumentation (`NodeSDK`, the Java agent,
   `opentelemetry-instrument`) or hand-wired providers? Only those
   language docs are in scope.
2. **The telemetry core.** Find the files that create providers, spans and log
   bridges, and list the **call sites** that start spans or set status.
   Reviewers need exact paths, or they spend half their budget searching.
3. **Design docs.** Find specs, ADRs and logging docs that record deliberate
   deviations. A documented deviation whose reason still holds is not a defect.
4. **Project rules that constrain fixes.** Examples: "never log exception
   messages" (PII), required log lines, files never to read. Every reviewer and
   checker must get these. Most bad recommendations come from not knowing them.
5. **Deployment shape.** Serverless or request-billed, long-running, the
   exporter target (Collector or a vendor endpoint), and whether logs are
   exported or stay on stdout. Also check whether the backend stores spans and
   logs separately (a trace store plus a log store) or together as wide events
   (Honeycomb-style). This changes what the flush, sampling and resource
   findings mean, and it bounds the trace-or-log rule: a unified store permits
   styles a split store makes expensive, but it doesn't make the existing style
   wrong. Put it in `args.context`.
6. **Span inventory.** List every span the code creates: name, kind, and the
   identifying attribute it carries (`db.system.name`,
   `messaging.system.name`, `rpc.system.name`, `gen_ai.*`,
   `http.request.method`, or none). The `attributes` reviewer and the report's
   classification table both start from it, and it shows which areas exist.
7. **Areas.** Pick from `areas.md`. Default to six: errors, trace-vs-log, HTTP,
   DB, attributes, SDK/resources. Include only areas the code actually has,
   but judge that by what the code DOES, not which libraries it imports. Calls
   to an email, SMS or push vendor, an outbox table, or a delivery ledger
   drained by a task queue all mean the messaging area applies, even with no
   messaging library and no messaging spans yet. Missing spans are the
   finding. If the user named a budget or "top N", follow it.

Confirm the area list, the report path, and "report only, no edits" with the
user if they didn't state them. Then go on.

## Step 2: Run the review

Use the Workflow tool with `workflow-template.js` (in this skill's directory).
Workflow refuses a `scriptPath` outside the working directory and scratchpad,
and that includes this skill's directory. So first copy the template into
your scratchpad (`cp <skill dir>/workflow-template.js <scratchpad>/otel-review.js`),
then call Workflow with `scriptPath` set to that copy and with `args`:

```json
{
  "context": "<one paragraph: language, SDK + versions, auto vs manual, deployment shape, exporter, logs exported or stdout>",
  "files": "<bullet list of telemetry core files, call sites, design docs, with one-line roles>",
  "rules": "<the project rules that constrain fixes, verbatim>",
  "areas": [ { "key": "errors", "title": "...", "docs": ["https://..."], "focus": "..." } ],
  "model": "sonnet"
}
```

Copy each area's `docs` and `focus` from `areas.md`, and edit `focus` to name
this codebase's real call sites. **The language rows in `areas.md` give the
SDK doc URLs. Swap in the right language and never send other languages'
pages.**

If the Workflow tool is unavailable, dispatch the same prompts with the Agent
tool: all reviewers in one message, then one checker per reviewer as each
returns. The prompts in the template are the contract either way.

## Step 3: Merge and spot-check

The workflow returns `{area, review, verify}` per area. Merge each finding with
its verdict: run `python3 -I <this skill dir>/merge.py <task output file> >
<scratch>/merged.txt`, then read `merged.txt` in full. Then:

- **Drop `refuted` findings.** List them in the report's "Refuted" section, so
  nobody re-raises them.
- **Use the checker's `correctedSeverity` / `correctedRecommendation`** for
  `modified` findings, not the reviewer's.
- **Promote `missedIssues`** that the checker cited with path:line. These are
  often the best findings. In the reference run, the most serious one (log
  message text copied into a span event, carrying PII to the trace backend)
  came from a checker's missed-issues list, not from a reviewer.
- **Re-check the top 2–3 findings yourself** by reading the cited lines. One
  `Read` each. Do not ship a P1 you haven't seen.
- Where two areas found the same thing (an error event, a status mapping),
  merge them into one finding.

## Step 4: Write the report

The report has these sections, in this order:

1. **Header**: date, scope (areas covered, areas deferred), method (counts:
   findings, refuted, modified, confirmed), and a one-line note that spec
   stability (Stable / Development) was weighed.
2. **Summary table**: `# | Change | Why | Size`, ordered P1… by impact. Mark
   which items affect production (or the current deployment) now.
3. **One section per priority item**: what the code does (path:line), what the
   spec says (verbatim quote, level, stability), and the concrete change,
   PII-safe. Group related small findings under one heading.
4. **The trace-or-log rule** (if trace-vs-log was in scope): the proposed rule
   text for the project's logging doc and a source comment. Then **deviations
   to record as deliberate**: one line each, with the reason.
5. **Span classification table**: span × kind × the identifying standard
   attribute, before and after the proposed changes. Mark spans that a
   standard-attribute classifier would misfile or drop into "other", and say
   whether "other" is the honest answer (jobs, boot, timers).
6. **Polish**: low-severity items as bullets.
7. **Already conforming (keep)**: brief. It stops later "fixes" of correct code.
8. **Refuted by the checkers**: one line each.
9. **Deferred to a later round**: the areas not covered.

Put it where the project keeps design docs, or wherever the user named. If
the project has none, use `docs/otel-conformance-review-<date>.md`. Then tell
the user the top three items and the token cost of the run.

### The trace-or-log rule must reconcile with existing rules

The reviewer's draft rule is the most error-prone output. Before you adopt it,
check it against the following:

- **The project's existing logging rules.** A rule that bans a success log line
  the project requires, or one that is the only record when telemetry is off,
  is wrong.
- **The current code.** If the rule says "the span carries the line's fields",
  check that it does. Otherwise the fix goes first, or the rule is wrong on
  arrival.
- **Internal consistency.** "Record a failure once" must be reconciled with
  "set span status AND log ERROR". The recording-errors answer: status and
  `error.type` go on the span of the operation that failed, and one log record
  goes where the error is handled. A retried or handled error goes on the
  attempt's span only, never on the enclosing operation. Expected outcomes
  (4xx on a server, a lookup miss) are not errors.
- **The backend's storage model.** "Keep spans lean, put detail in logs" is
  advice for separate trace and log stores. A unified wide-event store also
  allows the reverse, putting the fields on the span and dropping the log
  line, but it does not require it. A strategy the project already runs is
  not a defect because the store would support another one; recommend a
  change only for a concrete cost, such as duplicated data or a lost field. A
  rule that does not name the backend it assumes will be misapplied.
- **Invented thresholds.** "No span under 1 ms" and the like have no doc
  backing. Cut them.

## Common mistakes

| Mistake | Correction |
|---|---|
| Treating Development-status conventions as MUSTs | Record stability on every finding; Development ⇒ low unless it causes wrong data |
| "Recorded three times" overcounts | Span status + `error.type` is not an exception record; count log lines and exception events only |
| A paraphrased doc quote | Checker re-fetches; an unconfirmable quote ⇒ refuted |
| A finding about code the reviewer didn't open | Checker opens every path:line; "the premise is false" is a common refutation |
| A fix that adds `exception.message` / status description / raw URL / raw client IP without an environment decision | The spec itself says messages may be sensitive. In production use type/code, redacted query, trusted-hop IP. Off production it is a per-environment decision with secrets always redacted (`deciding-otel-attributes`, `error-text.md`); flag only a path that ignores the project's recorded decision |
| Recommending a custom key the reviewer didn't run the five questions on | Same meaning as a standard key? Derivable? Already on the parent span or trace? A readable alias (developer's call)? Right shape? (`deciding-otel-attributes`) |
| Request id, run id or caller copied onto every child span | The parent span or trace context carries it; keep it on the span that owns it |
| `http.*.header.*` recommended as a plain string | Header attributes are string arrays and keep the header's hyphens; a snake_case key check must allow them |
| Reporting a feature switch as off/on from app code | Read the infrastructure config (Terraform, Helm) that sets it |
| Flagging a documented deliberate deviation as a bug | Classify `deliberate`, say whether the reason still holds, and list it under "record as deliberate" |
| "Inject traceparent everywhere" | The propagation docs advise not sending context to third parties; first-party hops only |
| Reviewing all languages' pages | Scope to the codebase's language + language-neutral specs + its cloud provider |
| Copying an attribute list written for another transport (SMTP attributes on an HTTPS email API, envelope size the code never sees) | Recommend only attributes whose values the code actually has, true for this transport |
| Standard attributes forced onto a wrapper, timer or job to make it classifiable | An INTERNAL span with app-namespaced keys is correct when no convention fits; a misleading `messaging.*` is worse than none |
| An identifying attribute (`db.system.name`) on a span that is not that operation (boot, connect) | It misfiles the span; move the fact under the app namespace |
| A custom key kept alongside the standard key that replaces it | Recommend removing the custom key in the same change, plus its registry entry and doc mentions |
| `enduser.id` used for the person an operation acts on | `enduser.id` = authenticated actor; `user.id` = subject (recipient, target) |
| Per-integration `error.type` rules ("use the vendor's code here") | One `error.type` rule everywhere; vendor codes go in their own app-namespaced attribute |
| "Drop `server.address` / `server.port`, it's always the same value" | Semconv favours low-cardinality values precisely because backends store them cheaply (dictionary-encoded columns); keep every Recommended low-cardinality attribute |
| `db.collection.name` from a second, per-verb regex table | One parse feeds summary and collection; set only for exactly one distinct table |
| Custom service/operation/outcome keys kept on every outbound span | Span name + `server.address`/`rpc.*`/`messaging.*` name the call; status code + `error.type` give the result. Drop them from spans; keep them in logs and metrics if used there |
| "Custom key X duplicates standard key Y" without a counter-check | Find a case where the two disagree (an e2e run against staging) before recommending a merge; different axes stay separate |
| `error.type` falls back to the exception class before a domain category | Status → category (`timeout`, `network_error`) → class; the class is in `exception.type` already |
| Checker agrees with everything | The template tells it to default to refuted when uncertain; if every verdict is `confirmed`, re-read two yourself |

## Related skills

`adding-otel-instrumentation` builds instrumentation (run this review after
its first working version); `deciding-otel-attributes` holds the per-key and
error-text decision questions that findings in the `attributes` and `errors`
areas should apply.

## Cost

Five areas × (reviewer + checker), Sonnet, cost about 870k subagent tokens and
under 3 minutes of wall-clock time. Each extra area is about 175k, so the
six-area default is about 1.05M. Report this
to the user, and offer the deferred areas as a second round instead of running
everything at once.

---

Copyright (c) 2026 James E Beveridge. MIT License; see LICENSE.
