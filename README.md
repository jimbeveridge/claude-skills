# Claude Code skills

A Claude Code plugin marketplace by Jim Beveridge. Each plugin can be installed and turned on or off on its own.

## Install

```
/plugin marketplace add jimbeveridge/claude-skills
/plugin install orchestrating-plans@jimbeveridge-skills
```

Turn a plugin off or on with `/plugin` (Installed tab) or `claude plugin disable|enable <name>@jimbeveridge-skills`.

## Plugins

| Plugin | Skills | What it does |
|---|---|---|
| `orchestrating-plans` | `/orchestrating-plans:orchestrating-plans` | Runs a written implementation plan with one task-runner subagent per task, each with its own fresh reviewer, so the orchestrator's context stays small on long plans. |
| `session-retrospective` | `/session-retrospective:session-retrospective` | Reviews your past Claude Code sessions and recommends the few changes to how you work that would save the most time, tokens and repeated corrections. |
| `otel` | `/otel:adding-otel-instrumentation`, `/otel:deciding-otel-attributes`, `/otel:otel-conformance-review` | Adds OpenTelemetry instrumentation, chooses attribute keys and error text, and reviews a codebase against the OpenTelemetry docs and semantic conventions. |

### Requirements

- `orchestrating-plans` works best with the [superpowers](https://github.com/obra/superpowers) plugin installed: it reads plans written by `superpowers:writing-plans` and hands off to `superpowers:using-git-worktrees` and `superpowers:finishing-a-development-branch`. Its scripts need `bash` and `git`.
- `session-retrospective` reads your local session transcripts under `~/.claude/projects` and needs `python3`. Nothing leaves your machine except what the model reads.
- `otel-conformance-review` runs as a multi-agent Workflow and fetches pages from opentelemetry.io.

## Updates

Claude Code does **not** auto-update third-party marketplaces by default. To get updates automatically:
`/plugin` → Marketplaces → `jimbeveridge-skills` → enable auto-update.
Or update by hand: `claude plugin update <name>@jimbeveridge-skills`.

Each plugin carries a semver `version` in its `plugin.json`. Claude Code offers an update only when that version changes, so bump it with every change you want users to receive.

## License

MIT; see [LICENSE](LICENSE). Each skill folder carries its own `LICENSE`. `orchestrating-plans` includes scripts and prompts derived from [superpowers](https://github.com/obra/superpowers) (copyright (c) 2025 Jesse Vincent, MIT); its `LICENSE` holds that notice. The `otel` skills refer to the OpenTelemetry documentation (CC BY 4.0) and semantic conventions (Apache 2.0) by link and reproduce no text from them. OpenTelemetry is a trademark of The Linux Foundation. These plugins are not affiliated with or endorsed by Anthropic or the OpenTelemetry project.

## Development

```
claude plugin validate .
claude --plugin-dir ./plugins/otel        # try one plugin for a session
```
