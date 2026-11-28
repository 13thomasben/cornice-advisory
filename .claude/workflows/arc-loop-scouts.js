export const meta = {
  name: 'arc-loop-scouts',
  description: 'Arc Loop round 1: parallel Carbon Arc momentum scouts, one per data lens, strict billed-call budgets',
  whenToUse: 'Re-run the opportunity-discovery scouts (weekly). args: {run_date: "YYYY-MM-DD", lenses?: ["card_spend_categories", ...]}',
  phases: [
    { title: 'Wave 1', detail: 'card spend, B2B categories, tech adoption, filings archive, SMB workforce, app categories' },
    { title: 'Wave 2', detail: 'web traffic, AI marketplaces, hiring, foot traffic, Amazon categories' },
  ],
}

const RUN_DATE = (args && args.run_date) || 'unknown-date'
const ONLY = (args && args.lenses) || null

// 25 category carc_ids validated against insight 626 (US card spend) on 2026-11-28
const TOP25_CATEGORIES = '73 Consumer Services, 346 Consumer Discretionary Retail, 798 Broadline Retail, 347 Consumer Staples Retail, 335 Consumer Durables & Apparel, 116 Financial Services & Crypto, 278 Specialty Retail, 804 Food & Beverage Retail, 817 Traditional Grocers, 337 Food Beverage & Tobacco, 820 Online Retailers & Marketplace, 351 Media & Entertainment, 802 General Merchandise Retail, 797 Consumer Staples Merchandise Retail, 161 Insurance, 345 Club Retail, 107 Energy, 350 Home Improvement Retail, 795 Home & Garden Improvement Supply Stores, 800 Other Specialty Retail, 75 Convenience Stores, 302 Transportation, 921 Air Transportation, 343 Automobiles & Components, 999 Passenger Airlines'

const LENSES = [
  { key: 'card_spend_categories', wave: 1, budget: 3, title: 'US card spend by category: momentum across all large categories (same-quarter rankings, 4 years)',
    recipe: `Insight 626 Credit Card Spend (US Complete Panel). ALREADY BOUGHT (do not re-buy): the Q3 2026 ranking is at arc-loop/ledger/raw/${RUN_DATE}_card_spend_categories_rank_2026-09-30.md; detailed quarterly series for 8 categories are at arc-loop/ledger/raw/${RUN_DATE}_card_spend_categories_batch1.md and _batch2.md; Software(916) is in arc-loop/ledger/raw/2026-11-28_calib_software_card_spend_quarterly.json.
BUY exactly 3 text_to_insight rankings with the template "Top 25 categories by total credit card spend in the United States during Q3 2025." then "... during Q3 2024." then "... during Q3 2023." Save each as arc-loop/ledger/raw/${RUN_DATE}_card_spend_categories_rank_<period-end>.md (period-end = 2025-09-30, 2024-09-30, 2023-09-30) keeping the markdown table intact. Verify "Entities: * (category)" on each.
Then: python3 -I arc-loop/engine/momentum.py rankings 2023-09-30=<f> 2024-09-30=<f> 2025-09-30=<f> 2026-09-30=<f>. Also run the two batch files through momentum.py --period quarter for sequential confirmation. Signals: categories with yoy ≥ 0.05 or ≤ -0.03, accel ≥ 0.03 or ≤ -0.03, rank moves ≥ 2, share shifts; name the leaders AND the laggards. Note categories that entered/left the top 25.` },
  { key: 'b2b_services_spend', wave: 1, budget: 3, title: 'B2B / services / financial categories: card spend and web traffic momentum (where a solo operator sells INTO)',
    recipe: `Step 1 (free): search_entities (entity_representations "category") for: Professional Services, Commercial Services & Supplies, IT Services, Human Resource & Employment Services, Advertising, Staffing, Legal Services, Accounting, Real Estate Services, Education Services, Health Care Services, Business Information, Technology Services, Developer Tools, Security & Privacy Software, Personal Finance Software, Application Software, Productivity, E-Learning, Insurance Brokers. Known ids: 916 Software (already bought on 626 — do not re-buy), 995 Business Operation Software (no card data), 161 Insurance, 1005 Financial Services, 1018 Diversified Financial Services, 1131 Consumer Credit Services, 1029 Personal Finance Software, 1023 Security & Privacy Software, 92 Developer Tools, 942 Technology Services, 904 Business Information, 944 IT Services, 273 Software & Services, 969 Application Software, 239 Productivity, 103 E-Learning.
Step 2 (free): discover_frameworks in batches of ≤16 entities × [626] and × [379] (Website Traffic). Keep entities that return a framework; note dates.max_date.
Step 3 (billed, ≤3 calls, ≤4 entities per call): two framework_to_insight calls on 626 for your 8 most operator-relevant validated categories (quarterly, us, 2024-01-01..2026-09-30, sum); one on 379 for the best 4 (quarterly, us, same window, sum). If a call fails "Couldn't find that entity", drop to 2 entities and retry once; it still counts as an attempt. Save tables to arc-loop/ledger/raw/${RUN_DATE}_b2b_services_spend_<n>.md and run momentum.py --period quarter on each. Signals: B2B/services categories growing fastest in card spend (SMBs paying by card = reachable buyers), traffic vs spend divergences.` },
  { key: 'tech_adoption', wave: 1, budget: 3, title: 'Technology adoption: number of companies detected using each software technology (Firmographics)',
    recipe: `Insight 17610 "Customer Count by Company" (topic 2543 "Software Customers - by Monthly Customers": monthly counts of companies detected using each technology, from websites + job postings). Step 1 (free): data_library(insight_id=17610); get_entities_from_insight(17610, representation "product", limit 300), then "service", then "company" — learn which representation the technologies hang off and the names. discover_frameworks on 2-3 of them × [17610] to read location_resolutions, date_resolutions and max_date.
Step 2 (billed ≤3): PREFERRED: the wide ranking template adapted to this insight's entity type, e.g. "Top 25 <products|service brands|companies> by total Customer Count by Company during <latest complete month, e.g. September 2026>." then the same month one year earlier, then two years earlier. Verify the "Entities:" line shows "* (<representation>)" and the "Insights:" line says Customer Count by Company; if it misroutes once, switch to framework_to_insight with ≤4 validated technology entities per call (monthly, 2024-01-01..latest complete month, aggregate mean). Save tables to arc-loop/ledger/raw/${RUN_DATE}_tech_adoption_<n>.md; join rankings with momentum.py rankings <period>=<file> ... (use month-end dates). Signals: technologies gaining adopters fastest (what SMBs are buying), incumbents losing adopters, any AI/automation vendors in the list.` },
  { key: 'narrative_archive', wave: 1, budget: 3, title: 'Filings / earnings calls / bull-bear archive: where management says AI is displacing spend or labor',
    recipe: `Use text_to_insight NARRATIVE questions only (they route to the document archive, not metrics). Ask exactly these three, in order; after each, confirm the response is narrative with company citations (if a metrics table comes back, record misroute and move on):
(1) "Across earnings call transcripts from 2025 and 2026, what do management teams say about using AI agents or generative AI to replace or reduce outsourced services, BPO, customer support, or back-office headcount? Name the companies, quote the key lines, and note which vendors or service categories they say are being cut."
(2) "In recent 10-K risk factor sections, how do companies in staffing, professional services, advertising agencies, legal services, call centers and vertical SaaS describe the risk that AI disrupts their business model or pricing? Name companies and summarize the specific mechanisms they fear."
(3) "Summarize the bull and bear investment theses in the archive about AI-native startups or AI products displacing incumbent software and services vendors: which incumbents are named as most exposed, which are seen as beneficiaries, and what evidence is cited?"
Save each full response to arc-loop/ledger/raw/${RUN_DATE}_narrative_archive_<n>.md. Signals are qualitative: entity = the company or service category named; metric = "narrative"; magnitude = 0; magnitude_kind = "narrative"; direction = "qualitative"; evidence = quote/paraphrase with company and date; why_it_matters = the operator opportunity it implies (a service line incumbents are cutting that a small AI-native shop could sell cheaply, or a buyer group now budgeting for AI).` },
  { key: 'smb_workforce_macro', wave: 1, budget: 2, title: 'US small-business workforce backdrop: employers and workers (payroll panel), national',
    recipe: `Entity: United States of America {carc_id 96, representation country}. Insights (SMB Workforce core panel): 3738 Number of Employers, 3739 Worker Count, 3741 Average Net Salary, 3740 Average Tenure. discover_frameworks (free) for [96] × [3738, 3739, 3741, 3740]. Then ≤2 billed calls: framework_to_insight with the single entity 96, one insight each (prefer 3738 then 3739), location_resolution us, date_resolution quarter, start_date 2022-01-01, end_date 2026-09-30, aggregate mean, NO other filters (naics filters were priced at 37,320 tokens — forbidden). If framework fails "Couldn't find that entity", try ONE text_to_insight: "Using the SMB Workforce core panel, show quarterly Number of Employers for the United States of America from Q1 2022 through Q3 2026." and verify the Insights line says Number of Employers (a previous phrasing misrouted to "Job Starts"). Save to arc-loop/ledger/raw/${RUN_DATE}_smb_workforce_macro_<n>.md; momentum.py --period quarter. Signals: small-business formation accelerating or stalling; wage pressure; employers-per-worker trend if both bought.` },
  { key: 'app_categories', wave: 1, budget: 3, title: 'App downloads by app category: where consumer and prosumer software demand is forming or collapsing',
    recipe: `Insight 259 "App Downloads" (topic 177, CA0013 by App Category). Step 1 (free): discover_frameworks for 2-3 categories (e.g. 916 Software, 1029 Personal Finance Software, 239 Productivity) × [259] to confirm location_resolution us and max_date. Step 2 (billed, exactly 3): the wide template "Top 25 categories by total app downloads in the United States during Q3 2026." then Q3 2025, then Q3 2024. Verify "Entities: * (category)" and "Insights: App Downloads" each time; if a misroute happens, retry once with "...by total App Downloads (CA0013 by App Category) in the United States during ...". Save as arc-loop/ledger/raw/${RUN_DATE}_app_categories_rank_<period-end>.md and join with momentum.py rankings. Signals: categories with accelerating downloads (demand forming), collapsing downloads (incumbent apps being replaced, often by AI assistants), rank moves.` },
  { key: 'web_traffic_categories', wave: 2, budget: 2, title: 'Website traffic by category: where online attention is moving (and where AI answers are eating visits)',
    recipe: `Insight 379 Website Traffic. ALREADY BOUGHT: Q3 2026 ranking at arc-loop/ledger/raw/${RUN_DATE}_web_traffic_categories_1.md. BUY exactly 2: "Top 25 categories by total website traffic in the United States during Q3 2025." and "... during Q3 2024." Verify "Entities: * (category)". Save as arc-loop/ledger/raw/${RUN_DATE}_web_traffic_categories_rank_2025-09-30.md and _rank_2024-09-30.md; also copy the Q3 2026 file to _rank_2026-09-30.md. Join with momentum.py rankings. Cross-reference with the card-spend rankings in arc-loop/ledger/raw/${RUN_DATE}_card_spend_categories_rank_*.md if present (free: they are files). Signals: traffic growth diverging from spend (research-heavy = lead-gen opportunity), falling traffic categories (AI answers replacing visits), B2B categories (IT Services, Software & Services, Productivity, E-Learning) momentum.` },
  { key: 'ai_marketplaces', wave: 2, budget: 2, title: 'What is being built on AI platforms: ChatGPT Apps, Claude Apps, GPT Store catalogs',
    recipe: `Topics: "Product Catalog - Chatgpt Apps" (insights 235241 App Name, 235242 Consequential Apps, 235243 Interactive Apps, 235244 Retrievable Apps), "Product Catalog - Claude Apps" (235266 App Name, 235267 Listing Rank, 235268 Popularity Score, 235269 Prompt Count, 235270 Tool Count, 235271 Total Apps Found), "Product Catalog - Gpt Store" (235536 GPT Count, 235537 GPT Rank). Step 1 (free): data_library(insight_id=235271), data_library(insight_id=235536), get_entities_from_insight(each, representation product|service|company|category|website, limit 100) — find the entity type and dimensions. Step 2 (billed ≤2): cheapest safe shape. Prefer framework_to_insight with the validated entity (often a single platform entity) and 235271 or 235536 at monthly resolution, no dimension filters. If categories are only reachable via ranking, use exactly "Top 25 <entity type> by <insight label> during <month YYYY>." and verify the Entities/Insights lines; stop if it misroutes. Save to arc-loop/ledger/raw/${RUN_DATE}_ai_marketplaces_<n>.md. Signals: crowded vs empty AI-app categories; platform app-count growth; rank/popularity leaders revealing buyer demand.` },
  { key: 'hiring_signals', wave: 2, budget: 2, title: 'Hiring signals: aggregated job postings (Workday All Jobs), job openings by company, notable hires',
    recipe: `Topic "Job Postings - Workday All Jobs (2)" (236293 Job Count [count_distinct], 236294 Job Title); 252 "Number of Openings" (Job Openings by company, Firmographics); 539 Notable Hires (event). Step 1 (free): data_library(insight_id=236293); get_entities_from_insight(236293, representation company|product|service, limit 200); discover_frameworks to validate resolutions/max_date. For 252: search_entities (company) for OpenAI, Anthropic, Salesforce, ServiceNow, Accenture, Cognizant, Infosys, Robert Half, ManpowerGroup, Omnicom, WPP, Intuit; discover_frameworks × [252] in ≤16 batches.
Step 2 (billed ≤2): PREFERRED: framework_to_insight on 252 Number of Openings, ≤4 companies per call, monthly, 2024-01-01..2026-09-30, aggregate mean — one call for AI builders/platforms, one for services/staffing incumbents (contrast). If the Workday aggregate has a single entity, you may instead spend one call on 236293 monthly Job Count for it. Save to arc-loop/ledger/raw/${RUN_DATE}_hiring_signals_<n>.md; momentum.py --period month. Signals: hiring surges/freezes by company type; AI builders vs services incumbents divergence.` },
  { key: 'foot_traffic_categories', wave: 2, budget: 2, title: 'Physical foot traffic by category: local-business demand and physical-to-digital shifts',
    recipe: `Insight 45862 Foot Traffic (daily visits, normalized). BUY exactly 2 with the wide template: "Top 25 categories by total foot traffic in the United States during Q3 2026." and "... during Q3 2025." Verify "Entities: * (category)" and "Insights: Foot Traffic". Save as arc-loop/ledger/raw/${RUN_DATE}_foot_traffic_categories_rank_2026-09-30.md and _rank_2025-09-30.md; join with momentum.py rankings. Cross-reference with card-spend rankings files (arc-loop/ledger/raw/${RUN_DATE}_card_spend_categories_rank_*.md, free) to find categories where visits fall but spend holds (fewer, bigger trips) or visits rise (local service demand). Signals accordingly.` },
  { key: 'amazon_categories', wave: 2, budget: 2, title: 'Amazon category demand: units sold by product category (resale / arbitrage lens)',
    recipe: `Topic 99292 "Amazon Category Insights - Core Panel" (insight 225034 Items Sold; search_insights "Amazon category revenue clicks" for sibling insights). Step 1 (free): data_library(insight_id=225034); get_entities_from_insight(225034, representation category, limit 300); discover_frameworks for 2-3 categories × [225034] to confirm resolutions and max_date (data is weekly; quarter should aggregate). Step 2 (billed, exactly 2): the wide template "Top 25 categories by total items sold on Amazon in the United States during Q3 2026." then "... during Q3 2025." Verify the Insights line names Items Sold / Amazon Category Insights (not a retailer product catalog); if it misroutes, retry once as "Top 25 categories by total Items Sold (Amazon Category Insights core panel) during Q3 2026." Save as arc-loop/ledger/raw/${RUN_DATE}_amazon_categories_rank_<period-end>.md; join with momentum.py rankings. Signals: categories with accelerating units (resale/arbitrage candidates), decelerating ones to avoid, and the operator-relevant ones (electronics accessories, home, tools, office, baby, pet, health, sports, auto parts, industrial).` },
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

OUTPUT: the structured object only. Include every meaningful signal (aim for 6-15), with the numbers and periods in evidence. Confidence reflects data freshness, completeness and how clean the momentum math was. List data_gaps honestly (what you wanted and could not safely buy). total_spend_usd = sum of price_usd over successful billed calls.`
}

const selected = LENSES.filter(l => !ONLY || ONLY.includes(l.key))
const wave1 = selected.filter(l => l.wave === 1)
const wave2 = selected.filter(l => l.wave === 2)

log(`Arc Loop scouts: ${selected.length} lenses, budget ≤ ${selected.reduce((s, l) => s + l.budget, 0)} billed calls (~$${(selected.reduce((s, l) => s + l.budget, 0) * 4.99).toFixed(0)} max)`)

phase('Wave 1')
const r1 = await parallel(wave1.map(l => () => agent(prompt(l), { label: `scout:${l.key}`, phase: 'Wave 1', schema: SIGNAL_SCHEMA })))
const spent1 = r1.filter(Boolean).reduce((s, r) => s + (r.total_spend_usd || 0), 0)
log(`Wave 1 done: ${r1.filter(Boolean).length}/${wave1.length} scouts returned, $${spent1.toFixed(2)} spent`)

phase('Wave 2')
const r2 = await parallel(wave2.map(l => () => agent(prompt(l), { label: `scout:${l.key}`, phase: 'Wave 2', schema: SIGNAL_SCHEMA })))
const spent2 = r2.filter(Boolean).reduce((s, r) => s + (r.total_spend_usd || 0), 0)
log(`Wave 2 done: ${r2.filter(Boolean).length}/${wave2.length} scouts returned, $${spent2.toFixed(2)} spent`)

const scouts = [...r1, ...r2].filter(Boolean)
const failed = selected.filter(l => !scouts.find(s => s.lens === l.key)).map(l => l.key)
return {
  run_date: RUN_DATE,
  scouts,
  failed_lenses: failed,
  total_signals: scouts.reduce((s, r) => s + (r.signals || []).length, 0),
  total_spend_usd: spent1 + spent2,
}
