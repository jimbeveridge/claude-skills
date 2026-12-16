# agent-orchestration

The `agent-orchestration` plugin contains the `orchestrating-plans` skill.

Runs a written implementation plan with subagents while keeping the main session's context small.

A long plan run by one controller session gets expensive: the controller reads every diff, every review and every test log, and each of those is re-read on every later turn. In the runs that led to this skill, controller contexts grew to 400K–970K tokens. `orchestrating-plans` keeps the orchestrator thin. It holds only the plan path, the ledger path and one line per task.

Each task goes to one **task runner** subagent that owns it from start to finish: it implements, tests, commits, dispatches a fresh reviewer, fixes what the reviewer finds, gets a re-review and writes the ledger. Then it returns a single status line. The reviewer is always a fresh agent, never the one that wrote the code. Review depth follows risk: no reviewer for docs-only changes, a lighter model for small low-risk diffs, and the most capable model for schema, concurrency, auth, money or large diffs. A final whole-branch review always runs, because per-task reviews cannot see defects assembled across tasks.

The ledger (`.superpowers/sdd/<plan>/progress.md`, git-ignored) records every task, so an interrupted plan resumes where it stopped.

## Install

```
/plugin marketplace add jimbeveridge/claude-skills
/plugin install agent-orchestration@jimbeveridge-skills
```

Then ask Claude to execute a plan, for example: *"Execute docs/superpowers/plans/2026-01-10-search.md with orchestrating-plans."*

## Requirements

- Claude Code with subagents, plus `bash` and `git`.
- Works best with the [superpowers](https://github.com/obra/superpowers) plugin: it runs plans written by `superpowers:writing-plans` and hands off to `superpowers:using-git-worktrees` and `superpowers:finishing-a-development-branch`.

## Data handling

Everything stays in your repository and working tree. The skill sends nothing anywhere beyond the normal Claude Code session.

## License

MIT. The helper scripts `sdd-workspace`, `task-brief`, `review-package` and `sdd-repo`, and the reviewer prompts, are derived from superpowers (copyright (c) 2025 Jesse Vincent, MIT). See [skills/orchestrating-plans/LICENSE](skills/orchestrating-plans/LICENSE).
