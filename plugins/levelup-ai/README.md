# levelup-ai

The `levelup-ai` plugin contains the `session-retrospective` skill.

**Claude Code made code cheap. Your attention is now the expensive part.**

You may recognize some of these:

- You spend the day approving things, and some approvals come back to bite
  you.
- You open a session from three days ago and can't remember what it was
  for.
- You've told Claude the same thing in five different sessions.
- You run several sessions at once and end up carrying messages between
  them.
- Your usage climbed, and you're not sure what it bought.

None of these is about prompting. Each is about where your **attention**
goes: reading, deciding, checking, remembering. Getting better at Claude
means spending attention where only you can decide, and getting the rest
back.

`session-retrospective` is a [Claude Code skill](https://code.claude.com/docs/en/skills)
that reads your own past sessions and shows where your attention went.
It recommends the **three** changes that would give back the most.
Everything runs locally on your machine.

## Five steps for where your attention goes

| Step | You stop spending attention on | You spend it on | What you get |
|---|---|---|---|
| **1. Operator** | — | reacting to concrete results, fast | speed on small and taste-driven work |
| **2. Collaborator** | typing out solutions | options, tradeoffs, constraints | better decisions |
| **3. Delegator** | checking every line | defining "done", approving decisions | whole features while you do something else |
| **4. Orchestrator** | holding state in your head | choosing what runs next | several streams of work at once |
| **5. Systems builder** | repeating yourself | improving your setup | every future session starts smarter |

Two things make this different from most "level up your AI workflow"
advice.

**Pick the lowest step that works.** Higher steps cost overhead: ceremony,
tokens, review time, and rules to maintain. A one-line fix doesn't need a
spec, a plan and three review passes. Running heavy process on small
changes wastes attention just like doing everything by hand does.

**Some work belongs at step 1, on purpose.** Claude can't judge visual
design, copy or product feel well enough to own it. For that work, the
best loop is "let Claude try *something* now and react to it," not an
hour spent perfecting a prompt. The improvement is a cheaper loop:
- ask for variants side by side;
- give all your reactions in one message;
- keep a running file of your design decisions, so the next draft starts
  from them.

Delegation isn't the improvement there.

Nobody sits at one step for everything. You may delegate whole backend
features while still adjusting UI pixel by pixel. That's why the review
scores you on a **grid**: kinds of work (backend, UI, ops, research,
writing) against six axes. The axes are Intent, Loop speed, Verification,
Parallelism, Compounding and Economy. Your next move is the weakest cell
on the work you do most.

The full model, with the signs and anti-behaviors for each step, is in
[`references/model.md`](skills/session-retrospective/references/model.md).

## What the review gives you

The report always has the same five parts:

1. **Where your attention went.** Counts from your own sessions, each with
   what it cost you.
2. **Your grid.** One row per kind of work, scored 1–5 on each axis.
3. **Three moves, no more.** Each one quotes your own prompt as evidence,
   says the change in one sentence, and says what attention you get back.
4. **Keep doing.** Your strengths, so you know what not to change.
5. **Answers to your questions**, if you asked any.

An excerpt from a real report (details changed):

> **Where your attention went**
> - **94% of turns ran on the top model, chores included**, such as
>   "kill the test containers" or "who are my collaborators?".
> - **82 ritual prompts:** "merge to main", "save the lessons", "clean up
>   this session", typed again at the end of nearly every session.
> - **68 auto-compactions; 9 sessions over 30 prompts.** The longest ran
>   17 days, and its purpose was gone by the third compaction.
>
> **Move 2: make ending a session one command** (Compounding, 2 → 4)
> - **Evidence:** "Save the lessons first." / "clean up this session" /
>   "is this merged?"
> - **Change:** write one command that saves lessons, merges, cleans up and
>   prints a status block. Use it to close every session.
> - **You get back:** about 15 prompts a week, and every "is this
>   merged?".

## Install

In Claude Code:

```
/plugin marketplace add jimbeveridge/claude-skills
/plugin install levelup-ai@jimbeveridge-skills
```

Then, in any Claude Code session, ask: *"How can I get better at using
Claude Code? Review my last four weeks of sessions."*

Requirements: Claude Code, and Python 3.8+ for the extractor. It works
best when Claude can launch subagents, which it reads your sessions with.

## How it works, and what it costs

1. A small Python script (`skills/session-retrospective/scripts/extract_prompts.py`) reads Claude
   Code's local transcripts in `~/.claude/projects/`. It keeps **only the
   prompts you typed**, not Claude's replies or tool output, and computes
   exact counts:
   - sessions, model share and auto-compactions;
   - one-word approvals, status questions, ritual prompts and re-sent
     prompts.
2. Cheap models (Haiku or Sonnet) read your prompts in parallel chunks.
   Each returns a short summary with quotes.
3. Your main model reads only those summaries and the counts, then writes
   the report.

Your expensive model never reads the raw transcripts. On one developer's
four weeks (about 300 sessions and 2,000 prompts), extraction took about
a second. Reading took a few minutes of parallel cheap-model work.

## Privacy

- The extractor reads local files and sends nothing anywhere. The only
  data that leaves your machine is what Claude Code itself sends to the
  model during the review.
- The report quotes only your own words and leaves out secrets, tokens
  and other people's names.
- It's saved, if you ask, to `~/session-retrospective-<date>.md`, outside any
  repository, so it doesn't get committed by accident.
- To share it, ask for a copy without project names.
- `--project` and `--exclude` limit which projects are read. Exclude
  folders from automated or scratch runs, which aren't your typing.

## Limits

- It sees what you typed, not what Claude did. It infers outcomes from
  your follow-ups ("no, I meant…", "is this merged?"), so counts from the
  readers are estimates and marked as such.
- The grid scores are judgment, anchored by the descriptions in
  `model.md`. They're a mirror, not a benchmark.
- It reads Claude Code transcripts only, not claude.ai chats or other
  tools.

## Running it again

Run it again a month after acting on the three moves. The counts tell you
whether the change stuck, such as fewer "is this merged?" questions and
fewer compactions.

## License

MIT License. Copyright (c) 2026 James E Beveridge. See [LICENSE](skills/session-retrospective/LICENSE).
