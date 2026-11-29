export const meta = {
  name: 'arc-loop-revise',
  description: 'Arc Loop round 4: revise refuted theses per reviewer fixes, goal-seek a target the evidence supports, re-review, synthesize',
  whenToUse: 'After arc-loop-theses and ledger_tools.py save-theses, when reviewers refuted theses. args: {run_date: "YYYY-MM-DD", thesis_ids: ["id", ...], max_rounds?: 1}. Uses no metered or paid tools.',
  phases: [
    { title: 'Revise', detail: 'apply reviewer fixes, drop invalidated evidence, goal-seek a feasible target' },
    { title: 'Review', detail: 'one reviewer per thesis, three lenses, re-runs the goal-seek' },
    { title: 'Synthesize', detail: 'rank what survived, lessons, playbook' },
  ],
}

const RUN_DATE = args.run_date
const IDS = args.thesis_ids || []
const MAX_ROUNDS = args.max_rounds ?? 1
const TOOLS = 'python3 -I arc-loop/engine/ledger_tools.py'
const GS = 'python3 -I arc-loop/engine/goalseek.py'

const RULES = `RULES FOR TOOLS: use only Bash, WebSearch (at most 2 searches, mode "standard") and the QuickBooks benchmark tool if you need it. Do NOT use Firecrawl, Composio execution, or Carbon Arc text_to_insight / framework_to_insight: nothing that bills money or consumes credits. Do not cat large ledger files; use the lookups named below.`

const CONTEXT = `Read first, with Bash: \`cat arc-loop/prompts/operator_profile.md\` (who this is for: a solo operator with about 40-60 side hours a month) and \`cat arc-loop/ledger/runs/${RUN_DATE}/fills.md\` (verification queries that corrected earlier signals; they override anything a thesis cites). To check a Carbon Arc number: \`${TOOLS} signals ${RUN_DATE} "<entity or lens text>"\`.`

const GOALSEEK_DOC = `GOAL-SEEK ENGINE (deterministic, run it yourself with Bash):
  ${GS} --model deal --set deal_value=4000 --set close_rate=0.1 ... simulate          # month table; the last column is cumulative founder hours
  ${GS} --model deal --set ... solve --solve close_rate --target cum_net@6=20000        # value of one lever needed to hit a target
  ${GS} --model subscription --set ... sensitivity --metric mrr@12                     # which lever matters most
Models and parameter keys:
  subscription: price, leads_per_month, lead_growth, conversion, churn, cac, gross_margin, fixed_cost_month, upfront_cost, build_months, hours_per_month, horizon_months
  deal: deal_value, cost_per_deal, prospects_per_month, prospect_growth, close_rate, hours_per_deal, hours_prospecting_month, hours_build_month, fixed_cost_month, upfront_cost, build_months, horizon_months
  (subscription also takes upfront_cost.) Put validation-test and set-up costs in upfront_cost and founder hours before selling in hours_build_month.
Metrics: mrr@N, cum_net@N, cum_revenue@N, customers@N, profit_per_hour@N, sales@N, p_zero_sales@N, payback (N = month).
The simulate summary prints expected_sales_total and p_zero_sales (the chance of no sale at all). State outcomes in whole sales: 1.4 expected sales is still a 25% chance of none.
In the deal model monthly hours = hours_prospecting_month + closed deals x hours_per_deal; read cumulative hours from simulate and divide by months sold.`

const REVISED_SCHEMA = {
  type: 'object',
  properties: {
    id: { type: 'string' }, title: { type: 'string' }, type: { type: 'string', enum: ['company', 'quick_buck'] },
    one_liner: { type: 'string' }, target_customer: { type: 'string' }, offer: { type: 'string' }, price_point: { type: 'string' },
    why_now: { type: 'array', items: { type: 'string' }, description: 'Each item starts with its basis in brackets: [carbon arc], [web], [benchmark] or [assumption to test]' },
    ai_leverage: { type: 'string' }, customer_capture: { type: 'string' }, moat: { type: 'string' },
    first_30_days: { type: 'array', items: { type: 'string' } },
    model: { type: 'string', enum: ['subscription', 'deal'] },
    params: { type: 'object', additionalProperties: { type: 'number' } },
    primary_goal: { type: 'object', properties: { metric: { type: 'string' }, target: { type: 'number' }, solve_for: { type: 'string' } }, required: ['metric', 'target', 'solve_for'] },
    goalseek_result: { type: 'object', properties: {
      command: { type: 'string' }, required_value: { type: 'number' }, evidence_backed_value: { type: 'number', description: 'the lever value the plan assumes' },
      lever_basis: { type: 'string', enum: ['measured', 'sourced_benchmark', 'researcher_estimate'], description: 'where that value comes from; be honest, most are researcher_estimate' },
      feasible: { type: 'boolean' }, founder_hours_per_month: { type: 'number' }, p_zero_sales_by_goal_month: { type: 'number' }, note: { type: 'string' } },
      required: ['command', 'required_value', 'evidence_backed_value', 'lever_basis', 'feasible', 'founder_hours_per_month', 'p_zero_sales_by_goal_month', 'note'] },
    validation_tests: { type: 'array', items: { type: 'object', properties: {
      test: { type: 'string' }, cost_usd: { type: 'number' }, days: { type: 'number' }, pass_criterion: { type: 'string' }, kill_criterion: { type: 'string' } },
      required: ['test', 'cost_usd', 'days', 'pass_criterion', 'kill_criterion'] } },
    changes: { type: 'array', items: { type: 'string' }, description: 'what changed from the previous draft and which reviewer point it answers' },
    dropped_evidence: { type: 'array', items: { type: 'string' } },
    risks: { type: 'array', items: { type: 'string' } },
    fit_score: { type: 'number' },
  },
  required: ['id', 'title', 'type', 'one_liner', 'target_customer', 'offer', 'price_point', 'why_now', 'ai_leverage', 'customer_capture', 'moat', 'first_30_days', 'model', 'params', 'primary_goal', 'goalseek_result', 'validation_tests', 'changes', 'dropped_evidence', 'risks', 'fit_score'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    thesis_id: { type: 'string' },
    verdicts: { type: 'array', items: { type: 'object', properties: {
      lens: { type: 'string', enum: ['demand_real', 'solo_execution', 'data_misread'] },
      refuted: { type: 'boolean' }, confidence: { type: 'number' },
      reasoning: { type: 'string' }, strongest_counterargument: { type: 'string' }, fix_if_any: { type: 'string' } },
      required: ['lens', 'refuted', 'confidence', 'reasoning', 'strongest_counterargument', 'fix_if_any'] } },
    goalseek_check: { type: 'object', properties: {
      command: { type: 'string' }, solved_value: { type: 'number' }, matches_thesis: { type: 'boolean' }, plausible: { type: 'boolean' },
      founder_hours_per_month: { type: 'number' }, note: { type: 'string' } },
      required: ['command', 'solved_value', 'matches_thesis', 'plausible', 'founder_hours_per_month', 'note'] },
  },
  required: ['thesis_id', 'verdicts', 'goalseek_check'],
}

const SYNTH_SCHEMA = {
  type: 'object',
  properties: {
    ranked: { type: 'array', items: { type: 'object', properties: {
      thesis_id: { type: 'string' }, rank: { type: 'integer' }, score: { type: 'number' }, title: { type: 'string' }, type: { type: 'string' },
      verdict_summary: { type: 'string' }, why_it_wins: { type: 'string' }, next_action_this_week: { type: 'string' } },
      required: ['thesis_id', 'rank', 'score', 'title', 'type', 'verdict_summary', 'why_it_wins', 'next_action_this_week'] } },
    lessons: { type: 'array', items: { type: 'object', properties: { lesson: { type: 'string' }, grounded_in: { type: 'array', items: { type: 'string' } } }, required: ['lesson', 'grounded_in'] } },
    playbook: { type: 'array', items: { type: 'object', properties: { step: { type: 'string' }, why: { type: 'string' }, data_backing: { type: 'string' } }, required: ['step', 'why', 'data_backing'] } },
    quick_buck_shortlist: { type: 'array', items: { type: 'object', properties: { thesis_id: { type: 'string' }, expected_net_90d_usd: { type: 'number' }, hours_90d: { type: 'number' }, risk: { type: 'string' } }, required: ['thesis_id', 'expected_net_90d_usd', 'hours_90d', 'risk'] } },
    rerun_next_loop: { type: 'array', items: { type: 'string' } },
  },
  required: ['ranked', 'lessons', 'playbook', 'quick_buck_shortlist', 'rerun_next_loop'],
}

function revisePrompt(w, round) {
  const source = w.prior
    ? `PREVIOUS REVISION (JSON): ${JSON.stringify(w.prior.revised)}\nITS REVIEW (JSON): ${JSON.stringify(w.prior.review)}\nThe original draft, its research and first reviews: \`${TOOLS} thesis ${RUN_DATE} ${w.id}\`.`
    : `Load the draft, its research findings and the reviewers' verdicts: \`${TOOLS} thesis ${RUN_DATE} ${w.id}\`. If it has fewer than three verdicts, the review was cut short: apply the same standards the other reviewers used (evidence must reach THIS buyer; the goal must fit the hours; cite nothing fills.md corrected).`
  return `You are the reviser in the Arc Loop (run ${RUN_DATE}, revision round ${round}) for thesis "${w.id}". Reviewers refuted or did not finish reviewing the previous draft. Produce the strongest HONEST version of this opportunity, or a clearly smaller one if that is all the evidence supports.

${CONTEXT}
${source}

${RULES}

WHAT A GOOD REVISION DOES:
1. Applies each reviewer's fix_if_any unless you can show it is wrong; list every change in "changes" with the reviewer point it answers.
2. Removes every why_now item that the reviewers or fills.md invalidated and lists it in "dropped_evidence". Category-level Carbon Arc numbers may stay only as background direction, labelled [carbon arc], never as proof that this buyer pays. Evidence from the research findings is [web] or [benchmark]. Anything not evidenced is an [assumption to test].
3. Turns each unproven assumption into a validation test with a cost, a duration, a pass criterion and a kill criterion. Prefer tests that take money before work (prepaid pilots, paid per-unit offers) and warm-network channels before cold outreach.
4. Sets params from the research findings' adjusted_params and the reviewers' numbers, not from hope.
5. USES GOAL-SEEK TO SET THE GOAL. Start from the evidence-backed value of the main lever (close_rate or conversion from the research), run simulate to see what that delivers and how many founder hours it takes, then choose a primary_goal the model reaches with the solved lever at or below the evidence-backed value and founder hours at or below 60 a month. Record the exact solve command, the required value, the evidence-backed value and monthly founder hours in goalseek_result. If no worthwhile goal is feasible, say so in goalseek_result.note and set feasible false.

${GOALSEEK_DOC}

Keep the id "${w.id}". Return only the structured object.`
}

function reviewPrompt(rev) {
  return `You are the adversarial reviewer in the Arc Loop (run ${RUN_DATE}) for the REVISED thesis below. An earlier draft was refuted. Judge this revision through three lenses and return one verdict per lens.

REVISED THESIS (JSON): ${JSON.stringify(rev)}

${CONTEXT}
The earlier draft, its research findings and the first reviews: \`${TOOLS} thesis ${RUN_DATE} ${rev.id}\`.

${RULES}

FIRST re-run the goal-seek yourself with the thesis params and primary_goal and fill goalseek_check: does the solved value match what the thesis reports, is that value plausible against the research evidence, and do monthly founder hours fit about 60?
${GOALSEEK_DOC}

LENSES:
- demand_real: does any claim about this buyer paying this price still rest on evidence that does not reach the buyer? A claim honestly labelled [assumption to test] with a cheap, decisive test is not a refutation by itself; refute if the test would not settle the question, or if the evidence already points against it.
- solo_execution: can one operator with about 50 side hours a month deliver and sell this at the stated params? Refute if hours, sales cycle, licensing or trust requirements do not close even on the thesis's own numbers.
- data_misread: is any remaining number misread, double counted, small-base, partial-period or corrected by fills.md? Refute if a surviving why_now item or param depends on such a number.

STANDARD: refuted = true only when you can name a specific, material flaw that would make the thesis fail or mislead as written. Default to refuted = true when a core claim is still asserted without evidence or a test. Do not refute for uncertainty the thesis already declares and tests. Be concrete; fix_if_any is the one change that would clear your lens. Return only the structured object with exactly three verdicts.`
}

log(`Arc Loop revise: ${IDS.length} theses, up to ${MAX_ROUNDS} round(s)`)
const finalById = {}
let work = IDS.map(id => ({ id, prior: null }))
for (let round = 1; round <= MAX_ROUNDS && work.length; round++) {
  const out = await pipeline(
    work,
    w => agent(revisePrompt(w, round), { label: `revise:${w.id}:r${round}`, phase: 'Revise', schema: REVISED_SCHEMA }),
    (rev, w) => agent(reviewPrompt(rev), { label: `review:${w.id}:r${round}`, phase: 'Review', schema: REVIEW_SCHEMA })
      .then(review => {
        const verdicts = (review && review.verdicts) || []
        const refutations = verdicts.filter(v => v.refuted).length
        return { id: w.id, round, revised: rev, review, refutations, review_complete: verdicts.length === 3, survives: verdicts.length === 3 && refutations <= 1 }
      }),
  )
  const done = out.filter(Boolean)
  for (const o of done) finalById[o.id] = o
  log(`round ${round}: ${done.filter(o => o.survives).length}/${done.length} revised theses survive review`)
  work = done.filter(o => !o.survives).map(o => ({ id: o.id, prior: o }))
}
const revisions = Object.values(finalById)

phase('Synthesize')
const compact = revisions.map(o => ({
  id: o.id, round: o.round, survives: o.survives, refutations: o.refutations,
  thesis: { title: o.revised.title, type: o.revised.type, one_liner: o.revised.one_liner, target_customer: o.revised.target_customer, offer: o.revised.offer, price_point: o.revised.price_point,
    why_now: o.revised.why_now, customer_capture: o.revised.customer_capture, model: o.revised.model, params: o.revised.params, primary_goal: o.revised.primary_goal,
    goalseek_result: o.revised.goalseek_result, validation_tests: o.revised.validation_tests, dropped_evidence: o.revised.dropped_evidence, fit_score: o.revised.fit_score },
  verdicts: ((o.review && o.review.verdicts) || []).map(v => ({ lens: v.lens, refuted: v.refuted, confidence: v.confidence, reasoning: v.reasoning, fix_if_any: v.fix_if_any })),
  goalseek_check: o.review && o.review.goalseek_check,
}))
const synthesis = await agent(`You are the managing partner of the Arc Loop (run ${RUN_DATE}). Every first-draft thesis was refuted by adversarial reviewers, mostly because category-level Carbon Arc numbers did not reach the niche buyer and the goals did not fit the operator's hours. The theses were then revised, goal-seeked to targets the evidence supports, and reviewed again. Below are the revised theses with their verdicts.

${CONTEXT} Also read \`cat arc-loop/ledger/runs/${RUN_DATE}/headlines.json\` (one headline per data lens).
${RULES}

REVISED THESES AND REVIEWS (JSON): ${JSON.stringify(compact)}

Produce:
- ranked: every revised thesis, survivors first. score in 0-1 = evidence strength x operator fit x feasibility x (1 - refutation risk). verdict_summary says plainly what the reviewers concluded. next_action_this_week is one concrete action, preferably the first validation test.
- lessons: 6 to 9 lessons about building a company in the AI age, each grounded in something specific from this run: a data lens, a correction in fills.md, a reviewer finding, or a goal-seek result. Include what this run showed about the limits of alternative data and about AI agents doing the analysis.
- playbook: 7 steps the operator can follow, each with why and the data behind it.
- quick_buck_shortlist: only theses that can plausibly produce cash within 90 days, with expected 90-day net and hours taken from the goal-seek params, and the main risk.
- rerun_next_loop: what to query or test next loop and what result would change the ranking.
Be concrete and skeptical. No filler. Return only the structured object.`,
  { label: 'synthesis', phase: 'Synthesize', schema: SYNTH_SCHEMA })

return { run_date: RUN_DATE, rounds: MAX_ROUNDS, revisions, survivors: revisions.filter(o => o.survives).map(o => o.id), synthesis }
