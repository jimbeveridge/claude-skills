# The attention model

**Your attention is the scarce resource.** Claude Code makes code cheap. What
stays expensive is the developer's attention: reading, deciding, checking,
remembering. Getting better at Claude means spending attention only where
judgment is needed, and getting the rest back.

Five steps, ordered by who carries the work's context. Each step is a way of
working, not a rank: **for each task, pick the lowest step that will succeed.**
Higher steps cost overhead (ceremony, tokens, review time, rules to maintain).

| Step | You stop spending attention on | You spend it on | Impact |
|---|---|---|---|
| 1. Operator | — | reacting to concrete results, fast | speed on small and taste-driven work |
| 2. Collaborator | typing out solutions | options, tradeoffs, constraints | better decisions |
| 3. Delegator | checking every line | defining "done" and approving decisions | whole features while you do something else |
| 4. Orchestrator | holding state in your head | choosing what runs next | several streams at once |
| 5. Systems builder | repeating yourself | improving the setup | every future session starts smarter |

## 1. Operator: Claude as a fast pair of hands
Signs: one change or symptom per prompt; you react to each result; short
sessions; nothing carries over.
Right for: quick questions, small fixes, and **taste-driven work (visual
design, copy, feel) that Claude cannot judge**. Here a fast try-and-react
loop beats an hour spent perfecting a prompt.
Anti-behaviors:
- polishing a prompt instead of letting Claude try something;
- checking by eye what a tool can check (tests, overflow, contrast ratios);
- one reaction per round when you saw five problems;
- never writing down the calls you keep making, so every page starts from zero.

## 2. Collaborator: Claude as a thinking partner
Signs: you bring problems, not tasks; you ask for options and critique; you
state constraints and reasons; you correct Claude's premises, not only its
output; you check its view against outside sources.
Anti-behaviors: accepting a confident first framing; giving requirements
after the build ("also add X"); debating names with no decision rule.

## 3. Delegator: Claude as an owner of bounded work
Signs: a spec or plan with "done when" criteria Claude can check (tests,
CI); autonomy granted at a defined checkpoint ("merge once the review is
clean"); Claude verifies its own work; you approve decisions, not lines.
Move work here only once you can define it **and** Claude can check it.
Anti-behaviors: one-word approval of a long plan without reading its
decisions; "is this merged?" (no defined end state); delegating judgment
Claude doesn't have (design taste, product calls).

## 4. Orchestrator: many agents, one direction
Signs: parallel work (worktrees, subagents, plan runners) sized to your
review time; each agent has a scope, files it owns, and a standard report;
status comes from git and tools, not memory; the model fits the job; each
session has a written intent and is cut at phase boundaries.
Anti-behaviors: being the message bus between sessions; marathon sessions
with repeated auto-compaction; more parallel sessions than you can review;
full plan ceremony for small changes; the most expensive model for chores;
not knowing what a three-day-old session was for.

## 5. Systems builder: each session leaves the next one smarter
Signs: lessons written where they apply (a code comment, the nearest
CLAUDE.md, memory); a correction given a third time becomes a rule, skill or
hook; rituals automated (commands, hooks, status lines, scheduled tasks);
periodic review of your own usage; rules pruned when they stop paying.
Anti-behaviors: rules that only grow (each costs context in every session);
saving lessons only at session end; prose rules where a hook would enforce;
tooling that costs more than the friction it removes.

## The capability grid

People sit at different steps for different kinds of work, so rate each axis
1–5 per kind of work (e.g. backend, UI, ops, research, writing):

| Axis | What it measures |
|---|---|
| Intent | how well goals, constraints and "done" are defined, for work that can be defined |
| Loop speed | how cheap one try → react round is |
| Verification | who checks, and how automatically |
| Parallelism | how many streams run without losing track |
| Compounding | whether corrections become rules, skills or hooks |
| Economy | whether model, ceremony and attention match the stakes |

Anchors for scoring (1 / 3 / 5):

| Axis | 1 | 3 | 5 |
|---|---|---|---|
| Intent | one-line asks, requirements arrive after the build | goal and constraints stated; "done" sometimes | spec with "done when" Claude can check; decisions approved, not documents |
| Loop speed | one tweak per round, or an hour perfecting a prompt | quick drafts, reactions sometimes batched | variants side by side, batched reactions, recorded calls feed the next draft |
| Verification | the person checks everything by eye | Claude runs tests when asked | Claude verifies its own work by default (tests, CI, screenshots) where it can judge |
| Parallelism | one session at a time, or many that lose track | worktrees and subagents, status asked for by hand | parallel work with written intent, visible status, no human message bus |
| Compounding | the same corrections every session | lessons saved when asked | corrections become rules, skills or hooks; rituals automated; rules pruned |
| Economy | top model and full ceremony for everything | some model choice, some ceremony | model, ceremony and attention match the stakes by default |

The next move is the lowest cell on the work the person does most.

## Evidence → step, quick map

| Evidence in prompts or stats | Points to |
|---|---|
| Many one-change prompts on the same visual detail | step 1 loop; is it cheap? (variants, batched reactions, a design-calls file) |
| "wdyt?", options requested, premises corrected | step 2 strength |
| Spec/plan, then one-word approval, then "I made a mistake" / rework | step 3: approve decisions, not documents |
| "is this merged?", "what was that session?", "anything left to clean up?" | step 4: status not visible |
| "tell session X…", "negotiate with…" | step 4: user is the message bus |
| Sessions over 30 prompts, many days, repeated auto-compactions | step 4: cut at phase boundaries |
| Most turns on the top model, including chores | Economy |
| Same instruction repeated across sessions ("use a worktree") | step 5: make it a rule |
| "save the lessons", "clean up", "merge" typed every session | step 5: automate the ritual |
| Resent prompts (typo fixes) | step 1 habit: edit the queued prompt |
