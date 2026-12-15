# Crash and stack dumps: Node.js

Part of `adding-otel-instrumentation` (§ 6 there has the general rules). Facts
below were checked on Node 26 and vitest 4.1; re-check flags with
`node --help | grep report` on the version you pin.

## What Node gives you

| Failure | In-process hook | Leaves a dump? |
|---|---|---|
| Uncaught exception | `uncaughtExceptionMonitor` (observes, never swallows) | `--report-uncaught-exception` |
| Unhandled rejection | `unhandledRejection` (see the trap below) | only if it becomes an uncaught exception |
| V8 fatal error (heap out of memory, `CHECK` failure) | none: JS no longer runs | `--report-on-fatalerror` |
| Hang (event loop stuck, never exits) | none | `--report-on-signal` (default `SIGUSR2`) |
| Process outlives `--process-timeout` | none | `--report-on-process-timeout` |
| `SIGKILL` (OS OOM killer, container limit, CI timeout) | none | **nothing, ever**: only the parent sees the signal |

## Diagnostic reports (`process.report`)

```
NODE_OPTIONS=--report-on-fatalerror --report-exclude-env --report-directory=<dir>
```

- **The directory must already exist.** Node does not create it; the report
  is lost with `Failed to open Node.js report file … (errno: 2)`. Create it in
  the job before the process starts.
- **`--report-exclude-env` is not optional anywhere secrets live.** By default
  the report's `environmentVariables` section copies every variable (verified:
  a test `FOO_SECRET` appeared in the file). `header.commandLine` is copied too,
  so a secret passed as an argument still leaks; pass secrets by env or file.
  `--report-exclude-network` drops interface addresses.
- **On a heap OOM the JavaScript stack is usually empty** (`"No stack."`): V8
  died inside an allocation. The report still has the native stack, heap space
  statistics, resource usage, libuv handles and loaded libraries, which is
  what explains an OOM. Don't promise "the stack trace of the crash".
- Reports are plain JSON (~65 KB), **not OTLP**. Ship the files beside the
  telemetry (same folder, same artifact) and have the viewer read them, or
  emit a log record pointing at the file. Join them to a run by `header.processId`
  and time against the resource's `process.pid`.
- `NODE_OPTIONS` reaches child processes, so test-runner workers
  (`child_process` forks) and spawned servers get the same flags; each writes
  its own `report.<date>.<time>.<pid>.<seq>.json`. `worker_threads` share the
  process and its report.
- `process.report.writeReport(path?)` writes one on demand, e.g. from a
  watchdog that notices the event loop lagging.

## Heap snapshots

`--heapsnapshot-near-heap-limit=<n>` and `--heapsnapshot-signal=<sig>` write a
snapshot the size of the heap (hundreds of MB) holding **every live value**:
tokens, request bodies, row data. Never on by default; opt in for one
investigation, and treat the file as the most sensitive thing the process
produced.

## Process hooks without changing behaviour

Telemetry must not change what it observes (`SKILL.md` § 3):

- Use `process.on('uncaughtExceptionMonitor', …)` to record a crash. A plain
  `uncaughtException` listener **stops the crash**: the process keeps running
  in an unknown state.
- **Trap: any `unhandledRejection` listener changes the default.** Under the
  default `--unhandled-rejections=throw`, Node raises the rejection as an
  uncaught exception *only if no `unhandledRejection` hook is set*. Adding one
  to "just log it" silently turns crashes into warnings (verified: with a
  listener the process printed "still alive" after the rejection). Either re-throw from
  the listener, or don't add one and record from `uncaughtExceptionMonitor`.
- The process is about to die, so batch exporters won't get their next tick.
  Write the record synchronously (`fs.appendFileSync`, `fs.writeSync(2, …)`)
  or call `forceFlush()` with a short bound before letting the exit proceed.
- Raise the stack depth where dumps matter: the default
  `Error.stackTraceLimit` is 10 frames, often all inside a framework.
  `--stack-trace-limit=50` in test tiers is cheap; on a hot production path
  measure first (capturing a stack is not free; see the source-map note in
  `platforms.md`).

## Test runners (vitest)

The reporter runs in vitest's **main process**, so it survives a worker's
death; record there, not in the worker. In vitest 4.1, checked with real runs
on the forks pool:

| What happened in the worker | Where vitest reports it |
|---|---|
| Unhandled rejection or uncaught error during a test | `onTestRunEnd(modules, errors, reason)` → `errors`; carries `type` (`Unhandled Rejection`) and `VITEST_TEST_PATH` / `VITEST_TEST_NAME` |
| `beforeAll` throws, or the file fails to import | `testModule.errors()` and each suite's `.errors()`, not on any test case |
| Worker killed (`SIGKILL`) or `process.reallyExit` | `errors`: `[vitest-pool]: Worker forks emitted error.`, no file or test attached |
| `process.exit(n)` | **not** a worker death: vitest intercepts it and fails the running test |

- **After a killed worker vitest's run `reason` was still `passed`** (0 passed,
  0 failed, 0 skipped in the one-file fixture). A run summary keyed on status
  alone hides worker deaths: count the `errors` and module errors too.
- A reporter that only implements `onTestCaseResult` drops every row of the
  table above. That is the default shape of a hand-written reporter.
- Prove each case with a fixture file that really does it (reject, throw in
  `beforeAll`, `process.kill(process.pid, 'SIGKILL')`), run through a child
  vitest with the reporter, then read the written records. A mocked `errors`
  array proves only the record shape.
- Hangs: vitest's `hanging-process` reporter lists the handles keeping a run
  alive; for a worker stuck in a loop, `--report-on-signal` plus
  `kill -USR2 <worker pid>` gives its stack.
