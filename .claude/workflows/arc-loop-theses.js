export const meta = {
  name: 'arc-loop-theses',
  description: 'Arc Loop round 2: momentum signals -> opportunity theses from 5 angles -> shortlist -> web/benchmark research -> 3-lens adversarial verify -> synthesis',
  whenToUse: 'After arc-loop-scouts and ledger_tools.py save-signals. args: {run_date: "YYYY-MM-DD", n_signals?: 146}. Reads the ledger files itself; uses no metered or paid tools.',
  phases: [
    { title: 'Theses', detail: '5 angle generators over the full signal set' },
    { title: 'Shortlist', detail: 'dedupe and pick 10-12 distinct theses' },
    { title: 'Research', detail: 'web + industry benchmarks per thesis' },
    { title: 'Verify', detail: '3 adversarial lenses per thesis' },
    { title: 'Synthesize', detail: 'rank, lessons, playbook' },
  ],
}

const RUN_DATE = args.run_date
const N_SIGNALS = args.n_signals || 'all'
// Agents read these files themselves (they have Bash); keeps prompts small and the ledger authoritative.
const SIGNALS_FILE = `arc-loop/ledger/runs/${RUN_DATE}/signals_compact.json`
const HEADLINES_FILE = `arc-loop/ledger/runs/${RUN_DATE}/headlines.json`
const PROFILE_FILE = 'arc-loop/prompts/operator_profile.md'
const READ_CONTEXT = `FIRST, read the context files with Bash: \`cat ${PROFILE_FILE}\` (who this is for), \`cat ${HEADLINES_FILE}\` (one headline per data lens), and \`cat ${SIGNALS_FILE}\` (${N_SIGNALS} momentum signals as JSON: lens, entity, metric, direction, magnitude, magnitude_kind, period, evidence, why_it_matters, confidence). Read all of them before thinking.`
// Research, review, shortlist and synthesis agents get a light context: they look signals up instead of loading all of them.
const LIGHT_CONTEXT = `FIRST, read with Bash: \`cat ${PROFILE_FILE}\` (who this is for), \`cat ${HEADLINES_FILE}\` (one headline per data lens) and \`cat arc-loop/ledger/runs/${RUN_DATE}/fills.md 2>/dev/null\` (late verification queries that CORRECT some earlier signals; they override anything a thesis cites). Do NOT cat the full signals file (120 KB). To check any number a thesis cites, look it up: \`python3 -I arc-loop/engine/ledger_tools.py signals ${RUN_DATE} "<entity or lens text>" ["<another>" ...]\` prints the matching signals (lens, entity, metric, direction, magnitude, period, evidence, confidence).`

const ANGLES = [
  { key: 'b2b_arbitrage', name: 'B2B service arbitrage', brief: 'Find services businesses already pay for (card spend, hiring, filings commentary) where an AI-native solo operator can deliver the same outcome at 30-70% lower cost, win customers through a simple channel (referral, outbound to a list, marketplace), and needs no consumer onboarding. Think: productized services, done-for-you, resale of capacity.' },
  { key: 'micro_saas', name: 'AI-native micro-SaaS', brief: 'Find narrow, recurring software a specific buyer group is newly demanding (app/web/tech-adoption momentum), where incumbents are slow or absent, and the first 50 customers can be reached from one community or directory. Price it monthly. Prefer B2B buyers.' },
  { key: 'quick_buck', name: 'Quick buck: cash in 30-90 days', brief: 'Find arbitrage and resale plays with near-zero build time: buy/sell spreads, demand spikes in Amazon/retail categories, services with immediate budgets, data-driven brokering, lead generation sold per lead, short projects for incumbents cutting staff. Must plausibly net $5k-$25k in 90 days for a solo operator with low capital.' },
  { key: 'picks_and_shovels', name: 'Sell to the people riding the trend', brief: 'For each strong momentum signal, who are the operators making money from it, and what do they need that they currently lack (data, leads, compliance, back office, financing, exit)? Build the thesis as selling THAT to THEM. Leverage the operator background in advisory, diligence and transactions (e.g. roll-ups, sell-side for small businesses in categories with momentum).' },
  { key: 'contrarian_laggards', name: 'Contrarian: profit from decline and dislocation', brief: 'Where categories, visits or adopters are shrinking, find who is hurt and what they will pay for: efficiency, exit, liquidation, succession, cost cutting, migration off dying tools, converting physical to online. Sell-side advisory, transition planning and arbitrage of distressed capacity fit here.' },
]

const THESIS_SCHEMA = {
  type: 'object',
  properties: {
    angle: { type: 'string' },
    theses: { type: 'array', items: { type: 'object', properties: {
      id: { type: 'string', description: 'angle_key-N' },
      title: { type: 'string' }, type: { type: 'string', enum: ['company', 'quick_buck'] },
      one_liner: { type: 'string' }, target_customer: { type: 'string' }, offer: { type: 'string' }, price_point: { type: 'string' },
      why_now: { type: 'array', items: { type: 'string' }, description: 'signal references: lens + entity + the number' },
      ai_leverage: { type: 'string' }, customer_capture: { type: 'string', description: 'how the first 10 customers are reached, concretely' },
      moat: { type: 'string' }, first_30_days: { type: 'array', items: { type: 'string' } },
      model: { type: 'string', enum: ['subscription', 'deal'] },
      params: { type: 'object', additionalProperties: { type: 'number' }, description: 'goal-seek params for the chosen model' },
      primary_goal: { type: 'object', properties: { metric: { type: 'string' }, target: { type: 'number' }, solve_for: { type: 'string' } }, required: ['metric', 'target', 'solve_for'] },
      risks: { type: 'array', items: { type: 'string' } }, evidence_needed: { type: 'array', items: { type: 'string' } },
      fit_score: { type: 'number', description: '0-1 fit with the operator profile' },
    }, required: ['id', 'title', 'type', 'one_liner', 'target_customer', 'offer', 'price_point', 'why_now', 'ai_leverage', 'customer_capture', 'moat', 'first_30_days', 'model', 'params', 'primary_goal', 'risks', 'evidence_needed', 'fit_score'] } },
  },
  required: ['angle', 'theses'],
}

const MODEL_DOC = `Goal-seek model parameters (numbers only; use these exact keys):
subscription: price (per customer per month $), leads_per_month, lead_growth (monthly, e.g. 0.05), conversion (0-1), churn (monthly 0-1), cac ($ per new customer), gross_margin (0-1), fixed_cost_month ($), build_months (int), hours_per_month, horizon_months (int).
deal: deal_value ($ per closed deal), cost_per_deal ($), prospects_per_month, prospect_growth, close_rate (0-1), hours_per_deal, hours_prospecting_month, fixed_cost_month, build_months (int), horizon_months (int).
primary_goal.metric is one of: mrr@N, cum_net@N, cum_revenue@N, customers@N, payback, profit_per_hour@N (N = month). primary_goal.solve_for is one param key to goal-seek (e.g. conversion, close_rate, price, prospects_per_month).`

function thesisPrompt(a) {
  return `You are an opportunity analyst in the Arc Loop (run ${RUN_DATE}). Angle: ${a.name}. ${a.brief}

${READ_CONTEXT}

Produce 5 distinct theses for this angle. Rules: every thesis must cite at least two concrete signals in why_now (lens + entity + number). Prefer B2B buyers and easy customer capture; mark type quick_buck only if cash can plausibly arrive within 90 days. Be specific about the buyer (who exactly), the offer (what exactly), the price, and how the first 10 customers are reached. Estimate params honestly (conservative defaults: conversion 0.03-0.10 for cold B2B, close_rate 0.05-0.20, churn 0.03-0.08/month, cac $50-$400). ${MODEL_DOC}
Use ids ${a.key}-1 .. ${a.key}-5. Return only the structured object.`
}

const SHORTLIST_SCHEMA = {
  type: 'object',
  properties: {
    shortlist: { type: 'array', items: { type: 'object', properties: {
      id: { type: 'string' }, title: { type: 'string' }, type: { type: 'string' }, angle: { type: 'string' }, reason: { type: 'string' },
      merged_from: { type: 'array', items: { type: 'string' } } }, required: ['id', 'title', 'type', 'angle', 'reason'] } },
    dropped: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, reason: { type: 'string' } }, required: ['id', 'reason'] } },
  },
  required: ['shortlist', 'dropped'],
}

const RESEARCH_SCHEMA = {
  type: 'object',
  properties: {
    thesis_id: { type: 'string' },
    competitors: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, url: { type: 'string' }, pricing: { type: 'string' }, note: { type: 'string' } }, required: ['name', 'note'] } },
    demand_evidence: { type: 'array', items: { type: 'object', properties: { claim: { type: 'string' }, source_url: { type: 'string' } }, required: ['claim'] } },
    industry_benchmark: { type: 'object', properties: { naics: { type: 'string' }, industry: { type: 'string' }, national_profit_median_usd: { type: 'number' }, national_revenue_median_usd: { type: 'number' }, national_margin_pct: { type: 'number' }, note: { type: 'string' } } },
    adjusted_params: { type: 'object', additionalProperties: { type: 'number' } },
    param_rationale: { type: 'string' },
    red_flags: { type: 'array', items: { type: 'string' } }, green_flags: { type: 'array', items: { type: 'string' } },
    sources_used: { type: 'array', items: { type: 'string' } },
    paid_tools_used: { type: 'boolean', description: 'must be false' },
  },
  required: ['thesis_id', 'competitors', 'demand_evidence', 'adjusted_params', 'param_rationale', 'red_flags', 'green_flags', 'sources_used', 'paid_tools_used'],
}

function researchPrompt(t) {
  return `You are the research analyst for ONE opportunity thesis in the Arc Loop (run ${RUN_DATE}).

THESIS (JSON): ${JSON.stringify(t)}

${LIGHT_CONTEXT}

Your job: find out whether this is real, who already does it, what they charge, and what a realistic unit-economics parameter set looks like. Tools and budgets:
- WebSearch (free): use 3-5 searches (mode "standard"; "extended" only for pricing/availability). Look for competitors, their pricing pages, recent demand evidence (news, job posts, forum complaints), and anyone who tried and failed.
- DO NOT use Firecrawl, Composio execution, Carbon Arc text_to_insight / framework_to_insight, or any other tool that bills money or consumes plan credits. The operator has ruled out all spending. WebSearch, the web-fetch agent, QuickBooks benchmarks and Carbon Arc's free discovery tools are the only external sources allowed.
- QuickBooks industry benchmark (free): ToolSearch "select:mcp__Intuit_QuickBooks__benchmarking_against_industry_text". If the thesis maps to a real NAICS industry (e.g. 541611 management consulting, 541511 custom programming, 541613 marketing consulting, 561499 business support, 541219 accounting, 531210 real estate brokerage, 423xxx/424xxx wholesale), call it once with metricValue 0, companyName "Industry Research", industryType [<short name>], naicsCode [<6-digit>], location_state "TX" (placeholder; use the NATIONAL figures it returns and say so in note). Record profit/revenue medians and margin.
- Carbon Arc FREE tools only (search_entities, search_insights, discover_frameworks, data_library) if you need to confirm an entity exists; NO billed Carbon Arc calls in this phase.
Then adjust the thesis params: keep the same model and keys, change numbers you now have evidence for (price from competitor pricing, conversion/close_rate from channel realism, cac from channel costs, gross_margin from benchmark margins, cost_per_deal from delivery cost). Explain in param_rationale. Red flags: regulatory, platform-risk, incumbents already free, demand evidence weak. Green flags: unmet complaints, rising prices, incumbents retreating. Return only the structured object with sources_used as URLs.`
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    thesis_id: { type: 'string' }, lens: { type: 'string' },
    refuted: { type: 'boolean' }, confidence: { type: 'number' },
    reasoning: { type: 'string' }, strongest_counterargument: { type: 'string' }, fix_if_any: { type: 'string' },
  },
  required: ['thesis_id', 'lens', 'refuted', 'confidence', 'reasoning', 'strongest_counterargument', 'fix_if_any'],
}

const LENSES = [
  { key: 'demand_real', q: 'Is the demand real and reachable? Attack the signal-to-thesis link: does the cited momentum actually imply THIS buyer will pay THIS price for THIS offer, or is it a category-level number misread as a niche signal? Would a cold-outreach B2B conversion like this really happen?' },
  { key: 'solo_execution', q: 'Can one operator with ~50 hours/month, low capital, advisory/finance background and heavy AI tooling actually deliver and sell this in the stated time? Attack delivery complexity, sales cycle length, trust requirements, licensing, and whether AI leverage is real or hand-waved.' },
  { key: 'data_misread', q: 'Is the underlying data being misread? Check: partial periods, panel artifacts, category definitions (what the Carbon Arc category actually contains), base-rate effects, seasonality, correlation vs causation, and whether competitors already saturate it. Default to refuted=true if the evidence is thin or the number is being over-interpreted.' },
]

function verifyPrompt(t, r, lens) {
  return `You are an adversarial reviewer in the Arc Loop (run ${RUN_DATE}). Your lens: ${lens.key}. ${lens.q}

Try hard to REFUTE this thesis. Default to refuted=true if you are uncertain. Only let it survive if the evidence and logic are solid for a real operator.

THESIS: ${JSON.stringify(t)}
RESEARCH FINDINGS: ${JSON.stringify(r)}
${LIGHT_CONTEXT} For the data_misread lens also look at the raw tables behind the cited signals: \`ls arc-loop/ledger/raw/ | grep ${RUN_DATE}_<lens>\` then \`head -40\` the relevant file (they are small), and recompute any growth figure you doubt with \`python3 -I arc-loop/engine/momentum.py --period quarter --today ${RUN_DATE} < file.md\`.

You may use WebSearch (≤2 searches) to check a specific claim. No paid or credit-consuming tools of any kind (no Firecrawl, no Composio execution, no billed Carbon Arc calls). Return only the structured verdict; confidence is how sure you are of your verdict (0-1); fix_if_any is the one change that would make the thesis survive your lens.`
}

const SYNTH_SCHEMA = {
  type: 'object',
  properties: {
    ranked: { type: 'array', items: { type: 'object', properties: {
      thesis_id: { type: 'string' }, rank: { type: 'integer' }, score: { type: 'number' }, title: { type: 'string' }, type: { type: 'string' },
      verdict_summary: { type: 'string' }, why_it_wins: { type: 'string' }, next_action_this_week: { type: 'string' } },
      required: ['thesis_id', 'rank', 'score', 'title', 'type', 'verdict_summary', 'why_it_wins', 'next_action_this_week'] } },
    lessons: { type: 'array', items: { type: 'object', properties: { lesson: { type: 'string' }, grounded_in: { type: 'array', items: { type: 'string' } } }, required: ['lesson', 'grounded_in'] },
      description: '6-10 lessons about building a company in the AI age, each grounded in specific signals or research findings from this run' },
    playbook: { type: 'array', items: { type: 'object', properties: { step: { type: 'string' }, why: { type: 'string' }, data_backing: { type: 'string' } }, required: ['step', 'why', 'data_backing'] } },
    quick_buck_shortlist: { type: 'array', items: { type: 'object', properties: { thesis_id: { type: 'string' }, expected_net_90d_usd: { type: 'number' }, hours_90d: { type: 'number' }, risk: { type: 'string' } }, required: ['thesis_id', 'expected_net_90d_usd', 'hours_90d', 'risk'] } },
    rerun_next_loop: { type: 'array', items: { type: 'string' }, description: 'which signals/lenses to re-query next loop and what would change the ranking' },
  },
  required: ['ranked', 'lessons', 'playbook', 'quick_buck_shortlist', 'rerun_next_loop'],
}

// ---------------------------------------------------------------- run ----- //
log(`Arc Loop theses: ${N_SIGNALS} signals in, ${ANGLES.length} angles`)

phase('Theses')
const angleResults = (await parallel(ANGLES.map(a => () => agent(thesisPrompt(a), { label: `theses:${a.key}`, phase: 'Theses', schema: THESIS_SCHEMA })))).filter(Boolean)
const allTheses = angleResults.flatMap(r => r.theses.map(t => ({ ...t, angle: r.angle })))
log(`${allTheses.length} theses generated`)

phase('Shortlist')
const short = await agent(`You are the portfolio editor of the Arc Loop (run ${RUN_DATE}). Here are ${allTheses.length} opportunity theses from 5 angles (JSON):
${JSON.stringify(allTheses.map(t => ({ id: t.id, title: t.title, type: t.type, angle: t.angle, one_liner: t.one_liner, target_customer: t.target_customer, price_point: t.price_point, why_now: t.why_now, fit_score: t.fit_score })))}

${LIGHT_CONTEXT}

Pick a shortlist of exactly 6 DISTINCT theses to research: merge near-duplicates (note merged_from), keep a mix of at least 2 quick_buck and at least 3 company theses, favor B2B + easy capture + strong signal backing, drop or down-rank any thesis whose why_now rests mainly on signals that fills.md marks as artifacts or small-base outliers, and keep at least one from each angle unless an angle is weak. Drop the rest with a one-line reason each. Return only the structured object.`,
  { label: 'shortlist', phase: 'Shortlist', schema: SHORTLIST_SCHEMA })
const byId = Object.fromEntries(allTheses.map(t => [t.id, t]))
const shortlist = (short ? short.shortlist : []).map(s => byId[s.id]).filter(Boolean)
log(`shortlist: ${shortlist.length} theses`)

const researched = await pipeline(
  shortlist,
  t => agent(researchPrompt(t), { label: `research:${t.id}`, phase: 'Research', schema: RESEARCH_SCHEMA }),
  (r, t) => parallel(LENSES.map(l => () => agent(verifyPrompt(t, r, l), { label: `verify:${t.id}:${l.key}`, phase: 'Verify', schema: VERDICT_SCHEMA, effort: 'medium' })))
    .then(vs => {
      const verdicts = vs.filter(Boolean)
      const refutations = verdicts.filter(v => v.refuted).length
      return { thesis: t, research: r, verdicts, refutations, review_complete: verdicts.length === LENSES.length, survives: verdicts.length === LENSES.length && refutations <= 1 }
    }),
)
const results = researched.filter(Boolean)
const survivors = results.filter(x => x.survives)
log(`verify: ${survivors.length}/${results.length} theses survive (≤1 of 3 lenses refuted)`)

phase('Synthesize')
const synth = await agent(`You are the managing partner of the Arc Loop (run ${RUN_DATE}). Below are the researched and adversarially reviewed theses. Rank the SURVIVORS (and mention the best refuted one only if its fix is trivial), extract 6-10 lessons about building a company in the AI age grounded in this run's data, write a 7-step playbook, and a quick-buck shortlist with expected 90-day net and hours.

${LIGHT_CONTEXT}

RESULTS (JSON): ${JSON.stringify(results.map(x => ({ thesis: x.thesis, research: { competitors: x.research.competitors, demand_evidence: x.research.demand_evidence, industry_benchmark: x.research.industry_benchmark, adjusted_params: x.research.adjusted_params, red_flags: x.research.red_flags, green_flags: x.research.green_flags }, verdicts: x.verdicts.map(v => ({ lens: v.lens, refuted: v.refuted, confidence: v.confidence, reasoning: v.reasoning, fix_if_any: v.fix_if_any })), survives: x.survives })))}

Score = signal strength × fit × feasibility × (1 - refutation risk). Be concrete and skeptical; no filler. Return only the structured object.`,
  { label: 'synthesis', phase: 'Synthesize', schema: SYNTH_SCHEMA })

return {
  run_date: RUN_DATE,
  n_theses: allTheses.length,
  shortlist_ids: shortlist.map(t => t.id),
  dropped: short ? short.dropped : [],
  results,
  survivors: survivors.map(x => x.thesis.id),
  synthesis: synth,
  all_theses: allTheses,
}
