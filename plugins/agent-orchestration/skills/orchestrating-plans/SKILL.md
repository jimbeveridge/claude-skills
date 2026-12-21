---
name: orchestrating-plans
description: Use when executing a written implementation plan (docs/superpowers/plans/*.md or similar) with several tasks, or an approved spec that has no plan yet, in place of subagent-driven-development — especially long plans, plans that ran 40+ hours or near-1M-token controller contexts before, or when resuming a plan from its ledger.
---

# Orchestrating Plans

## Overview

A thin orchestrator runs the plan. Each task goes to one **task runner** subagent that owns the whole task: implement, test, commit, get a fresh reviewer, fix, re-review, write the ledger. The runner returns **one line**. Only the runner dispatches reviewers. The reviewer is always a fresh agent and never the one that wrote the code.

**Core principle:** every token that enters the orchestrator is re-read on every later turn. The orchestrator holds the plan path, the ledger path and one line per task. Nothing else.

**Why:** under subagent-driven-development, the controller ran every review round itself and woke 5–8 times per task. Controller contexts grew to 400–970K tokens, and the controllers alone consumed 1.7B cache-read tokens over 3 days.

## Roles

| Role | Model | Dispatched by | Returns |
|---|---|---|---|
| Orchestrator | session model | — | — |
| Preflight | opus | orchestrator, once | one line |
| Task runner | sonnet (opus on escalation or a `Model: opus` note on the task) | orchestrator, one per task | one line |
| Task reviewer / re-reviewer | by tier (below) | task runner | one line; full report in a file |
| Adjudicator | opus | orchestrator, only after an escalated BLOCKED | one line |
| Final reviewer | opus, always | orchestrator, once | one line |

How to write a plan for this skill (task sizing, structure, the `Model: opus` and `Review: full` markers) is in [plan-format.md](plan-format.md). Prompts live in this directory: [task-runner-prompt.md](task-runner-prompt.md), [task-reviewer-prompt.md](task-reviewer-prompt.md), [re-review-prompt.md](re-review-prompt.md), [support-prompts.md](support-prompts.md) (preflight, adjudicator, final review). Scripts are run with `bash <this dir>/scripts/<name>`.

## Review tiers

The task runner picks the tier from `bash scripts/review-size -C WORKDIR BASE HEAD` and records it in the ledger with the numbers that led to it. Take the first row that matches:

| Condition (observable) | Tier |
|---|---|
| `docs_only=yes` | **none**: no reviewer; the runner checks its own work |
| Any `code_file` falls in a risk area, or the task says `Review: full` | **full**: Opus |
| `code_lines` > 40 | **full**: Opus |
| Otherwise | **light**: Sonnet |

**Risk areas:** schema or migrations; transactions, locking or concurrency; auth, permissions or secrets; deleting user data; money or quantity arithmetic. Also anything named in the plan's Review Focus or Global Constraints, which preflight copies into `<workspace>/context.md`.

**Re-reviews** use Sonnet. Opus re-reviews only when the original tier was full and either a finding under verification was Critical or the fix diff's `code_lines` > 40.

The final whole-branch review is always Opus.

The plan feeds this table through its markers: `Review: full` forces the full tier, and Review Focus and Global Constraints become risk areas. `Model: opus` changes the runner's model, not the reviewer's. See [plan-format.md](plan-format.md).

## The orchestrator's loop

0. **No plan yet?** If you were handed a spec or design doc and no plan, write the plan first: use superpowers:writing-plans on Opus (dispatch it with `model: opus` if your session runs another model), following [plan-format.md](plan-format.md). Writing the plan is this skill's first step, not a detour, so do not announce it as one. If the plan has open questions, stop and ask your human partner; otherwise commit it and continue at step 1 with it as PLAN.
1. **Setup.** Use a worktree or branch per the project's CLAUDE.md, else superpowers:using-git-worktrees. Then run `bash scripts/sdd-workspace -C WORKDIR PLAN`, where WORKDIR is the absolute path of the worktree you will work in and PLAN is that worktree's copy of the plan. `-C` (as in `git -C`) picks the repository; without it the scripts use the current directory, which can drift to the main checkout. Every script call below takes `-C WORKDIR` the same way. The output is the workspace (WS): `<worktree root>/.superpowers/sdd/<plan name>/`, which is git-ignored. Give every agent WS and WORKDIR as absolute paths in that worktree.
   - If `WS/progress.md` names this plan, resume: tasks with a `Task <N>: complete` line are done. Find them with `grep -n 'complete\|BLOCKED\|ENV \|CONTINUE\|STOP\|Preflight: done\|Plan base' WS/progress.md`; do not read the whole ledger.
   - Otherwise create `WS/progress.md` with two lines: `# SDD ledger — plan: <PLAN>` and `Plan base: <git rev-parse HEAD>`. This is the only ledger write the orchestrator makes. The plan base is the final review's diff base, and it still works when commits go straight to main.
2. **Task list.** Run `grep -nE '^#+ *Task [A-Za-z0-9.]*[0-9]' PLAN` (IDs like 3, 6b, A1, 2.1). Do not read the plan body: preflight and the runners read it.
3. **Preflight.** Dispatch it per support-prompts.md unless the ledger already has `Preflight: done`. Pass `[SKILL_DIR]`, `[WS]`, `[PLAN]`, and `[MEMORY_DIR]` (the project's auto-memory directory from your own context, if there is one). Preflight writes `WS/context.md`, the startup file every runner reads: global constraints, risk areas, environment commands, hazards, and an "As built" section that runners extend.
   - `PREFLIGHT OK`: continue. Its line names `opus_tasks` (dispatch those runners on opus) and `batches` (groups of tasks to give one runner).
   - `PREFLIGHT STOP`: stop and ask your human partner.
4. **Per task, in order, one at a time.** Dispatch a task runner with the template filled in: plan, task N, WS, working directory, model, attempt note. Nothing else.
   - Do not paste task text, earlier results or summaries.
   - Batch only the groups that preflight named.
5. **On the runner's line:**
   - `DONE`: print the line as-is and dispatch the next task in the same turn.
   - `BLOCKED` on attempt 1: re-dispatch a fresh runner on opus, with the attempt-2 note from the template's Fields section.
   - A runner's reply that is not a valid one-line status counts as a `BLOCKED` on that attempt.
   - `BLOCKED` on attempt 2: dispatch the adjudicator, then continue with its ruling.
   - `CONTINUE`: the runner checkpointed a large task. Re-dispatch a fresh runner on the same model with the CONTINUE attempt note. This does not count as an attempt. After 3 CONTINUEs on one task, ask your human partner whether to split the task.
   - `ENV <kind>`: the environment blocked the work, not the code. Never escalate the model and never send ENV to the adjudicator.
     - `lock` or `service`: re-dispatch once on the same model, with the ENV attempt note from the template. A second ENV on the same task: ask your human partner.
     - `permission`, `preexisting` or `other`: ask your human partner at once, quoting the line. A permission or hook block is theirs to lift.
   - `STOP <reason>`: the runner hit one of the four stop classes (irreversible, security-sensitive, outside-the-worktree side effect, plan broken beyond a guess). Ask your human partner.
6. **Final review.** After the last task, dispatch the final reviewer.
   - On `needs-fixes`: dispatch ONE runner in final-fix mode with the findings file. It runs one full-tier scoped re-review. Do not run a second wave.
7. **Finish.**
   - Run `grep 'Ruling:' WS/progress.md` and show the result under "Rulings made".
   - Run `grep '\[durable\]' WS/context.md` and sort each lesson by its home:
     - **A source file** (a lesson about one guard, function, test or call site): write it at once as a short comment at that code, **without asking**, commit it with an explicit pathspec, and list it under "Lessons saved" with the file. A source comment is preferred wherever there is one natural home.
     - **A `.md` file** (a trap that recurs across files: the CLAUDE.md nearest the code it concerns, or the project's domain docs or skill when only some tasks need it) or **memory** (facts about your human partner or this machine): show it under "Lessons to keep" with the proposed home, and save only what they approve.
   - Show the tier counts with `grep -c 'tier=' WS/progress.md` per tier, so the review spend is visible.
   - On a feature branch or worktree, then use superpowers:finishing-a-development-branch. When the plan committed straight to main, stop after the summary.

**Security-review notifications** (for example "Commit security review found: …") may arrive in your session about a runner's commit. Append the notification's one-line summary to the ledger as `Security: <summary>`; this is your second permitted ledger write. Do not investigate it. The final reviewer triages these lines. If the summary names credentials, cross-tenant data or remote code execution, tell your human partner at once as well.

**Each subagent wakes you twice:** once with its hand-back and once with a task notification. Act on whichever arrives first. When the second one arrives, end the turn with no tool call and no text.

## What the orchestrator never does

These stay out of its context: reading diffs, review reports, runner reports or the plan body; running tests, git log or lint; appending ledger lines (runners and the adjudicator write the ledger); polling agents; writing status summaries between tasks. The orchestrator writes one line per task.

Exception: on `BLOCKED` or `ENV` you may read the `## Blocker` section of the runner's report, at most 40 lines, to choose between escalating and asking.

**Full test suites still have to run somewhere.** Runners run only their own tests, and a project's CLAUDE.md or preflight may say "the controller runs the full suites after each task". Do not take that on yourself, and do not let it fall through the gap: before the final review, dispatch one runner to run every full suite and fix what the branch broke, proving each "pre-existing" failure on the plan base. In one 12-task plan nobody ran them; 5 regressions surfaced only at the end, and two runners had wrongly called them pre-existing.

## Common mistakes

| Mistake | Fix |
|---|---|
| Runner returns a paragraph | Its template requires one line. Do not quote it. Re-dispatch only if the line is missing its status. |
| Opus review on a 6-line rename | Use the tier table. The tier and the numbers go in the ledger, so a wrong tier is visible. |
| Runner reviews its own diff and calls it the review | Self-review is only the none tier. Light and full tiers always use a fresh agent. |
| Orchestrator reads a review "just to check" | Each read stays in your context for the rest of the plan. The ledger line carries the verdict. |
| Pasting task text "to save the runner a read" | The runner runs `task-brief` itself; pasted text is re-read on every later turn. |
| A new plan reuses an old ledger | `sdd-workspace` scopes the ledger by plan. Trust its first line. |

---

Copyright (c) 2026 James E Beveridge. MIT License; parts derived from superpowers, copyright (c) 2025 Jesse Vincent, MIT. See LICENSE.
