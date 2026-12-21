# Plan Format

How to write a plan that orchestrating-plans runs well. Whoever writes the plan (superpowers:writing-plans, step 0 of [SKILL.md](SKILL.md), or a person) follows this file. Write the plan on **Opus**: the plan steers every runner, while the tasks themselves may run on Sonnet.

## Task sizing

Size every task as one reviewable unit for one fresh task runner:

- Aim for roughly **100–400 changed code lines** (tests not counted), ending green and committable. Prefer a vertical slice that can be tested end to end over a split by layer.
- Split a task only when it would exceed ~400 lines or clearly need more than ~150 tool calls. **Never create a task under ~40 lines**: fold it into its neighbour, or mark a run of same-shape edits for batching (preflight turns that into one runner).
- Every task costs a runner plus a review, so a plan has **about 12 tasks at most**. A bigger feature becomes several plans, each with its own final review.

## Structure the skill depends on

- **Task headings** are Markdown headings of the form `### Task <ID>: <title>`, with an ID such as 3, 6b, A1 or 2.1. The orchestrator lists tasks by these headings, and `scripts/task-brief` cuts each task's text out by its heading.
- **Interfaces between tasks are named exactly**: signatures, endpoints, columns, file paths. Preflight checks each producer against its consumer; a vague interface becomes a guess in two runners.
- **Each task gives its exact verification commands** (the focused test file, lint, typecheck). Runners run only these; the full suites run once, before the final review.
- A **Global Constraints** section (rules every task must keep) and a **Review Focus** section (what reviewers must look hardest at). Preflight copies both verbatim into `context.md`.

## Markers and what they do

| Marker | Effect downstream |
|---|---|
| `Model: opus` on a task | The task runner (the agent that writes the code) runs on Opus instead of Sonnet. Use it where design judgment is needed, not for size alone; preflight adds it to tasks likely to need more than ~150 tool calls. |
| `Review: full` on a task | The task's review is the **full** tier (Opus), whatever the diff's size. |
| Review Focus / Global Constraints | Become **risk areas** in `context.md`: any task whose code touches them gets the full tier. |

When to mark `Review: full`: when the task falls in a risk area as defined by the **Review tiers** table in [SKILL.md](SKILL.md). That table is the one definition; do not restate it in the plan. A task the diff will already put in the full tier (over 40 code lines, or code in a listed risk area) needs no marker. Mark it where the risk is real but the diff may not show it: a small change to a transaction, a one-line permission check.

Preflight names any task that needs `Review: full` or `Model: opus` and lacks it, so a missed marker is caught, but at the cost of a preflight ruling.
