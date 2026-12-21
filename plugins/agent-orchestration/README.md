# agent-orchestration

**Reduce token costs by keeping your orchestrator session's context small.**

Every token in a session's context is re-read on every later turn. When one session runs a long implementation plan, it reads every diff, every review and every test log, so each task makes every later task more expensive. In the runs that led to this plugin, orchestrator contexts grew to 400K–970K tokens, and those sessions alone consumed 1.7 billion cache-read tokens in three days.

The `orchestrating-plans` skill in this plugin keeps the orchestrator thin. It holds only the plan path, the ledger path and one line per task; all the reading happens in subagents whose context is thrown away when the task ends.

Each task goes to one **task runner** subagent that owns it from start to finish: it implements, tests, commits, dispatches a fresh reviewer, fixes what the reviewer finds, gets a re-review and writes the ledger. Then it returns a single status line. The reviewer is always a fresh agent, never the one that wrote the code. Review depth follows risk: no reviewer for docs-only changes, a lighter model for small low-risk diffs, and the most capable model for schema, concurrency, auth, money or large diffs. A final whole-branch review always runs, because per-task reviews cannot see defects assembled across tasks.

The ledger (`.superpowers/sdd/<plan>/progress.md`, git-ignored) records every task, so an interrupted plan resumes where it stopped.

## Install

```
/plugin marketplace add jimbeveridge/claude-skills
/plugin install agent-orchestration@jimbeveridge-skills
```

Then ask Claude to execute a plan, for example: *"Execute docs/superpowers/plans/2026-01-10-search.md with orchestrating-plans."*

You can also hand it an approved spec that has no plan yet: it writes the plan first, sized and marked per [plan-format.md](skills/orchestrating-plans/plan-format.md), then runs it.

## Requirements

- Claude Code with subagents, plus `bash` and `git`.
- Works best with the [superpowers](https://github.com/obra/superpowers) plugin: it runs plans written by `superpowers:writing-plans` and hands off to `superpowers:using-git-worktrees` and `superpowers:finishing-a-development-branch`.

## Data handling

Everything stays in your repository and working tree. The skill sends nothing anywhere beyond the normal Claude Code session.

## License

MIT. The helper scripts `sdd-workspace`, `task-brief`, `review-package` and `sdd-repo`, and the reviewer prompts, are derived from superpowers (copyright (c) 2025 Jesse Vincent, MIT). See [skills/orchestrating-plans/LICENSE](skills/orchestrating-plans/LICENSE).
