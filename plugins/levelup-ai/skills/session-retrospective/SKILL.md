---
name: session-retrospective
description: Use when someone asks how to get better at using Claude or Claude Code, wants feedback on their own AI-assisted development habits, asks to review their past sessions, or says sessions feel slow, expensive, hard to track, or full of repeated corrections.
---

# Session retrospective

Diagnose how a developer spends their **attention** across their own Claude
Code sessions, and recommend the few changes that give back the most of it.

Code is cheap now; the developer's attention (reading, deciding, checking,
remembering) is the scarce resource. The model and its five steps are in
`references/model.md`: read it before writing the report. Paths below are
relative to this skill's folder (the folder that holds this SKILL.md);
give subagents absolute paths.

The report persuades through the person's **own evidence**: their counts,
their prompts in their own words. Generic advice from outside their sessions
doesn't.

## Steps

### 1. Agree the scope (skip if the request already gives it)
Ask at most one short question covering:
- The window: default 28 days.
- Which projects: default all.
- Whether they have questions they want answered. Answer those in the
  report.

### 2. Extract locally and cheaply
```
python3 <skill-dir>/scripts/extract_prompts.py <scratch-dir> --days 28
```
- `--project SUBSTR` keeps only matching project folders; `--exclude SUBSTR`
  skips folders (e.g. automated or scratch runs).
- It writes `stats.json` (deterministic counts) and `chunk<N>.txt` (the
  prompts the person typed, grouped by session; Claude's replies are left
  out).
- The window filters prompts by timestamp, so a long-lived session counts
  only its recent prompts.
- Check the printed exclusion counts: an `--exclude` that matched 0 folders
  was probably misspelled.
- Read `stats.json` yourself. Don't read the chunks yourself.

### 3. Read the chunks with a cheap model, in parallel
- Give each chunk to one subagent on the cheapest capable model (Haiku or
  Sonnet), all launched at once.
- Each reader gets the reader brief below and the path to its chunk.
- Wait for every reader's result before writing; results may arrive as
  separate messages.
- With no subagent tool: read `stats.json` and one chunk yourself, and say
  that the report rests on a sample.

**Reader brief** (send it as-is, with the chunk path filled in):
> Read all of `<chunk path>` (page through it with offset/limit). It holds a
> developer's own prompts to Claude Code, grouped by session; the
> assistant's replies are not included, so infer outcomes from their
> follow-ups. Using the five steps in `<absolute path to references/model.md>`,
> return at most 700 words:
> (1) For each kind of work you see (e.g. backend, UI, ops, research,
> writing): the step the person mostly works at, with 1–2 short quotes and
> dates.
> (2) Up to 5 anti-behaviors from the model, each with a quote and a rough
> count.
> (3) Instructions they repeated across sessions.
> (4) Up to 5 strengths, each with a quote.
> (5) Questions they asked about their own process.
> Quote, don't paraphrase. Skip secrets, tokens and personal data.
> Write no files.

### 4. Write the report, in exactly this shape

1. **Where your attention went.** 3–5 numbers from `stats.json`, each with
   what it costs them. For example: "119 one-word approvals: plans approved
   without reading their decisions"; "15 'is this merged?' questions:
   status you had to ask for"; "94% of turns on the top model, chores
   included."
2. **Your grid.** A table with one row per kind of work, columns for the
   six axes in the model, cells 1–5 with a short reason. Say plainly that
   the levels differ by kind of work.
3. **Three moves, no more.** Each move:
   - names the cell it raises;
   - gives the evidence, quoting their own prompt;
   - says the change in one sentence they could act on tomorrow;
   - says what attention they get back.

   To choose the three: rank the low cells by how much of their work that
   kind of work is (prompt share), then by the gap. Among equals, prefer
   the move that automates a step.

   Prefer moves that automate or remove a step (a command, a hook, a rule)
   over moves that ask for more discipline.
4. **Keep doing.** 3–5 strengths with evidence, so they know what not to
   change.
5. **Answers to their questions**, if they asked any.

Then offer to save the report, by default to
`~/session-retrospective-<YYYY-MM-DD>.md`: outside any repo, so it isn't
committed by accident. Don't create rules, skills or hooks unless they ask.

## Judgment rules
- **The lowest step that works is right.** Don't push work up a step it
  can't hold. If Claude can't judge the work (visual design, taste,
  product calls), the move is a cheaper try-and-react loop, not
  delegation: variants side by side, batched reactions, a running file of
  their design calls, and mechanical checks only.
- **Higher steps cost overhead.** Name ceremony that's out of proportion to
  the change (a full plan and review loop for a one-line tweak) as a cost.
- **Counts from the reader agents are estimates.** Add them up across chunks
  and mark them "about". Totals in `stats.json` (sessions, compactions,
  model share) are exact. Its pattern categories (`one_word_approvals`,
  `status_questions`, `ritual_prompts`) are approximate: cite one only if
  most of its examples are real instances; otherwise use the readers'
  count and say why.
- **`/clear`, `/restart` and `/compact` are good hygiene,** not a ritual to
  automate. Long, compacting sessions without them are the problem.
- **This is a private report.** Quote only the person's own words; their
  project names are fine. Leave out secrets, tokens and other people's
  names, and send nothing outside the session. If they want to share the
  report, offer a copy without project names.

## Common mistakes
| Mistake | Instead |
|---|---|
| Reading every transcript with the expensive model | Run the script, then cheap readers; the main model only synthesizes |
| One overall "level" for the person | The grid, per kind of work |
| Ten recommendations | Three moves; the rest can wait for the next review |
| Advice that would apply to anyone | Every move quotes their own prompt |
| Recommending they delegate design judgment | A faster loop plus a record of their design calls |
| "Write better prompts" | Name the exact missing piece (a "done when", the decisions to read, a constraint) |

---

Copyright (c) 2026 James E Beveridge. MIT License; see LICENSE.
