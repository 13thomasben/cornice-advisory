export const meta = {
  name: 'arc-loop-scouts',
  description: 'Arc Loop round 1: parallel Carbon Arc momentum scouts, one per data lens, strict billed-call budgets',
  whenToUse: 'Run the opportunity-discovery scouts (weekly or when a quarter completes). args: {run_date: "YYYY-MM-DD", lenses?: [keys]}. Default lenses cost about 80 daily tokens in total; opt-in lenses (tech_cross_section, narrative_archive, hiring_signals) cost more and run only when named.',
  phases: [
    { title: 'Wave 1', detail: 'card spend rankings, B2B software and services spend, web traffic, app downloads' },
    { title: 'Wave 2', detail: 'foot traffic, Amazon categories, SMB payroll panel, plus any opt-in lenses' },
  ],
}

const RUN_DATE = (args && args.run_date) || 'unknown-date'
const ONLY = (args && args.lenses) || null

// ---- periods derived from run_date (no clock access in workflow scripts) ---------------------------------
// Last quarter that ended at least 10 days before run_date; same quarter one, two and three years earlier.
function quarters(runDate) {
  const [y, m, d] = runDate.split('-').map(Number)
  const ends = [[3, 31], [6, 30], [9, 30], [12, 31]]
  const cands = []
  for (const yy of [y - 1, y]) for (let q = 0; q < 4; q++) cands.push({ y: yy, q: q + 1, ord: yy * 372 + ends[q][0] * 31 + ends[q][1], em: ends[q][0], ed: ends[q][1] })
  const last = cands.filter(c => c.ord <= y * 372 + m * 31 + d - 10).pop()
  const mk = back => ({ label: `Q${last.q} ${last.y - back}`, end: `${last.y - back}-${String(last.em).padStart(2, '0')}-${last.ed}` })
  return { q0: mk(0), q1: mk(1), q2: mk(2), q3: mk(3), start: `${last.y - 2}-01-01`, startLong: `${last.y - 4}-01-01` }
}
const P = quarters(RUN_DATE === 'unknown-date' ? '2026-11-28' : RUN_DATE)
const WINDOW = `location_resolution us, date_resolution quarter, start_date ${P.start}, end_date ${P.q0.end}, NO other filters`
const RANK = (metric, extra) => `"Top 25 categories by total ${metric} in the United States during ${P.q0.label}." then the same sentence with ${P.q1.label}${extra ? `, then ${extra}` : ''}`
const SAVE_RANK = lens => `Save each ranking as arc-loop/ledger/raw/${RUN_DATE}_${lens}_rank_<period-end>.md (period-ends: ${P.q0.end}, ${P.q1.end}, ${P.q2.end}, ${P.q3.end}) keeping the markdown table intact, then join them: python3 -I arc-loop/engine/momentum.py rankings <period-end>=<file> ...`
const SKIP_OWNED = `Before any billed call run \`mkdir -p arc-loop/ledger/raw && ls arc-loop/ledger/raw | grep ${RUN_DATE}\`: never re-buy a table that is already saved for this run date.`

// Every default lens uses only insights on the rulebook's allowlist, at token prices observed on 2026-11-28.
// optIn lenses cost 100-300 tokens per call and run only when named in args.lenses.
const LENSES = [
  { key: 'card_spend_categories', wave: 1, budget: 3, title: 'US card spend by category: same-quarter rankings across years (insight 626, 4.99 tokens per call)',
    recipe: `${SKIP_OWNED} BUY up to 3 text_to_insight rankings: ${RANK('credit card spend', `${P.q2.label}`)}. Verify "Entities: * (category)" on each. ${SAVE_RANK('card_spend_categories')} Signals: categories with yoy ≥ 0.05 or ≤ -0.03, accel ≥ 0.03 or ≤ -0.03, rank moves ≥ 2, share shifts; name leaders AND laggards; note entries and exits from the top 25. Spend is dollars only: say when a move may be price rather than volume (energy, air travel).` },
  { key: 'b2b_software_services_spend', wave: 1, budget: 3, title: 'B2B software and services card spend on large bases (insight 626, 4.99 tokens per call)',
    recipe: `${SKIP_OWNED} Three framework_to_insight calls on insight 626, 4 category entities each, ${WINDOW}, aggregate sum. Batch 1 (software, large base): 969 Application Software, 916 Software, 239 Productivity, 944 IT Services. Batch 2 (software, small base): 92 Developer Tools, 1023 Security & Privacy Software, 967 Research & Consulting Services, 889 Professional Services. Batch 3 (services): 987 Commercial Services, 1019 Construction Services, 915 Cleaning Services, 961 Environmental & Facilities Services. Entities are {carc_id, representation: "category"}. Do NOT request 907, 1127, 1138, 973, 986, 1030, 995 (zero rows) or 73, 116 (break the call). Responses may come back split by TRANSACTION METHOD: run momentum.py twice per file, once with --sum-dims (totals) and once without (online vs physical). Save to arc-loop/ledger/raw/${RUN_DATE}_b2b_software_services_spend_<n>.md. ALWAYS report the dollar level beside every growth rate and rank signals by level × growth: a +80% move on a $7M base is weaker evidence than +10% on $229M. Signals: software vs services growth gap, online share shifts, any category whose YoY changed sign.` },
  { key: 'web_traffic_categories', wave: 1, budget: 2, title: 'Website traffic by category (insight 379, 4.99 tokens per call)',
    recipe: `${SKIP_OWNED} BUY exactly 2 rankings: ${RANK('website traffic')}. Verify "Entities: * (category)". ${SAVE_RANK('web_traffic_categories')} The 2024 panel was still ramping (visits rose ~2.5x during 2024), so do not buy or cite ${P.q2.label} or earlier if it falls in 2024. Cross-reference the card-spend ranking files for this run date (free: they are files) to find categories where visits fall while spend rises. Signals: B2B categories gaining attention (Application Software, IT Services, Productivity, E-Learning), publishers and vertical sites losing it.` },
  { key: 'app_categories', wave: 1, budget: 2, title: 'App downloads by sector category (insight 259, 4.99 tokens per call)',
    recipe: `${SKIP_OWNED} BUY exactly 2 rankings: ${RANK('app downloads')}. Verify "Entities: * (category)" and "Insights: App Downloads". Only 16 sector-level categories exist at this grain. ${SAVE_RANK('app_categories')} Signals: sectors with accelerating or collapsing installs; total installs across sectors.` },
  { key: 'foot_traffic_categories', wave: 2, budget: 2, title: 'Physical foot traffic by category (insight 45862, 4.99 tokens per call)',
    recipe: `${SKIP_OWNED} BUY exactly 2 rankings: ${RANK('foot traffic')}. Verify "Entities: * (category)" and "Insights: Foot Traffic". ${SAVE_RANK('foot_traffic_categories')} The top 25 contains parent and child categories (Energy and Energy Source; Hotels, Restaurants & Leisure and its children): do not add them together. Cross-reference card-spend ranking files to compute spend per visit where a category appears in both. Signals: where visits rise (local service demand) and where visits fall while spend holds (fewer, bigger trips).` },
  { key: 'amazon_categories', wave: 2, budget: 1, title: 'Amazon units sold by product category (insight 225034, about 7.74 tokens per call)',
    recipe: `${SKIP_OWNED} The ranking sentence MISROUTES for this insight (it resolves to the retailer Amazon): do not use text_to_insight. One framework_to_insight call on insight 225034 with these 22 validated category ids (representation "category"): 72, 673, 858, 675, 578, 615, 665, 736, 628, 279, 619, 621, 624, 151, 562, 775, 552, 765, 240, 298, 32, 757; location_resolution us, date_resolution quarter (or month if quarter is refused), start_date ${P.q1.end.slice(0, 4)}-${String(Number(P.q1.end.slice(5, 7)) - 2).padStart(2, '0')}-01, end_date ${P.q0.end}, aggregate sum, no other filters. If the call fails "Couldn't find that entity", retry once with the first 4 ids only. Save to arc-loop/ledger/raw/${RUN_DATE}_amazon_categories_1.md. Panel coverage grows over time, so unit growth overstates demand: report SHARE of total units and share shift, not raw YoY. Signals: categories gaining or losing share; flag the resale-relevant ones (hard goods, replenishment, pet, auto parts, tools, office).` },
  { key: 'smb_workforce_macro', wave: 2, budget: 2, title: 'US small-business payroll panel: employers and workers (insights 3738 and 3739, about 6.94 tokens per call)',
    recipe: `${SKIP_OWNED} Two framework_to_insight calls, each with the single entity {carc_id 96, representation country}: insight 3738 (Number of Employers) then 3739 (Worker Count); location_resolution us, date_resolution quarter, start_date ${P.startLong}, end_date ${P.q0.end}, aggregate mean, NO other filters (a NAICS filter was priced at 37,320 tokens). Save to arc-loop/ledger/raw/${RUN_DATE}_smb_workforce_macro_<n>.md; momentum.py --period quarter. Values are means over panel rows, not national counts: report direction, acceleration and workers per employer, and say plainly that a falling employer count may be panel attrition. Signals: are small employers disappearing, or are survivors trimming headcount.` },
  { key: 'tech_cross_section', wave: 2, budget: 1, optIn: true, title: 'Technology detections, same-month cross-section only (insight 17610, 4.99 tokens)',
    recipe: `${SKIP_OWNED} Exactly one text_to_insight ranking: "Top 25 service brands by total Customer Count by Company during <the calendar month that ended at least 45 days before ${RUN_DATE}, written like September 2026>." Verify "Entities: * (service)" and insight Customer Count by Company. This dataset changes scale over time and its latest month is always incomplete, so report ONLY relative shares within the month (site builders against each other, marketing tools against each other). No time trends, no YoY, no second call.` },
  { key: 'narrative_archive', wave: 2, budget: 1, optIn: true, title: 'Earnings-call archive: where management says AI is replacing labor or vendors (about 100 tokens per answer)',
    recipe: `Permission for this lens: ONE narrative text_to_insight question, about 100 tokens. Ask exactly: "Across earnings call transcripts from the last four quarters, what do management teams say about using AI agents or generative AI to replace or reduce outsourced services, BPO, customer support, or back-office headcount? Name the companies, quote the key lines with dates, and note which vendors or service categories they say are being cut." A client-side timeout is STILL METERED (five timeouts cost 500 tokens on 2026-11-28): if the call times out, do not retry and do not ask anything else. Save the full answer to arc-loop/ledger/raw/${RUN_DATE}_narrative_archive_1.md. Signals are qualitative: entity = company or service category, metric "narrative", magnitude 0, magnitude_kind "narrative", direction "qualitative", evidence = the quote with company and date.` },
  { key: 'hiring_signals', wave: 2, budget: 1, optIn: true, title: 'Job openings at services and staffing firms (insight 252; price scales with employer size, 4.99 to 177 tokens)',
    recipe: `Permission for this lens: ONE framework_to_insight call on insight 252 (Number of Openings), at most 4 mid-sized services or staffing companies (validated last run: 326438 Omnicom Group, 66821 EY Global, 326381 Vaco, 54911 Tech Mahindra; representation company), location_resolution ww, date_resolution quarter, start_date ${P.start}, end_date ${P.q0.end}, aggregate mean. NEVER include mega-employers (Amazon, Tesla, Dell, Qualcomm cost 177 tokens for the same shape). OpenAI, Anthropic, Salesforce, ServiceNow and Accenture have no data link. Save to arc-loop/ledger/raw/${RUN_DATE}_hiring_signals_1.md; momentum.py --period quarter. The metric is posting intensity (a mean), not open roles.` },
]

const SIGNAL_SCHEMA = {
  type: 'object',
  properties: {
    lens: { type: 'string' },
    headline: { type: 'string', description: 'One sentence: the single most important finding of this lens' },
    signals: { type: 'array', items: { type: 'object', properties: {
      entity: { type: 'string' }, entity_type: { type: 'string' }, metric: { type: 'string' },
      direction: { type: 'string', enum: ['up', 'down', 'flip', 'qualitative'] },
      magnitude: { type: 'number' }, magnitude_kind: { type: 'string', enum: ['yoy', 'accel', 'share_shift', 'level', 'narrative'] },
      period: { type: 'string' }, baseline_period: { type: 'string' },
      evidence: { type: 'string' }, why_it_matters: { type: 'string' },
      confidence: { type: 'number' }, carc_ids: { type: 'array', items: { type: 'integer' } },
    }, required: ['entity', 'entity_type', 'metric', 'direction', 'magnitude', 'magnitude_kind', 'period', 'evidence', 'why_it_matters', 'confidence'] } },
    billed_calls: { type: 'array', items: { type: 'object', properties: {
      tool: { type: 'string' }, question_or_params: { type: 'string' }, price_usd: { type: 'number' }, rows: { type: 'integer' },
      last_data_refresh: { type: 'string' }, misroute: { type: 'boolean' } }, required: ['tool', 'question_or_params', 'price_usd', 'rows'] } },
    total_spend_usd: { type: 'number' },
    data_gaps: { type: 'array', items: { type: 'string' } },
    raw_files: { type: 'array', items: { type: 'string' }, description: 'paths under arc-loop/ledger/raw/ you wrote' },
  },
  required: ['lens', 'headline', 'signals', 'billed_calls', 'total_spend_usd', 'data_gaps', 'raw_files'],
}

function prompt(l) {
  return `You are the "${l.key}" scout in the Arc Loop (run ${RUN_DATE}). Lens: ${l.title}.

FIRST: run \`cat arc-loop/prompts/scout_preamble.md\` (Bash) and obey every rule in it. Then load the Carbon Arc tools with ToolSearch as the preamble says.

HARD BUDGET: at most ${l.budget} billed calls (text_to_insight + framework_to_insight combined). Free discovery tools are unlimited. If a billed call errors (entity not found, not enough tokens, rate limit), it still counts toward your attempts: on "Couldn't find that entity" halve the entity batch and retry once; on "Not enough tokens" stop all billed calls; on a rate-limit error do more free discovery work first and retry once. Never exceed ${l.budget} successful billed calls.

RECIPE:
${l.recipe}

RECORD-KEEPING: for every billed call, append the full markdown table and the metadata line (price, last_data_refresh, entities) to a new file arc-loop/ledger/raw/${RUN_DATE}_${l.key}_<n>.md (n = 1,2,3). Write them with Bash heredocs. Use arc-loop/engine/momentum.py for all growth math (never compute YoY in your head): save the table, then \`python3 -I arc-loop/engine/momentum.py --period <quarter|month> --today ${RUN_DATE} < file.md\`.

OUTPUT: the structured object only. Include every meaningful signal (aim for 6-15), with the numbers and periods in evidence. Confidence reflects data freshness, completeness and how clean the momentum math was. List data_gaps honestly (what you wanted and could not safely buy). total_spend_usd = sum of the token prices of successful metered calls (the field name is historical; the unit is daily MCP tokens, not dollars).`
}

const selected = LENSES.filter(l => ONLY ? ONLY.includes(l.key) : !l.optIn)
const wave1 = selected.filter(l => l.wave === 1)
const wave2 = selected.filter(l => l.wave === 2)

log(`Arc Loop scouts: ${selected.length} lenses, at most ${selected.reduce((s, l) => s + l.budget, 0)} metered calls; periods ${P.q0.label} vs ${P.q1.label}`)

phase('Wave 1')
const r1 = await parallel(wave1.map(l => () => agent(prompt(l), { label: `scout:${l.key}`, phase: 'Wave 1', schema: SIGNAL_SCHEMA })))
const spent1 = r1.filter(Boolean).reduce((s, r) => s + (r.total_spend_usd || 0), 0)
log(`Wave 1 done: ${r1.filter(Boolean).length}/${wave1.length} scouts returned, ${spent1.toFixed(2)} tokens used`)

phase('Wave 2')
const r2 = await parallel(wave2.map(l => () => agent(prompt(l), { label: `scout:${l.key}`, phase: 'Wave 2', schema: SIGNAL_SCHEMA })))
const spent2 = r2.filter(Boolean).reduce((s, r) => s + (r.total_spend_usd || 0), 0)
log(`Wave 2 done: ${r2.filter(Boolean).length}/${wave2.length} scouts returned, ${spent2.toFixed(2)} tokens used`)

const scouts = [...r1, ...r2].filter(Boolean)
const failed = selected.filter(l => !scouts.find(s => s.lens === l.key)).map(l => l.key)
return {
  run_date: RUN_DATE,
  scouts,
  failed_lenses: failed,
  total_signals: scouts.reduce((s, r) => s + (r.signals || []).length, 0),
  total_spend_usd: spent1 + spent2,
}
