export const meta = {
  name: 'arc-loop-critic',
  description: 'Arc Loop round 3: completeness critic over the ledger, then bounded gap-fill scouts',
  whenToUse: 'After arc-loop-scouts (and optionally arc-loop-theses). args: {run_date, max_calls?: 6, max_fills?: 3}',
  phases: [
    { title: 'Critique', detail: 'what lens, claim or source is missing or unverified' },
    { title: 'Fill', detail: 'bounded scouts for the cheapest high-value gaps' },
  ],
}

const RUN_DATE = args.run_date
const MAX_CALLS = args.max_calls || 6
const MAX_FILLS = args.max_fills || 3

const CRITIQUE_SCHEMA = {
  type: 'object',
  properties: {
    coverage_summary: { type: 'string' },
    missing_or_weak: { type: 'array', items: { type: 'object', properties: {
      what: { type: 'string' }, why_it_matters: { type: 'string' }, severity: { type: 'string', enum: ['high', 'medium', 'low'] } }, required: ['what', 'why_it_matters', 'severity'] } },
    unverified_claims: { type: 'array', items: { type: 'object', properties: { claim: { type: 'string' }, used_by: { type: 'string' }, how_to_verify: { type: 'string' } }, required: ['claim', 'how_to_verify'] } },
    fills: { type: 'array', items: { type: 'object', properties: {
      key: { type: 'string' }, title: { type: 'string' }, budget_calls: { type: 'integer' }, recipe: { type: 'string', description: 'exact, safe Carbon Arc recipe following the rulebook (template shapes, validated ids, ≤4 entities per framework call)' },
      value: { type: 'string', description: 'what decision this changes' } }, required: ['key', 'title', 'budget_calls', 'recipe', 'value'] },
      description: 'ordered by value per billed call; total budget_calls must not exceed the cap' },
    skip: { type: 'array', items: { type: 'string' }, description: 'gaps deliberately not filled and why (too expensive, unsafe shape, low value)' },
  },
  required: ['coverage_summary', 'missing_or_weak', 'unverified_claims', 'fills', 'skip'],
}

const SIGNAL_SCHEMA = {
  type: 'object',
  properties: {
    lens: { type: 'string' }, headline: { type: 'string' },
    signals: { type: 'array', items: { type: 'object', properties: {
      entity: { type: 'string' }, entity_type: { type: 'string' }, metric: { type: 'string' },
      direction: { type: 'string', enum: ['up', 'down', 'flip', 'qualitative'] }, magnitude: { type: 'number' },
      magnitude_kind: { type: 'string', enum: ['yoy', 'accel', 'share_shift', 'level', 'narrative'] },
      period: { type: 'string' }, baseline_period: { type: 'string' }, evidence: { type: 'string' }, why_it_matters: { type: 'string' },
      confidence: { type: 'number' }, carc_ids: { type: 'array', items: { type: 'integer' } } },
      required: ['entity', 'entity_type', 'metric', 'direction', 'magnitude', 'magnitude_kind', 'period', 'evidence', 'why_it_matters', 'confidence'] } },
    billed_calls: { type: 'array', items: { type: 'object', properties: { tool: { type: 'string' }, question_or_params: { type: 'string' }, price_usd: { type: 'number' }, rows: { type: 'integer' }, last_data_refresh: { type: 'string' }, misroute: { type: 'boolean' } }, required: ['tool', 'question_or_params', 'price_usd', 'rows'] } },
    total_spend_usd: { type: 'number' }, data_gaps: { type: 'array', items: { type: 'string' } }, raw_files: { type: 'array', items: { type: 'string' } },
  },
  required: ['lens', 'headline', 'signals', 'billed_calls', 'total_spend_usd', 'data_gaps', 'raw_files'],
}

phase('Critique')
const critique = await agent(`You are the completeness critic of the Arc Loop (run ${RUN_DATE}). Read, with Bash: arc-loop/prompts/scout_preamble.md (the rulebook: pricing, safe shapes), arc-loop/prompts/operator_profile.md, arc-loop/ledger/runs/${RUN_DATE}/headlines.json, arc-loop/ledger/runs/${RUN_DATE}/signals_compact.json, arc-loop/ledger/budget.json, \`ls arc-loop/ledger/raw/\`, and if present arc-loop/ledger/runs/${RUN_DATE}/theses.json (look at results[].thesis.why_now and verdicts[].reasoning for claims that rest on thin data) and arc-loop/ledger/runs/${RUN_DATE}/signals.json (scouts[].data_gaps lists what each scout could not buy).

Ask: which modality was not run, which claim is unverified, which source was not read? Which single additional Carbon Arc call would most change the ranking of opportunities for THIS operator (B2B, easy capture, arbitrage)? Propose at most ${MAX_FILLS} fills with a TOTAL of at most ${MAX_CALLS} billed calls, each with a recipe that strictly follows the rulebook (same-quarter ranking template across years; framework_to_insight with validated ids and ≤4 entities; narrative questions; no dimension filters; no list shape). Prefer fills that verify a flagship claim (e.g. a +80% category with a tiny dollar base) or cover a lens that returned nothing. Return only the structured object.`,
  { label: 'critic', phase: 'Critique', schema: CRITIQUE_SCHEMA })

const fills = (critique ? critique.fills : []).slice(0, MAX_FILLS)
let remaining = MAX_CALLS
const planned = []
for (const f of fills) { if (f.budget_calls <= remaining) { planned.push(f); remaining -= f.budget_calls } }
log(`critic proposed ${fills.length} fills; running ${planned.length} within ${MAX_CALLS} calls`)

phase('Fill')
const fillResults = await parallel(planned.map(f => () => agent(`You are the "${f.key}" gap-fill scout in the Arc Loop (run ${RUN_DATE}). Lens: ${f.title}.

FIRST: run \`cat arc-loop/prompts/scout_preamble.md\` and obey every rule. Load the Carbon Arc tools with ToolSearch as it says.
HARD BUDGET: at most ${f.budget_calls} billed calls. On "Not enough tokens" stop; on "Couldn't find that entity" halve the batch and retry once.
WHY THIS FILL: ${f.value}
RECIPE: ${f.recipe}
RECORD-KEEPING: save every billed table to arc-loop/ledger/raw/${RUN_DATE}_${f.key}_<n>.md with a metadata header line; do all growth math with arc-loop/engine/momentum.py.
OUTPUT: the structured object only; lens = "${f.key}".`, { label: `fill:${f.key}`, phase: 'Fill', schema: SIGNAL_SCHEMA })))

return { run_date: RUN_DATE, critique, fills_run: planned.map(f => f.key), fill_results: fillResults.filter(Boolean),
  total_spend_usd: fillResults.filter(Boolean).reduce((s, r) => s + (r.total_spend_usd || 0), 0) }
