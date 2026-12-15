export const meta = {
  name: 'otel-conformance-review',
  description: 'Compare a codebase\'s OpenTelemetry usage with opentelemetry.io guidance per area, then adversarially verify each area',
  phases: [
    { title: 'Review', detail: 'one reviewer per area' },
    { title: 'Verify', detail: 'one skeptic per area' },
  ],
}

// args: { context, files, rules, areas: [{key, title, docs[], focus}], model? }
// Report-only: no agent edits files. Returns [{area, title, review, verify}].

const A = args || {}
if (!Array.isArray(A.areas) || A.areas.length === 0) throw new Error('args.areas must be a non-empty array')
const MODEL = A.model || 'sonnet'

const COMMON = `You are reviewing how a codebase uses OpenTelemetry against the official guidance at opentelemetry.io. This is REPORT-ONLY: make NO edits to any file, no commits.

CODEBASE CONTEXT:
${A.context || '(none given)'}

FILES (read what your area needs with Read/Grep, using offset/limit):
${A.files || '(none given: locate the telemetry setup and span call sites yourself)'}

PROJECT RULES THAT CONSTRAIN ANY RECOMMENDATION (a fix that breaks one of these is wrong):
${A.rules || '(none given)'}

Docs: read the listed opentelemetry.io pages with WebFetch (if you have no WebFetch tool, use the Agent tool with subagent_type "web-fetch", giving it the URL and asking for the verbatim normative text you need). Follow links only to pages for this codebase's language, language-neutral specs, or its cloud platform. IGNORE other languages, the browser SDK, the Collector, Kubernetes/Operator, other cloud providers, eBPF, and the demo, unless the context says the codebase uses them. Quote doc text VERBATIM, and record each requirement's level (MUST / SHOULD / MAY / Required / Conditionally Required / Recommended / Opt-In) and stability (Stable / Release Candidate / Development).

Judgement rules:
- A finding needs: the doc quote + URL, exact code reference(s) as path:line that you OPENED, what the code does now, and the concrete change.
- If the codebase's design docs record a deliberate deviation, classify it "deliberate" and say whether the stated reason still holds. Do not call it a bug.
- Never recommend recording exception messages, status descriptions, raw URLs/queries, raw client IPs or query literals unless the project rules allow it. The spec itself warns that messages may be sensitive.
- Count duplication precisely: span status + error.type is NOT an exception record.
- Also list what is already correct ("conforming"), briefly.
- Prefer few, solid, well-cited findings. Severity: high = wrong or misleading telemetry, or a Stable MUST violated; medium = a Stable SHOULD violated or a real clarity gap; low = polish or a Development-status convention.`

const FINDINGS_SCHEMA = {
  type: 'object',
  properties: {
    area: { type: 'string' },
    docsRead: { type: 'array', items: { type: 'string' } },
    findings: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          title: { type: 'string' },
          severity: { type: 'string', enum: ['high', 'medium', 'low'] },
          classification: { type: 'string', enum: ['gap', 'deviation', 'deliberate', 'clarity'] },
          docUrl: { type: 'string' },
          docQuote: { type: 'string' },
          docLevelAndStability: { type: 'string' },
          codeRefs: { type: 'array', items: { type: 'string' } },
          currentBehavior: { type: 'string' },
          recommendedChange: { type: 'string' },
        },
        required: ['id', 'title', 'severity', 'classification', 'docUrl', 'docQuote', 'docLevelAndStability', 'codeRefs', 'currentBehavior', 'recommendedChange'],
      },
    },
    conforming: { type: 'array', items: { type: 'string' } },
    proposedRuleText: { type: 'string' },
  },
  required: ['area', 'docsRead', 'findings', 'conforming'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          verdict: { type: 'string', enum: ['confirmed', 'modified', 'refuted'] },
          reason: { type: 'string' },
          correctedSeverity: { type: 'string', enum: ['high', 'medium', 'low'] },
          correctedRecommendation: { type: 'string' },
        },
        required: ['id', 'verdict', 'reason'],
      },
    },
    missedIssues: { type: 'array', items: { type: 'string' } },
    ruleTextCritique: { type: 'string' },
  },
  required: ['verdicts'],
}

const reviewPrompt = (a) => `${COMMON}

YOUR AREA: ${a.title} (key "${a.key}").

Docs to read:
${a.docs.map((d) => '- ' + d).join('\n')}

What to check:
${a.focus}

Return structured output with area="${a.key}". Prefix finding ids with "${a.key}-".`

const verifyPrompt = (a, review) => `${COMMON}

You are an adversarial CHECKER for the area "${a.title}". A reviewer produced the findings below. For EACH finding, try to refute it:
1. Open every cited path:line. Does the code really do what is claimed? Is the behaviour handled elsewhere (grep for it)? Is the premise true at all?
2. Re-fetch the doc URL. Does the quote exist verbatim, and does it say what the finding claims (level and stability)? If you cannot confirm the quote, the verdict is "refuted".
3. Is it a deliberate, documented decision whose reason still holds? Then it is not a defect: mark it "modified" and say so.
4. Is the severity right? Is the recommendation correct, and safe under the PROJECT RULES above? Does it contradict an existing project rule?
Verdict "confirmed", "modified" (real, but severity or fix needs correcting: give correctedSeverity / correctedRecommendation), or "refuted". When uncertain, default to refuted.
Also list up to 3 clearly MISSED issues in this area, each with path:line and a doc URL. Look especially for PII or free text flowing into telemetry attributes or events. If proposedRuleText is present, critique it in ruleTextCritique: does it contradict existing project rules, the current code, or itself?

FINDINGS:
${JSON.stringify(review, null, 1)}`

const results = await pipeline(
  A.areas,
  (a) => agent(reviewPrompt(a), { label: `review:${a.key}`, phase: 'Review', schema: FINDINGS_SCHEMA, model: MODEL }),
  (review, a) =>
    review && Array.isArray(review.findings)
      ? agent(verifyPrompt(a, review), { label: `verify:${a.key}`, phase: 'Verify', schema: VERDICT_SCHEMA, model: MODEL })
          .then((verify) => ({ area: a.key, title: a.title, review, verify }))
      : { area: a.key, title: a.title, review, verify: null },
)

const out = results.filter(Boolean)
const missing = A.areas.filter((a) => !out.some((r) => r.area === a.key && r.review)).map((a) => a.key)
if (missing.length) log(`No review returned for: ${missing.join(', ')}`)
return out
