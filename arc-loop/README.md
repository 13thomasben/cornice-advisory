# Arc Loop

An autonomous opportunity-discovery loop for Cornice Advisory. It reads Carbon Arc's alternative
data for momentum, turns the momentum into opportunity theses, attacks each thesis from three
adversarial angles, and goal-seeks the unit economics that would make the survivors pay. Everything
it buys, computes and concludes is written to `ledger/` so the next run can diff against this one.

Two questions it is built to answer, run after run:

1. How do you build a company in the AI age? (durable, compounding, grounded in where spend, attention,
   hiring and software adoption are actually moving)
2. Where is a quick buck? (cash in 30-90 days for a solo operator with little capital)

## What stays out of this repository

This repository is public, so the loop's run data is git-ignored and never pushed:

- `arc-loop/ledger/` (raw Carbon Arc tables, derived signals, theses, the token budget): licensed data.
- `arc-loop/prompts/operator_profile.md` (who the loop is finding opportunities for): personal.
  Start from `operator_profile.example.md`.
- `arc-loop/dashboard/index.html` (the built page embeds the run data). Publish it privately instead.

Only the machinery is versioned: workflows, rulebook, engines, tests and the page builder.

## How it works

```
Carbon Arc panels ──► 11 scouts (one per lens) ──► signals.json ──► 5 thesis angles ──► shortlist
   card spend, web traffic, apps,     $4.99/call, hard caps        ──► web + QuickBooks benchmarks
   SMB payroll, tech adoption,                                       ──► 3 adversarial lenses
   hiring, filings archive, Amazon                                   ──► survivors ──► goal-seek ──► dashboard
```

| Stage | Where | What it does |
|---|---|---|
| Scouts | `.claude/workflows/arc-loop-scouts.js` | 11 agents, one Carbon Arc lens each, strict billed-call budgets, raw tables saved to `ledger/raw/` |
| Rulebook | `prompts/scout_preamble.md` | Everything learned about Carbon Arc pricing, routing misfires and safe query shapes |
| Momentum math | `engine/momentum.py` | Drops partial periods, computes YoY, acceleration, share shift, rank moves; joins same-quarter rankings across years |
| Theses | `.claude/workflows/arc-loop-theses.js` | 5 angles → shortlist → research (WebSearch, ≤2 Firecrawl calls, QuickBooks industry benchmarks) → 3 refuters per thesis → synthesis |
| Goal-seek | `engine/goalseek.py` and `dashboard/goalseek.js` | Subscription and deal models; bisection solver for any lever against any target (`mrr@12=10000`, `cum_net@3=10000`, `payback=6`) |
| Dashboard | `dashboard/build.py` → `dashboard/index.html` | Momentum board, thesis cards with verdicts, interactive goal-seek playground, lessons, cost ledger |
| Ledger (git-ignored) | `ledger/budget.json`, `ledger/raw/`, `ledger/runs/<date>/` | Every metered call, every raw table, every run's signals/theses/goal-seek results |

## Run the loop

```bash
# 0. tests (engine + JS parity)
python3 -I -m unittest discover -s arc-loop/engine/tests
node arc-loop/dashboard/goalseek.test.mjs

# 1. scouts (in Claude Code; ≤27 metered Carbon Arc calls against the daily token allotment, no purchases)
#    Workflow name: arc-loop-scouts   args: {"run_date": "2026-11-28"}
#    -> save the returned object to arc-loop/ledger/runs/<date>/signals.json

# 2. theses (in Claude Code; free web research + QuickBooks benchmarks only, no paid tools)
#    Workflow name: arc-loop-theses   args: {"run_date": ..., "signals": [...], "headlines": [...], "operator_profile": "..."}
#    -> save to arc-loop/ledger/runs/<date>/theses.json

# 3. goal-seek the survivors
python3 -I arc-loop/engine/goalseek.py batch < jobs.json > arc-loop/ledger/runs/<date>/goalseek.json

# 4. rebuild the dashboard
python3 -I arc-loop/dashboard/build.py --run <date>
```

To run it on a schedule, use `/loop` in Claude Code or a scheduled task that posts the two workflow
invocations; the scouts are idempotent per `run_date` (they skip tables already saved under
`ledger/raw/<run_date>_*`).

## Goal-seek CLI

```bash
python3 -I arc-loop/engine/goalseek.py simulate                       # default subscription model
python3 -I arc-loop/engine/goalseek.py solve --solve conversion --target mrr@12=10000
python3 -I arc-loop/engine/goalseek.py --model deal --set deal_value=4000 solve --solve close_rate --target cum_net@3=15000
python3 -I arc-loop/engine/goalseek.py sensitivity --metric mrr@12   # which lever matters most
```

Metrics: `mrr@N`, `cum_net@N`, `cum_revenue@N`, `customers@N`, `profit_per_hour@N`, `payback`, `drawdown`, `ltv_cac`.

## Carbon Arc: what the loop learned the hard way

- **Units: the "price" Carbon Arc reports is in MCP tokens, taken first from the plan's daily allotment
  (2,000/day here, reset midnight ET, unused tokens expire). Purchased Primary tokens ($1 each) are only
  touched after the daily allotment is exhausted; this account has never bought any, so cash spent is $0.**
- **Token price is set per dataset and is invisible until after the call.** Category calls on card spend, web
  traffic, foot traffic and app downloads cost a flat **4.99 tokens** (≤ ~25 entities × ≤ 12 periods). The same
  call shape cost **290.90 tokens** on a Web Content product catalog (GPT Store), **177.21** on Firmographics job
  openings, **100** for one narrative question to the filings archive, 7.74 on Amazon category units and
  6.94 on the SMB payroll panel. A query with a multi-value dimension filter (NAICS codes) was priced at
  **37,320 tokens** and refused by the daily cap. The rulebook now carries a hard allowlist of insight ids
  with known prices; anything else needs explicit permission naming the price.
- The natural-language router misroutes anything but the simplest shapes ("top 30 categories ... trends"
  became ticker CAT; "employers by NAICS" became a product called Core). Time series go through
  `framework_to_insight` with validated `carc_id`s; the only natural-language shapes used are the
  single-period ranking across all categories and narrative questions about the filings archive.
- The reliable wide shape is `Top 25 categories by total <metric> in the United States during <Qn YYYY>`.
  Buying the same quarter in consecutive years gives seasonality-free YoY and acceleration for every
  category in two or three calls.
- `framework_to_insight` accepts about 4 category entities per call, and a few ids (73, 116) make the
  whole call fail even though discovery accepts them.
- The most recent quarter is always partial. Drop it before computing growth.

## Costs of the first run (2026-11-28)

See `ledger/budget.json` for every metered call: 714 daily MCP tokens of the 2,000/day allotment, $0 cash.
Calibration and misroutes used about 20 tokens before the loop rules were written; the rules are what
make the loop cheap to repeat.
