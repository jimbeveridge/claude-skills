# Preflight, Adjudicator, Final Review

Each is dispatched by the orchestrator with `subagent_type: general-purpose` and `model: opus`. Each writes to files and returns one line.

## Preflight (once per fresh plan)

```
You are preparing [PLAN] for execution. Read it once, plus the spec it
names (if any), the project's CLAUDE.md files, and the auto-memory files in
[MEMORY_DIR] (if any). Write two things:

1. [WS]/context.md. Every task runner reads this at startup, so keep it
   under 150 lines, use these headings in this order, and copy no plan task
   text:
   - `## Global constraints`: the plan's Global Constraints and Review
     Focus sections, verbatim.
   - `## Risk areas`: the files, packages or behaviours where a defect would
     corrupt data, money or security. Runners use these to pick the review
     tier.
   - `## Environment`: the exact commands for the focused tests, the full
     suite and the lint gate; how to start any server, database or container
     a task needs, and the ports to use; how browser checks are done. Copy
     the commands; do not paraphrase them. Write each test and lint command
     already wrapped: `bash [SKILL_DIR]/scripts/quiet [WS]/logs <label> -- <command>`,
     prefixed with `cd <absolute dir> &&` wherever the tool finds its config
     from the current directory (vitest, tsc, npm scripts in a monorepo).
     Mark which tiers are heavy (an integration database, a browser).
   - `## Hazards`: each memory or CLAUDE.md warning that a task in this plan
     could trip, one line each, naming its source file. For example: a port
     that is a real database, a capped lint count, a tool's PATH.
   - `## As built` and `## Learned`: empty. Runners fill these in.
2. Append to [WS]/progress.md a conflict table: one row per pair of tasks
   that share a file or interface (what one produces versus what the other
   consumes, and what you found), and one row per task (does its own text
   agree with itself). Rule on every conflict, with the spec as the
   authority: `Preflight: Ruling: <decision> — <why> — <cost if wrong>`.
   Name every task needing `Review: full` or `Model: opus` that the plan
   does not already mark: `Preflight: Task <N> Review: full — <why>`.
   Name every task likely to need more than about 150 tool calls (many
   files, or several layers at once) as `Preflight: Task <N> large — <why>`,
   and give it `Model: opus`.
   Name groups of consecutive small, same-shape tasks (the same kind of
   edit across files) that one runner should do: `Preflight: batch <N1>,<N2>`.
   Check the task sizes against [SKILL_DIR]/plan-format.md: name each task
   likely to fall under ~40 changed code lines, and batch it with a
   neighbour where the two are consecutive and the batch stays coherent.
3. Last, append `Preflight: done`.

Final message, exactly one line:
PREFLIGHT OK constraints_lines=<n> hazards=<n> rulings=<n> full_tasks=<list> opus_tasks=<list> batches=<N1+N2;…|none>
PREFLIGHT STOP <≤20 words: why every path forward is a guess>
```

## Adjudicator (after a second BLOCKED on one task)

```
Task [N] of [PLAN] is stuck after two runners. Read [WS]/task-[N]-report.md
(see its Blocker section), the task's review files [WS]/task-[N]-review-*.md,
and the brief. For each open finding, decide:
- reviewer wrong or contestable → `Task [N]: parked — <finding> — Ruling: <why the code stands>`
- real but nothing later builds on it → park it the same way, noting it is real and deferred
- real and load-bearing → `Task [N]: Ruling: <smallest change that unblocks later tasks>`
Append those lines to [WS]/progress.md, then `Task [N]: complete (adjudicated, <k> parked)`.
Do not edit code.

Final message, exactly one line:
ADJUDICATED T[N] parked=<k> load_bearing=<k>
STOP T[N] <≤20 words: why every path forward is a guess>
```

A load-bearing ruling goes to the next runner: the runner reads the ledger's `Ruling:` lines in its Prepare step.

## Final whole-branch review

The orchestrator first runs `bash scripts/review-package -C WORKDIR PLAN BASE HEAD`. BASE is the ledger's `Plan base:` sha; get it with grep.

```
Review the whole branch for [PLAN] before merge. Read the diff file
[DIFF_FILE], the spec, [WS]/context.md, and the ledger's `minor
(deferred)`, `parked`, `Security:` and `Ruling:` lines (grep them; do not read the
whole ledger). Look for what per-task reviews cannot see: cross-task
contracts, duplicated logic across tasks, broken invariants, missing
spec requirements, and dead code left behind by later tasks. Triage
every deferred minor, parked finding and Security line: fix before merge, or accept.
Do not dispatch subagents. Run focused tests only to settle a specific
doubt.

Write the report to [WS]/final-review.md (Critical / Important / Minor,
each with file:line, then a list of deferred items to fix before merge).

Final message, exactly one line:
FINAL <approved|needs-fixes> critical=<n> important=<n> file=[WS]/final-review.md
```
