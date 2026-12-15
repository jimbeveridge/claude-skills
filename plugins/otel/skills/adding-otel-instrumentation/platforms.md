# Platform traps

Read the section for every platform the project deploys to before writing
infrastructure or flush code. Each item cost a failed deploy or a silent loss.

## Request-billed serverless (Cloud Run request billing, Lambda, Cloud Functions)

- **CPU is throttled once the response is sent.** Batch-processor timers and
  periodic metric readers stall; a "fire-and-forget flush after the
  response" never runs. Flush BEFORE the response completes: a middleware
  mounted outermost, after the server span has ended, skipped when nothing is
  pending, bounded (~1 s), coalesced across concurrent requests.
- **The flush must own export.** Leave batch and metric timers running and
  they race the flush; a throttled push then times out. Give the processors
  no practical timer and the metrics one push clock (e.g. at most once per
  60 s, since metric backends bill per sample).
- **Circuit breaker.** Trip on a timeout, on N consecutive slow flushes, and
  on fast errors too (a refusing endpoint, 400/403, otherwise adds a round
  trip to every response). Ignore the first flush (token fetch). While open,
  restore whatever stdout suppression depended on export. Set thresholds from
  a measured flush-duration histogram, not a guess.
- **Instance-based / always-on CPU** is not a free fix: check the billing
  model (idle tails per instance can dominate cost).
- **Cold start:** no SDK import when off; resource detectors that call a
  metadata server need a short bound or env-var substitutes.
- **Shutdown:** on SIGTERM, final metrics snapshot → forceFlush → shutdown,
  capped, chained with the existing drain handler (don't replace it).

## Google Cloud (telemetry.googleapis.com OTLP endpoint)

- **IAM:** `roles/telemetry.writer` plus `roles/serviceusage.serviceUsageConsumer`
  (the exporter sends `x-goog-user-project`). The older
  `cloudtrace.agent` / `monitoring.metricWriter` are for the legacy APIs.
  Check Google's Telemetry API overview for the current list.
- **Auth:** Google auth headers from the platform's default credentials,
  attached only when the endpoint host is Google's.
- **Metrics map to `prometheus_target`**, which needs `service.instance.id`
  and a region. Cloud Run sets no region env var: supply `cloud.region` from
  infrastructure. First pushes otherwise fail with HTTP 400 ("must have an
  instance specified", "Unrecognized region or location"). Push to the real
  endpoint early; a mock can't tell you this.
- **Sampling on Cloud Run:** the front end usually sends `traceparent` with
  sampled=0, so a `ParentBased` sampler drops nearly every trace. Adopt the
  parent's trace id but decide sampling yourself (always-on in staging, a
  ratio sampler before production).
- **Logs:** stdout JSON with `logging.googleapis.com/trace`, `spanId` and
  `trace_sampled` written by one helper links Cloud Logging to Cloud Trace.
- **Rollout order:** enable the API and grant IAM → deploy the image that has
  auth and the flush → flip a Terraform gate variable that sets
  `OTEL_EXPORTER_OTLP_ENDPOINT`. An older image that already honours the
  endpoint would push unauthenticated and unflushed. Put the env vars on the
  serving service only, not on migration jobs or sidecars that share config.
- **`service.version`:** take the SHA of the checked-out commit in CI; on
  `workflow_run` or manual dispatch `GITHUB_SHA` can name another commit.
- **Source maps:** `--enable-source-maps` on a small instance parses the
  whole map on the first formatted stack and keeps it resident (~100 MiB).
  Capture stacks on failure paths only.

## Kubernetes / always-on hosts

- Batch processors work as designed; a Collector (DaemonSet or Deployment)
  is the normal place for vendor keys, redaction backstops and tail sampling.
  Tail sampling needs all spans of a trace on one Collector
  (load-balancing exporter).
- Pre-fork servers (gunicorn, Celery prefork): initialise the SDK after fork
  (`post_fork`, `worker_process_init`), not in the parent.
- Exclude health and readiness probes from tracing.

## Wide-event backends (Honeycomb and similar)

- Put facts on the span as attributes; standalone log events only where no
  span exists. Event pricing makes per-query DB spans and per-command Redis
  spans the volume drivers: decide sampling or suppression per span kind.
