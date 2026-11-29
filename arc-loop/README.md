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
| Momentum math | `engine/momentum.py` | Drops partial periods, computes YoY, acceleration, share shift, rank moves; joins same-quarter rankings across years; sums Online/Physical splits |
| Critic | `.claude/workflows/arc-loop-critic.js` | Reads the whole ledger, lists weak spots and unverified claims, proposes and runs a few cheap verification queries |
| Theses | `.claude/workflows/arc-loop-theses.js` | 5 angles → shortlist → research (web search, QuickBooks industry benchmarks; no paid tools) → 3 refuters per thesis → synthesis |
| Goal-seek | `engine/goalseek.py` and `dashboard/goalseek.js` | Subscription and deal models; bisection solver for any lever against any target (`mrr@12=10000`, `cum_net@3=10000`, `payback=6`) |
| Dashboard | `dashboard/build.py` → `dashboard/index.html` | Momentum board, thesis cards with verdicts, interactive goal-seek playground, lessons, cost ledger |
| Ledger (git-ignored) | `ledger/budget.json`, `ledger/raw/`, `ledger/runs/<date>/` | Every metered call, every raw table, every run's signals/theses/goal-seek results |

## Run the loop

```bash
# 0. tests (engines + JS parity)
python3 -I -m unittest discover -s arc-loop/engine/tests
node arc-loop/dashboard/goalseek.test.mjs

# 1. scouts, in Claude Code. Workflow: arc-loop-scouts   args: {"run_date": "YYYY-MM-DD"}
#    At most 27 metered Carbon Arc calls against the daily token allotment. Raw tables land in ledger/raw/.
#    Save the workflow's returned object to a file, then:
python3 -I arc-loop/engine/ledger_tools.py save-signals YYYY-MM-DD scouts_result.json

# 2. critic, in Claude Code. Workflow: arc-loop-critic   args: {"run_date": ..., "max_calls": 6, "max_fills": 3}
#    Reads the ledger, lists unverified claims, and runs a few cheap verification queries.
#    Pass max_calls 0 for critique only. Record corrections in ledger/runs/<date>/fills.md.

# 3. theses, in Claude Code. Workflow: arc-loop-theses   args: {"run_date": ..., "n_signals": 158}
#    Five angles, shortlist, web research + QuickBooks benchmarks, three adversarial reviewers per thesis,
#    synthesis. No metered or paid tools. Save the returned object, then:
python3 -I arc-loop/engine/ledger_tools.py save-theses YYYY-MM-DD theses_result.json

# 4. goal-seek every researched thesis, then build the page
python3 -I arc-loop/engine/ledger_tools.py goalseek YYYY-MM-DD
python3 -I arc-loop/dashboard/build.py --run YYYY-MM-DD                      # self-contained local page (git-ignored)
python3 -I arc-loop/dashboard/build.py --run YYYY-MM-DD --out <dir>/page.html --external-data   # page + data.json for private publishing

# 5. next run: see what moved
python3 -I arc-loop/engine/ledger_tools.py diff <previous-date> <new-date>
python3 -I arc-loop/engine/ledger_tools.py signals YYYY-MM-DD "application software" "commercial services"
```

Run it weekly: the same-quarter rankings only change when a new quarter completes, so most weeks the
value is in the critic's verification queries and in re-reviewing theses against fresh evidence.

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
- Verify before you believe. The first run's most dramatic lens (technology adoption: "Squarespace +1,091%",
  "Google -59%") was an incomplete monthly bucket; one 4.99-token query a month earlier exposed it. Its most
  quoted B2B signal (Developer Tools +80.6%) sat on a base 30 times smaller than the category around it.
  The critic workflow exists to catch exactly this.
- Some categories return zero rows even though discovery accepts them (legal, tax preparation, landscaping,
  health-care support). The card panel cannot see services paid by ACH or check.

## Costs of the first run (2026-11-28)

See `ledger/budget.json` for every metered call: 714 daily MCP tokens of the 2,000/day allotment, $0 cash.
Calibration and misroutes used about 20 tokens before the loop rules were written; the rules are what
make the loop cheap to repeat.
