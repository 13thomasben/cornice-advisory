"""
Build the Arc Loop dashboard (a single self-contained HTML page) from the ledger.

    python3 arc-loop/dashboard/build.py --run 2026-11-28 [--out arc-loop/dashboard/index.html]

Reads arc-loop/ledger/runs/<run>/{signals,theses,goalseek,synthesis}.json and arc-loop/ledger/budget.json.
Missing files are tolerated (the section renders an empty state) so the page can be built at any loop stage.
Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # arc-loop/


def load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default


def build(run: str, external: bool = False):
    """Return (html, data). With external=True the page fetches data.json instead of inlining the data."""
    runs = os.path.join(ROOT, "ledger", "runs", run)
    signals = load(os.path.join(runs, "signals.json"), {"scouts": []})
    theses = load(os.path.join(runs, "theses.json"), {"results": [], "synthesis": None})
    goalseek = load(os.path.join(runs, "goalseek.json"), [])
    critique = load(os.path.join(runs, "critique.json"), None)
    goalseek_first = load(os.path.join(runs, "goalseek_first_draft.json"), [])
    budget = load(os.path.join(ROOT, "ledger", "budget.json"), {})
    with open(os.path.join(HERE, "goalseek.js")) as fh:
        gs_js = fh.read()

    gs_by_id = {g.get("id"): g for g in goalseek}
    synth = theses.get("synthesis") or {}
    ranked = {r["thesis_id"]: r for r in (synth.get("ranked") or [])}
    cards = []
    for x in theses.get("results", []):
        t0, r = x["thesis"], x.get("research", {})
        rv = x.get("revised")
        t = rv["thesis"] if rv else t0
        vs = (rv.get("verdicts") or []) if rv else x.get("verdicts", [])
        rk = ranked.get(t0["id"], {})
        vmap = lambda lst: [{"lens": v["lens"], "refuted": v["refuted"], "confidence": v["confidence"], "reasoning": v["reasoning"], "fix": v.get("fix_if_any")} for v in lst]
        cards.append({
            "id": t0["id"], "title": t["title"], "type": t["type"], "angle": t0.get("angle"),
            "one_liner": t["one_liner"], "target_customer": t["target_customer"], "offer": t["offer"],
            "price_point": t["price_point"], "why_now": t["why_now"], "ai_leverage": t["ai_leverage"],
            "customer_capture": t["customer_capture"], "moat": t["moat"], "first_30_days": t["first_30_days"],
            "model": t["model"], "params": (t["params"] if rv else (r.get("adjusted_params") or t["params"])), "original_params": t0["params"],
            "primary_goal": t["primary_goal"], "risks": t.get("risks", []), "fit_score": t.get("fit_score"),
            "competitors": r.get("competitors", []), "demand_evidence": r.get("demand_evidence", []),
            "industry_benchmark": r.get("industry_benchmark"), "red_flags": r.get("red_flags", []), "green_flags": r.get("green_flags", []),
            "sources": r.get("sources_used", []),
            "verdicts": vmap(vs),
            "survives": (rv.get("survives") if rv else x.get("survives")),
            "review_complete": (rv.get("review_complete") if rv else x.get("review_complete", len(vs) == 3)),
            "revised": bool(rv), "round": (rv or {}).get("round"),
            "first_draft": ({"title": t0["title"], "price_point": t0["price_point"], "primary_goal": t0["primary_goal"],
                             "verdicts": vmap(x.get("verdicts", []))} if rv else None),
            "changes": t.get("changes", []), "dropped_evidence": t.get("dropped_evidence", []),
            "validation_tests": t.get("validation_tests", []), "goalseek_result": t.get("goalseek_result"),
            "goalseek_check": (rv or {}).get("goalseek_check"),
            "rank": rk.get("rank"), "score": rk.get("score"), "verdict_summary": rk.get("verdict_summary"),
            "why_it_wins": rk.get("why_it_wins"), "next_action": rk.get("next_action_this_week"),
            "goalseek": gs_by_id.get(t0["id"]),
        })
    cards.sort(key=lambda c: (c["rank"] is None, c["rank"] or 999, -(c["score"] or 0)))

    data = {
        "run": run,
        "built": date.today().isoformat(),
        "lenses": [{"key": s["lens"], "headline": s.get("headline"), "signals": s.get("signals", []),
                     "status": s.get("status"), "status_note": s.get("status_note"),
                     "spend": s.get("total_spend_usd", 0), "gaps": s.get("data_gaps", []),
                     "calls": s.get("billed_calls", [])} for s in signals.get("scouts", [])],
        "failed_lenses": signals.get("failed_lenses", []),
        "theses": cards,
        "synthesis": {"lessons": synth.get("lessons", []), "playbook": synth.get("playbook", []),
                       "quick_buck": synth.get("quick_buck_shortlist", []), "rerun": synth.get("rerun_next_loop", [])},
        "budget": budget,
        "critique": critique,
        "goalseek_first": [{k: g.get(k) for k in ("id", "title", "metric", "target", "variable", "solution", "feasible", "current_value")} for g in goalseek_first],
    }
    data_expr = 'await (await fetch("data.json")).json()' if external else json.dumps(data).replace("</", "<\\/")
    html = TEMPLATE.replace("/*__GOALSEEK_JS__*/", gs_js).replace("/*__DATA__*/", data_expr)
    return html, data


TEMPLATE = r"""<title>Cornice Arc Loop</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,600;1,400&family=Karla:wght@400;500;700&display=swap">
<style>
/* Layout: one 1080px column, quiet navy editorial chrome from the Cornice site, data in blue/orange/aqua. */
:root{
  --bg:#f8fafc; --surface:#ffffff; --surface-2:#f1f5f9; --fg:#0f1f33; --muted:#64748b; --line:#e2e8f0; --line-2:#cbd5e1;
  --accent:#1b2d4a; --accent-2:#4a6a94; --s1:#257de0; --s2:#f47230; --s3:#00b894; --good:#008a17; --warn:#d28e05; --bad:#ec4647;
  --serif:'Cormorant Garamond',Georgia,'Times New Roman',serif; --sans:'Karla',system-ui,-apple-system,'Segoe UI',sans-serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){ --bg:#0c1929; --surface:#152a45; --surface-2:#1b2d4a; --fg:#f1f5f9; --muted:#94a3b8; --line:#24395c; --line-2:#2e4a72; --accent:#e2e8f0; --accent-2:#94a3b8; --s1:#338ced; --s2:#e76624; --s3:#00a888; --good:#0aac23; --warn:#d28e05; --bad:#eb6263; color-scheme:dark } }
:root[data-theme="dark"]{ --bg:#0c1929; --surface:#152a45; --surface-2:#1b2d4a; --fg:#f1f5f9; --muted:#94a3b8; --line:#24395c; --line-2:#2e4a72; --accent:#e2e8f0; --accent-2:#94a3b8; --s1:#338ced; --s2:#e76624; --s3:#00a888; --good:#0aac23; --warn:#d28e05; --bad:#eb6263; color-scheme:dark }
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font-family:var(--sans);font-size:15px;line-height:1.5;margin:0;overflow-wrap:break-word}
.kv dd,.verdict,.note,li{overflow-wrap:anywhere}
.wrap{max-width:1080px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:0 64px}
h1,h2,h3{font-family:var(--serif);font-weight:600;letter-spacing:.005em;text-wrap:balance;margin:0}
h1{font-size:2.6rem;line-height:1.05}
h2{font-size:1.75rem;margin-top:56px;padding-top:24px;border-top:1px solid var(--line)}
h3{font-size:1.25rem}
p{margin:.4em 0;max-width:68ch}
.eyebrow{font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:700}
header{padding-block:40px 8px;display:grid;gap:14px}
.meta{display:flex;flex-wrap:wrap;gap:10px 24px;color:var(--muted);font-size:.9rem}
.meta b{color:var(--fg);font-weight:500;font-variant-numeric:tabular-nums}
.lede{font-size:1.1rem;max-width:72ch}
.pill{display:inline-block;font-size:.72rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;padding:2px 8px;border-radius:999px;border:1px solid var(--line-2);color:var(--muted)}
.pill.company{border-color:var(--s1);color:var(--s1)} .pill.quick_buck{border-color:var(--s2);color:var(--s2)}
.pill.ok{border-color:var(--good);color:var(--good)} .pill.ko{border-color:var(--bad);color:var(--bad)} .pill.wn{border-color:var(--warn);color:var(--warn)}
.grid{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.lens{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:18px;min-width:0;display:grid;gap:10px;align-content:start}
.lens .head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 8px;align-items:baseline}
.lens .head small{color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.lens .headline{color:var(--fg);font-size:.95rem}
.chart{width:100%;display:block;overflow:visible}
.chart text{font-family:var(--sans);font-size:11px;fill:var(--fg)}
.chart text.val{fill:var(--muted);font-variant-numeric:tabular-nums}
.chart .grid-line{stroke:var(--line);stroke-width:1}
.chart .zero{stroke:var(--line-2);stroke-width:1}
.chart rect.bar{rx:0}
.legend{display:flex;gap:16px;font-size:.78rem;color:var(--muted);flex-wrap:wrap}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
details{border-top:1px dashed var(--line);padding-top:6px} summary{cursor:pointer;color:var(--muted);font-size:.85rem}
table{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top} th{color:var(--muted);font-weight:500}
td.num,th.num{text-align:right}
.tablewrap{overflow-x:auto;min-width:0;max-width:100%}
.lens>*,.card>*,.gs>*,#gs-out>*,.kv>dd,.grid>*,.ops>*,.result>*{min-width:0}
code,a{overflow-wrap:anywhere}
.lens,.card,.gs,header{grid-template-columns:minmax(0,1fr)}
.cards{display:grid;gap:18px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:22px;display:grid;gap:12px;min-width:0}
.card.top{border-color:var(--accent-2)}
.card .title{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.card .title .rank{font-family:var(--serif);font-size:1.6rem;color:var(--accent-2);min-width:2ch;font-variant-numeric:tabular-nums}
.kv{display:grid;grid-template-columns:140px 1fr;gap:6px 14px;font-size:.92rem} .kv dt{color:var(--muted)} .kv dd{margin:0;min-width:0}
@media (max-width:560px){.kv{grid-template-columns:1fr} .kv dt{margin-top:6px}}
.verdicts{display:flex;flex-wrap:wrap;gap:8px}
.verdict{border:1px solid var(--line);border-radius:4px;padding:8px 10px;font-size:.85rem;flex:1 1 220px;min-width:0}
.verdict .l{display:flex;justify-content:space-between;gap:8px;margin-bottom:4px}
ul{margin:.3em 0;padding-left:1.2em} li{margin:.2em 0}
.gs{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:22px;display:grid;gap:18px}
.gs .controls{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.gs label{display:grid;gap:4px;font-size:.85rem;color:var(--muted)}
.gs input,.gs select{font:inherit;color:var(--fg);background:var(--surface-2);border:1px solid var(--line-2);border-radius:4px;padding:6px 8px;min-width:0;width:100%}
.gs input[type=range]{padding:0;background:transparent;border:0}
.gs .row{display:flex;justify-content:space-between;gap:8px;font-variant-numeric:tabular-nums;color:var(--fg)}
.gs button{font:inherit;font-weight:700;background:var(--accent);color:var(--bg);border:0;border-radius:4px;padding:10px 16px;cursor:pointer}
.gs button:focus-visible,.gs input:focus-visible,.gs select:focus-visible,summary:focus-visible{outline:2px solid var(--s1);outline-offset:2px}
.result{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}
.stat{background:var(--surface-2);border-radius:4px;padding:12px}
.stat .n{font-size:1.5rem;font-family:var(--serif);font-weight:600;font-variant-numeric:tabular-nums}
.stat .k{font-size:.78rem;color:var(--muted)}
.note{color:var(--muted);font-size:.88rem}
.ops{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.tooltip{position:fixed;pointer-events:none;background:var(--fg);color:var(--bg);font-size:.8rem;padding:6px 8px;border-radius:4px;max-width:320px;z-index:20;opacity:0;transition:opacity .1s}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
code{font-family:var(--mono);font-size:.85em;background:var(--surface-2);padding:1px 5px;border-radius:3px}
.empty{color:var(--muted);font-style:italic;padding:12px;border:1px dashed var(--line-2);border-radius:6px}
</style>
<div class="wrap">
<header>
  <div class="eyebrow">Cornice Advisory · alternative-data opportunity loop</div>
  <h1>Cornice Arc Loop</h1>
  <p class="lede">An autonomous loop that reads Carbon Arc's card-spend, web-traffic, app, workforce, hiring and filings data for momentum, turns it into opportunity theses, attacks each thesis from three adversarial angles, and goal-seeks the unit economics that would make the survivors pay.</p>
  <div class="meta" id="meta"></div>
</header>

<h2 id="momentum">Momentum board</h2>
<p class="note">Each lens is one Carbon Arc data panel. Bars are year-over-year change of the latest complete period (partial periods dropped); hover a bar for the evidence. Growing and shrinking categories are both opportunities: one to sell into, the other to sell efficiency or an exit to.</p>
<div class="legend"><span><i style="background:var(--s1)"></i>Growing</span><span><i style="background:var(--s2)"></i>Shrinking</span><span><i style="background:var(--s3)"></i>Qualitative / level</span></div>
<div class="grid" id="lenses"></div>

<h2 id="opportunities">Opportunity theses</h2>
<p class="note">Twenty-five theses came from five angles; six were shortlisted and researched on the open web and against QuickBooks small-business benchmarks, then attacked through three adversarial lenses (is the demand real, can one person execute it, is the data misread). Every first draft that got a full review was refuted. Each was then revised against its reviewers' fixes, with goal-seek setting a target the evidence supports, and reviewed again. A thesis survives when at most one lens still refutes it.</p>
<div id="gap"></div>
<div class="cards" id="theses"></div>

<h2 id="goalseek">Goal-seek</h2>
<p class="note">Pick a thesis to load its researched unit economics, or start from a blank model. Set a target (for example $10k MRR by month 12) and choose which lever to solve for. The solver brackets on a grid and bisects; integer levers (build months) are solved on the integer grid. All math runs in your browser and matches the Python engine in the repo.</p>
<div class="gs" id="gs"></div>

<h2 id="lessons">What this run says about building a company in the AI age</h2>
<div id="lessons"></div>

<h2 id="critique">What this run could not verify</h2>
<p class="note">A separate critic agent read the whole ledger and asked what modality was not run, which claims rest on thin data, and which single extra query would most change the ranking. Its three proposed fills were then run as five verification queries; their results appear on the momentum board as "check" lenses and overturned one lens outright.</p>
<div id="critique"></div>

<h2 id="ops">Loop operations</h2>
<div class="ops" id="ops"></div>
</div>
<div class="tooltip" id="tip" role="status" aria-live="polite"></div>

<script>
/*__GOALSEEK_JS__*/
</script>
<script>
(async function(){
let DATA;
try { DATA = /*__DATA__*/; }
catch (err) { document.querySelector('#lenses').innerHTML = '<div class="empty">Could not load the run data (data.json). Rebuild the page with build.py.</div>'; return; }
const $ = (s, el=document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = v => (v==null||isNaN(v)) ? '–' : (v*100).toFixed(1).replace(/\.0$/,'') + '%';
const usd = v => (v==null||isNaN(v)) ? '–' : (v<0?'-':'') + '$' + Math.abs(v).toLocaleString(undefined,{maximumFractionDigits:0});
const num = (v,d=2) => (v==null||isNaN(v)) ? '–' : Number(v).toLocaleString(undefined,{maximumFractionDigits:d});
const tip = $('#tip');
function showTip(e, html){ tip.innerHTML = html; tip.style.opacity = 1; moveTip(e); }
function moveTip(e){ const x = Math.min(e.clientX + 12, window.innerWidth - 330); tip.style.left = x + 'px'; tip.style.top = (e.clientY + 14) + 'px'; }
function hideTip(){ tip.style.opacity = 0; }

// ---- header meta
(function(){
  const spent = (DATA.budget.carbon_arc?.calls||[]).reduce((s,c)=>s+(c.price||0),0) + (DATA.budget.carbon_arc?.unrecorded_tokens||0);
  const calls = (DATA.budget.carbon_arc?.calls||[]).filter(c=>c.price>0).length;
  const nsig = DATA.lenses.reduce((s,l)=>s+l.signals.length,0);
  const surv = DATA.theses.filter(t=>t.survives).length;
  $('#meta').innerHTML = `<span>Run <b>${esc(DATA.run)}</b></span><span>Lenses <b>${DATA.lenses.length}</b></span><span>Signals <b>${nsig}</b></span><span>Theses <b>${DATA.theses.length}</b> · survived <b>${surv}</b></span><span>Carbon Arc daily tokens used <b>${num(spent,0)}</b> of 2,000 over <b>${calls}</b> metered calls · cash spent <b>$0</b></span>`;
})();

// ---- momentum board
(function(){
  const host = $('#lenses');
  if (!DATA.lenses.length){ host.innerHTML = '<div class="empty">No scout output yet. Run the arc-loop-scouts workflow, then rebuild this page.</div>'; return; }
  for (const l of DATA.lenses){
    // one bar per entity: prefer the yoy signal, else the largest-magnitude quantitative one
    const byEnt = new Map();
    for (const s of l.signals){ if (!['yoy','accel','share_shift'].includes(s.magnitude_kind) || typeof s.magnitude!=='number') continue; const k = s.entity; const cur = byEnt.get(k); if (!cur || (s.magnitude_kind==='yoy' && cur.magnitude_kind!=='yoy') || (cur.magnitude_kind===s.magnitude_kind && Math.abs(s.magnitude)>Math.abs(cur.magnitude))) byEnt.set(k, s); }
    const quant = [...byEnt.values()].sort((a,b)=>b.magnitude-a.magnitude).slice(0,12);
    const qual = l.signals.filter(s => !quant.includes(s));
    const el = document.createElement('section'); el.className='lens';
    const isFill = l.key.startsWith('fill_');
    const stPill = l.status==='artifact' ? '<span class="pill ko">artifact · do not use</span>' : l.status==='qualified' ? '<span class="pill wn">qualified by later check</span>' : isFill ? '<span class="pill ok">verification query</span>' : '';
    el.innerHTML = `<div class="head"><h3>${esc(l.key.replace(/^fill_/,'check: ').replace(/_/g,' '))}</h3><small>${num(l.spend,0)} tokens · ${l.signals.length} signals</small></div>${stPill?`<div>${stPill}</div>`:''}<div class="headline">${esc(l.headline||'')}</div>${l.status_note?`<div class="note">${esc(l.status_note)}</div>`:''}`;
    if (quant.length && l.status!=='artifact'){
      const rowH = 22, labelW = 156, w = 460, chartW = w - labelW - 64, h = quant.length*rowH + 8;
      const maxAbs = Math.max(0.01, ...quant.map(s=>Math.abs(s.magnitude)));
      const x0 = labelW + chartW*(maxAbs/(2*maxAbs));
      const scale = v => labelW + chartW*((v + maxAbs)/(2*maxAbs));
      let svg = `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(l.key)} year-over-year change by entity">`;
      svg += `<line class="zero" x1="${x0}" x2="${x0}" y1="0" y2="${h}"/>`;
      quant.forEach((s,i)=>{
        const y = i*rowH + 4; const v = s.magnitude; const x1 = Math.min(x0, scale(v)), x2 = Math.max(x0, scale(v));
        const fill = v >= 0 ? 'var(--s1)' : 'var(--s2)';
        const name = s.entity.length > 24 ? s.entity.slice(0,23)+'…' : s.entity;
        svg += `<g class="mark" data-i="${i}"><text x="${labelW-6}" y="${y+13}" text-anchor="end">${esc(name)}</text>`;
        svg += `<rect class="bar" x="${x1}" y="${y+3}" width="${Math.max(1.5, x2-x1)}" height="${rowH-8}" fill="${fill}"/>`;
        // value label: right of the bar for positives, right of the zero line for negatives (keeps it clear of the name column)
        svg += `<text class="val" x="${v>=0 ? x2+5 : x0+5}" y="${y+13}" text-anchor="start">${s.magnitude_kind==='share_shift' ? (v*100).toFixed(2)+' pts' : pct(v)}</text></g>`;
      });
      svg += '</svg>';
      el.insertAdjacentHTML('beforeend', svg);
      el.querySelectorAll('.mark').forEach((g)=>{ const s = quant[+g.dataset.i];
        g.addEventListener('mousemove', e=>showTip(e, `<b>${esc(s.entity)}</b> · ${esc(s.metric)}<br>${esc(s.magnitude_kind)} ${pct(s.magnitude)} · ${esc(s.period)}${s.baseline_period? ' vs '+esc(s.baseline_period):''}<br>${esc(s.evidence)}<br><i>${esc(s.why_it_matters)}</i>`));
        g.addEventListener('mouseleave', hideTip); });
    }
    const rows = l.signals.map(s=>`<tr><td>${esc(s.entity)}</td><td>${esc(s.metric)}</td><td>${esc(s.direction)}</td><td class="num">${s.magnitude_kind==='narrative'?'–':(s.magnitude_kind==='level'?num(s.magnitude,0):pct(s.magnitude))}</td><td>${esc(s.period)}</td><td>${esc(s.evidence)}<br><span class="note">${esc(s.why_it_matters)}</span></td><td class="num">${num(s.confidence,2)}</td></tr>`).join('');
    el.insertAdjacentHTML('beforeend', `<details><summary>All ${l.signals.length} signals as a table${l.gaps.length? ' · '+l.gaps.length+' data gaps':''}</summary><div class="tablewrap"><table><thead><tr><th>Entity</th><th>Metric</th><th>Dir</th><th class="num">Δ</th><th>Period</th><th>Evidence</th><th class="num">Conf.</th></tr></thead><tbody>${rows}</tbody></table></div>${l.gaps.length?'<p class="note"><b>Gaps:</b> '+l.gaps.map(esc).join(' · ')+'</p>':''}</details>`);
    host.appendChild(el);
  }
  if (DATA.failed_lenses.length) host.insertAdjacentHTML('beforeend', `<div class="empty">Scouts that returned nothing: ${DATA.failed_lenses.map(esc).join(', ')}</div>`);
})();

// ---- goal-seek gap table: what each goal needs versus what the evidence supports
const clean = s => String(s ?? '').replace(/\*\*/g,'').replace(/`/g,'');
(function(){
  const host = $('#gap'); const first = DATA.goalseek_first || [];
  if (!first.length && !DATA.theses.some(t=>t.goalseek)) return;
  const fmtLever = v => v==null ? 'n/a' : (v<1 ? (v*100).toFixed(1)+'%' : num(v,1));
  const fmtGoal = (m,t) => `${esc(m)} = ${m.startsWith('customers')||m==='payback' ? num(t,0) : usd(t)}`;
  const rows = DATA.theses.map(t=>{ const f = first.find(g=>g.id===t.id); const g = t.revised ? t.goalseek : null;
    const cell = x => x ? `<td>${fmtGoal(x.metric, x.target)}</td><td class="num">${fmtLever(x.solution)}</td><td class="num">${fmtLever(x.current_value)}</td><td class="num">${(x.solution!=null && x.current_value) ? (x.solution/x.current_value).toFixed(1)+'×' : 'n/a'}</td>` : '<td>–</td><td class="num">–</td><td class="num">–</td><td class="num">–</td>';
    return `<tr><td>${esc(t.title)}<div class="note">${esc(f ? GS_LABEL(f.variable) : (g ? GS_LABEL(g.variable) : ''))}${(f && g && g.variable!==f.variable) ? esc('; revised model solves ' + GS_LABEL(g.variable).toLowerCase()) : ''}</div></td>${cell(f)}${cell(g)}</tr>`; }).join('');
  host.innerHTML = `<section class="lens" style="margin-bottom:18px"><h3>Goal-seek: what each goal needs against the researched estimate</h3><p class="note">For each thesis the solver finds the close rate or conversion needed to hit its goal. "Estimate" is the researcher agent's judgment of a realistic value after reading the web evidence; it is an estimate, not a measured rate. A ratio above 1× means the goal needs more than that estimate; every first draft did, which is one reason reviewers refuted them. The revisions were required to pick goals at or below it.</p><div class="tablewrap"><table><thead><tr><th rowspan="2">Thesis</th><th colspan="4">First draft</th><th colspan="4">Revised</th></tr><tr><th>Goal</th><th class="num">Needs</th><th class="num">Estimate</th><th class="num">Ratio</th><th>Goal</th><th class="num">Needs</th><th class="num">Estimate</th><th class="num">Ratio</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
})();
function GS_LABEL(k){ return (window.ArcGoalSeek.LABELS[k]||k); }

// ---- theses
const state_fmt = (metric, v) => (v==null||isNaN(v)) ? 'n/a' : (metric.startsWith('customers')||metric==='payback' ? num(v,1) : (metric.startsWith('profit_per_hour') ? usd(v)+'/h' : usd(v)));
(function(){
  const host = $('#theses');
  if (!DATA.theses.length){ host.innerHTML = '<div class="empty">The thesis round has not finished for this run. Run the arc-loop-theses workflow, then rebuild this page.</div>'; return; }
  DATA.theses.forEach((t, idx)=>{
    const vs = t.verdicts.map(v=>{ const full = clean(v.reasoning), short = full.length>340 ? full.slice(0,340).replace(/\s+\S*$/,'')+'…' : full;
      return `<div class="verdict"><div class="l"><span>${esc(v.lens.replace(/_/g,' '))}</span><span class="pill ${v.refuted?'ko':'ok'}">${v.refuted?'refuted':'holds'} · ${Math.round(v.confidence*100)}%</span></div><div class="note">${esc(short)}</div>${full.length>340?`<details><summary>Full reasoning</summary><div class="note">${esc(full)}</div></details>`:''}${v.fix?`<div class="note"><b>Fix:</b> ${esc(clean(v.fix))}</div>`:''}</div>`; }).join('');
    const g = t.goalseek;
    const gsLine = g ? (g.feasible ? `Solve <code>${esc(g.variable)}</code> → <b>${num(g.solution, g.solution<1?4:1)}</b> reaches ${esc(g.metric)} = ${usd(g.target)} (${esc(g.message)})` : `Target ${esc(g.metric)} = ${usd(g.target)} not reachable by <code>${esc(g.variable)}</code>: ${esc(g.message)}`) : '';
    const gr = t.goalseek_result, gc = t.goalseek_check;
    const gsExtra = (g && g.current_value!=null ? `<div class="note">Researched estimate of that lever: ${num(g.current_value, g.current_value<1?3:1)} (a judgment, not a measured rate). At those params the model gives ${state_fmt(g.metric, g.at_current_params && g.at_current_params.metric_value)}, takes about ${num(g.founder_hours_per_month_at_current,0)} founder hours a month while selling, and expects ${num(g.expected_sales_by_goal_month,1)} sales by month ${g.goal_month}: a ${pct(g.p_zero_sales_by_goal_month)} chance of none at all.</div>` : '')
      + (gr && gr.note ? `<div class="note">Reviser: ${esc(gr.note)}</div>` : '')
      + (gc ? `<div class="note">Reviewer re-ran it: ${gc.matches_thesis?'numbers match':'numbers do not match'}; required value ${gc.plausible?'plausible':'not plausible'}. ${esc(gc.note||'')}</div>` : '');
    const bm = t.industry_benchmark && t.industry_benchmark.naics ? `<dt>Industry benchmark</dt><dd>${esc(t.industry_benchmark.industry||'')} (NAICS ${esc(t.industry_benchmark.naics)}): typical small-firm profit ${usd(t.industry_benchmark.national_profit_median_usd)}${t.industry_benchmark.national_revenue_median_usd?`, revenue ${usd(t.industry_benchmark.national_revenue_median_usd)}`:''}${t.industry_benchmark.national_margin_pct!=null?`, margin ${num(t.industry_benchmark.national_margin_pct,1)}%`:''}. <span class="note">${esc(t.industry_benchmark.note||'')}</span></dd>` : '';
    const el = document.createElement('article'); el.className = 'card' + (idx<3 && t.survives ? ' top' : '');
    el.innerHTML = `
      <div class="title"><span class="rank">${t.rank ?? '–'}</span><h3>${esc(t.title)}</h3><span class="pill ${esc(t.type)}">${t.type==='quick_buck'?'quick buck':'company'}</span>${t.revised?'<span class="pill">revised after review</span>':''}${t.survives?`<span class="pill ok">survived ${t.revised?'re-review':'review'}</span>`:(t.review_complete===false?'<span class="pill wn">review incomplete</span>':'<span class="pill ko">refuted</span>')}${t.score!=null?`<span class="pill">score ${num(t.score,2)}</span>`:''}</div>
      <p>${esc(t.one_liner)}</p>
      <dl class="kv">
        <dt>Buyer</dt><dd>${esc(t.target_customer)}</dd>
        <dt>Offer · price</dt><dd>${esc(t.offer)} <b>· ${esc(t.price_point)}</b></dd>
        <dt>Why now</dt><dd><ul>${t.why_now.map(w=>`<li>${esc(w)}</li>`).join('')}</ul></dd>
        <dt>AI leverage</dt><dd>${esc(t.ai_leverage)}</dd>
        <dt>First 10 customers</dt><dd>${esc(t.customer_capture)}</dd>
        <dt>Moat</dt><dd>${esc(t.moat)}</dd>
        ${bm}
        ${t.competitors.length?`<dt>Competitors</dt><dd><ul>${t.competitors.slice(0,6).map(c=>`<li>${c.url?`<a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.name)}</a>`:esc(c.name)}${c.pricing?' · '+esc(c.pricing):''} <span class="note">${esc(c.note)}</span></li>`).join('')}</ul></dd>`:''}
        ${t.green_flags.length||t.red_flags.length?`<dt>Flags</dt><dd>${t.green_flags.map(f=>`<div><span class="pill ok">+</span> ${esc(f)}</div>`).join('')}${t.red_flags.map(f=>`<div><span class="pill wn">!</span> ${esc(f)}</div>`).join('')}</dd>`:''}
        ${t.validation_tests.length?`<dt>Tests before building</dt><dd><ul>${t.validation_tests.map(v=>`<li><b>${esc(v.test)}</b> <span class="note">${usd(v.cost_usd)} · ${num(v.days,0)} days</span><div class="note">Pass: ${esc(v.pass_criterion)}</div><div class="note">Kill: ${esc(v.kill_criterion)}</div></li>`).join('')}</ul></dd>`:''}
        ${gsLine?`<dt>Goal-seek</dt><dd>${gsLine}${gsExtra} <button type="button" class="load" data-id="${esc(t.id)}" style="font:inherit;font-size:.8rem;margin-left:6px;padding:2px 8px;border-radius:4px;border:1px solid var(--line-2);background:var(--surface-2);color:var(--fg);cursor:pointer">open in goal-seek</button></dd>`:''}
        ${t.next_action?`<dt>This week</dt><dd><b>${esc(t.next_action)}</b></dd>`:''}
      </dl>
      <div class="verdicts">${vs}</div>
      ${t.first_draft?`<details><summary>What the first draft got wrong (${t.first_draft.verdicts.filter(v=>v.refuted).length} of ${t.first_draft.verdicts.length} reviewers refuted it)</summary><div class="kv" style="margin-top:8px"><dt>First draft</dt><dd>${esc(t.first_draft.title)} · ${esc(t.first_draft.price_point)} · goal ${esc(t.first_draft.primary_goal.metric)} = ${usd(t.first_draft.primary_goal.target)}</dd>${t.first_draft.verdicts.length?`<dt>Reviewers said</dt><dd><ul>${t.first_draft.verdicts.map(v=>`<li><b>${esc(v.lens.replace(/_/g,' '))}:</b> ${esc(v.reasoning.slice(0,420))}${v.reasoning.length>420?'…':''}</li>`).join('')}</ul></dd>`:'<dt>Reviewers</dt><dd>The first review was cut short; the revision was held to the same standards.</dd>'}${t.changes.length?`<dt>What changed</dt><dd><ul>${t.changes.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></dd>`:''}${t.dropped_evidence.length?`<dt>Evidence dropped</dt><dd><ul>${t.dropped_evidence.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></dd>`:''}</div></details>`:''}
      <details><summary>30-day plan, risks, sources</summary><div class="kv" style="margin-top:8px"><dt>First 30 days</dt><dd><ol>${t.first_30_days.map(s=>`<li>${esc(s)}</li>`).join('')}</ol></dd><dt>Risks</dt><dd><ul>${t.risks.map(s=>`<li>${esc(s)}</li>`).join('')}</ul></dd>${t.demand_evidence.length?`<dt>Demand evidence</dt><dd><ul>${t.demand_evidence.map(d=>`<li>${esc(d.claim)}${d.source_url?` <a href="${esc(d.source_url)}" target="_blank" rel="noopener">source</a>`:''}</li>`).join('')}</ul></dd>`:''}${t.sources.length?`<dt>Sources</dt><dd>${t.sources.slice(0,8).map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(u.replace(/^https?:\/\//,'').slice(0,60))}</a>`).join(' · ')}</dd>`:''}</div></details>`;
    host.appendChild(el);
  });
  host.addEventListener('click', e=>{ const b = e.target.closest('button.load'); if(!b) return; loadThesis(b.dataset.id); document.getElementById('goalseek').scrollIntoView({behavior:'smooth'}); });
})();

// ---- goal-seek playground
const GS = window.ArcGoalSeek;
const gsHost = $('#gs');
let state = { model:'subscription', params: Object.assign({}, GS.MODELS.subscription), metric:'mrr@12', target:10000, solve:'conversion', thesis:null };
function loadThesis(id){ const t = DATA.theses.find(x=>x.id===id); if(!t) return; state.model = t.model; state.params = Object.assign({}, GS.MODELS[t.model], t.params); state.metric = t.primary_goal.metric; state.target = t.primary_goal.target; state.solve = t.primary_goal.solve_for in GS.MODELS[t.model] ? t.primary_goal.solve_for : Object.keys(GS.MODELS[t.model])[0]; state.thesis = t; renderGS(); }
function renderGS(){
  const keys = Object.keys(GS.MODELS[state.model]);
  const metricOpts = ['mrr@6','mrr@12','mrr@18','cum_net@3','cum_net@6','cum_net@12','cum_net@18','cum_revenue@3','cum_revenue@6','customers@12','payback','profit_per_hour@6','profit_per_hour@12'];
  gsHost.innerHTML = `
    <div class="controls">
      <label>Thesis<select id="gs-thesis"><option value="">blank model</option>${DATA.theses.map(t=>`<option value="${esc(t.id)}" ${state.thesis&&state.thesis.id===t.id?'selected':''}>${esc(t.title)}</option>`).join('')}</select></label>
      <label>Model<select id="gs-model"><option value="subscription" ${state.model==='subscription'?'selected':''}>subscription (recurring)</option><option value="deal" ${state.model==='deal'?'selected':''}>deal (one-off)</option></select></label>
      <label>Target metric<select id="gs-metric">${metricOpts.map(m=>`<option ${m===state.metric?'selected':''}>${m}</option>`).join('')}</select></label>
      <label>Target value<input id="gs-target" type="number" step="any" value="${state.target}"></label>
      <label>Solve for<select id="gs-solve">${keys.map(k=>`<option value="${k}" ${k===state.solve?'selected':''}>${esc(GS.LABELS[k]||k)}</option>`).join('')}</select></label>
      <div style="display:grid;align-content:end"><button type="button" id="gs-run">Solve</button></div>
    </div>
    <div class="controls" id="gs-params">${keys.map(k=>{ const v = state.params[k]; const [lo,hi] = GS.DEFAULT_BOUNDS[k]||[0,1]; const isInt = GS.INT_PARAMS.has(k); const step = isInt?1:(hi-lo>100?1:(hi-lo>2?0.5:0.005)); return `<label>${esc(GS.LABELS[k]||k)}<div class="row"><input data-k="${k}" class="pnum" type="number" step="any" value="${v}"></div><input data-k="${k}" class="prange" type="range" min="${lo}" max="${Math.min(hi, isInt?hi:Math.max(v*3, lo+1))}" step="${step}" value="${v}" aria-label="${esc(GS.LABELS[k]||k)} slider"></label>`; }).join('')}</div>
    <div id="gs-out"></div>`;
  $('#gs-thesis').onchange = e => { if(e.target.value) loadThesis(e.target.value); else { state.thesis=null; state.params=Object.assign({}, GS.MODELS[state.model]); renderGS(); } };
  $('#gs-model').onchange = e => { state.model = e.target.value; state.params = Object.assign({}, GS.MODELS[state.model]); state.solve = state.model==='deal'?'close_rate':'conversion'; state.metric = state.model==='deal'?'cum_net@3':'mrr@12'; state.thesis=null; renderGS(); };
  $('#gs-metric').onchange = e => { state.metric = e.target.value; solve(); };
  $('#gs-target').onchange = e => { state.target = Number(e.target.value); solve(); };
  $('#gs-solve').onchange = e => { state.solve = e.target.value; solve(); };
  gsHost.querySelectorAll('.pnum,.prange').forEach(inp => inp.addEventListener('input', e => { const k = e.target.dataset.k; const v = Number(e.target.value); if (isNaN(v)) return; state.params[k] = GS.INT_PARAMS.has(k)?Math.round(v):v; gsHost.querySelectorAll(`[data-k="${k}"]`).forEach(o => { if (o!==e.target) o.value = state.params[k]; }); solve(); }));
  $('#gs-run').onclick = solve;
  solve();
}
function solve(){
  const out = $('#gs-out');
  let res; try { res = GS.goalSeek(state.model, state.params, state.solve, state.metric, state.target); } catch(err){ out.innerHTML = `<div class="empty">${esc(err.message)}</div>`; return; }
  const base = GS.simulate(state.model, state.params);
  const solved = res.solution!=null ? GS.simulate(state.model, Object.assign({}, state.params, {[state.solve]: res.solution})) : null;
  const sens = GS.sensitivity(state.model, state.params, state.metric).slice(0,6);
  const sim = solved || base;
  const sum = sim.summary();
  const cur = state.params[state.solve];
  out.innerHTML = `
    <div class="result">
      <div class="stat"><div class="k">${esc(GS.LABELS[state.solve]||state.solve)} needed</div><div class="n">${res.solution==null?'n/a':num(res.solution, res.solution<1?3:(res.solution<100?1:0))}</div><div class="k">now ${num(cur, cur<1?3:1)} · ${res.feasible?esc(res.message):'not reachable'}</div></div>
      <div class="stat"><div class="k">${esc(state.metric)} at solution</div><div class="n">${state.metric.startsWith('customers')||state.metric==='payback'?num(res.achieved,1):(state.metric.startsWith('profit_per_hour')?usd(res.achieved)+'/h':usd(res.achieved))}</div><div class="k">target ${state.metric.startsWith('customers')||state.metric==='payback'?num(state.target,0):usd(state.target)}</div></div>
      <div class="stat"><div class="k">Cash needed (max drawdown)</div><div class="n">${usd(sum.max_drawdown)}</div><div class="k">payback month ${sum.payback_month ?? '>' + sim.rows.length}</div></div>
      <div class="stat"><div class="k">End of horizon</div><div class="n">${usd(sum.cum_net_end)}</div><div class="k">cumulative net · ${usd(sum.mrr_end)} monthly revenue in month ${sim.rows.length}</div></div>
      <div class="stat"><div class="k">Chance of zero sales over the horizon</div><div class="n">${pct(sum.p_zero_sales)}</div><div class="k">${num(sum.expected_sales_total,1)} sales expected · ${num(sum.founder_hours_total,0)} founder hours in total</div></div>
      <div class="stat"><div class="k">Profit per founder hour</div><div class="n">${usd(sum.profit_per_hour_end)}/h</div><div class="k">LTV ${usd(sum.ltv)}${sum.ltv_to_cac!=null?` · LTV/CAC ${num(sum.ltv_to_cac,1)}`:''}</div></div>
    </div>
    ${res.feasible===false?`<p class="note">${esc(res.message)}</p>`:''}
    <div class="grid">
      <div>${lineChart([{name:'current params', color:'var(--s2)', pts: base.rows.map(r=>[r.month, r.cumulative_net])}, ...(solved?[{name:'solved', color:'var(--s1)', pts: solved.rows.map(r=>[r.month, r.cumulative_net])}]:[])], 'Cumulative net cash by month')}</div>
      <div>${curveChart(res)}</div>
    </div>
    <div class="tablewrap"><table><thead><tr><th>Lever</th><th class="num">now</th><th class="num">−10% →</th><th class="num">+10% →</th><th class="num">swing</th></tr></thead><tbody>${sens.map(s=>`<tr><td>${esc(GS.LABELS[s.param]||s.param)}</td><td class="num">${num(s.base, s.base<1?3:1)}</td><td class="num">${usd(s.metric_down)}</td><td class="num">${usd(s.metric_up)}</td><td class="num">${usd(s.swing)}</td></tr>`).join('')}</tbody></table></div>
    <details><summary>Month-by-month table (${solved?'solved':'current'} parameters)</summary><div class="tablewrap"><table><thead><tr><th class="num">m</th><th class="num">leads</th><th class="num">new</th><th class="num">${state.model==='deal'?'deals':'customers'}</th><th class="num">revenue</th><th class="num">net</th><th class="num">cumulative</th><th class="num">hours</th></tr></thead><tbody>${sim.rows.map(r=>`<tr><td class="num">${r.month}</td><td class="num">${num(r.leads,1)}</td><td class="num">${num(r.new_customers,2)}</td><td class="num">${num(r.customers,1)}</td><td class="num">${usd(r.revenue)}</td><td class="num">${usd(r.net)}</td><td class="num">${usd(r.cumulative_net)}</td><td class="num">${num(r.cumulative_hours,0)}</td></tr>`).join('')}</tbody></table></div></details>`;
}
function lineChart(series, title){
  const w=460,h=200,pl=56,pr=10,pt=18,pb=26; const xs=series.flatMap(s=>s.pts.map(p=>p[0])), ys=series.flatMap(s=>s.pts.map(p=>p[1]));
  const xmin=Math.min(...xs), xmax=Math.max(...xs), ymin=Math.min(0,...ys), ymax=Math.max(0,...ys)||1;
  const X=x=>pl+(w-pl-pr)*(x-xmin)/Math.max(1,xmax-xmin), Y=y=>pt+(h-pt-pb)*(1-(y-ymin)/(ymax-ymin||1));
  const ticks=[ymin, ymin+(ymax-ymin)/2, ymax];
  let s=`<svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(title)}"><text x="${pl}" y="11" class="val">${esc(title)}</text>`;
  ticks.forEach(t=>{ s+=`<line class="grid-line" x1="${pl}" x2="${w-pr}" y1="${Y(t)}" y2="${Y(t)}"/><text class="val" x="${pl-6}" y="${Y(t)+4}" text-anchor="end">${esc(usd(t))}</text>`; });
  s+=`<line class="zero" x1="${pl}" x2="${w-pr}" y1="${Y(0)}" y2="${Y(0)}"/>`;
  [xmin, Math.round((xmin+xmax)/2), xmax].forEach(m=>{ s+=`<text class="val" x="${X(m)}" y="${h-8}" text-anchor="middle">m${m}</text>`; });
  series.forEach(sr=>{ s+=`<path d="${sr.pts.map((p,i)=>(i?'L':'M')+X(p[0]).toFixed(1)+','+Y(p[1]).toFixed(1)).join(' ')}" fill="none" stroke="${sr.color}" stroke-width="2"/>`; const last=sr.pts[sr.pts.length-1]; s+=`<circle cx="${X(last[0])}" cy="${Y(last[1])}" r="4" fill="${sr.color}" stroke="var(--surface)" stroke-width="2"/>`; });
  s+='</svg>';
  return s + `<div class="legend">${series.map(sr=>`<span><i style="background:${sr.color}"></i>${esc(sr.name)}</span>`).join('')}</div>`;
}
function curveChart(res){
  const pts = res.curve.filter(p=>isFinite(p.y)); if(!pts.length) return '';
  const w=460,h=200,pl=56,pr=10,pt=18,pb=26; const xmin=pts[0].x, xmax=pts[pts.length-1].x; const ys=pts.map(p=>p.y).concat([res.target]); const ymin=Math.min(...ys), ymax=Math.max(...ys)||1;
  const X=x=>pl+(w-pl-pr)*(x-xmin)/((xmax-xmin)||1), Y=y=>pt+(h-pt-pb)*(1-(y-ymin)/((ymax-ymin)||1));
  const fmtY = v => state.metric.startsWith('customers')||state.metric==='payback'?num(v,0):usd(v);
  let s=`<svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(state.metric)} as a function of ${esc(res.variable)}"><text x="${pl}" y="11" class="val">${esc(state.metric)} vs ${esc(GS.LABELS[res.variable]||res.variable)}</text>`;
  [ymin,(ymin+ymax)/2,ymax].forEach(t=>{ s+=`<line class="grid-line" x1="${pl}" x2="${w-pr}" y1="${Y(t)}" y2="${Y(t)}"/><text class="val" x="${pl-6}" y="${Y(t)+4}" text-anchor="end">${esc(fmtY(t))}</text>`; });
  s+=`<line x1="${pl}" x2="${w-pr}" y1="${Y(res.target)}" y2="${Y(res.target)}" stroke="var(--s3)" stroke-width="1.5" stroke-dasharray="4 3"/>`;
  s+=`<path d="${pts.map((p,i)=>(i?'L':'M')+X(p.x).toFixed(1)+','+Y(p.y).toFixed(1)).join(' ')}" fill="none" stroke="var(--s1)" stroke-width="2"/>`;
  if (res.solution!=null) s+=`<circle cx="${X(res.solution)}" cy="${Y(res.achieved)}" r="5" fill="var(--s1)" stroke="var(--surface)" stroke-width="2"/>`;
  [xmin,(xmin+xmax)/2,xmax].forEach(x=>{ s+=`<text class="val" x="${X(x)}" y="${h-8}" text-anchor="middle">${num(x, x<1?2:0)}</text>`; });
  s+='</svg>';
  return s + `<div class="legend"><span><i style="background:var(--s1)"></i>metric</span><span><i style="background:var(--s3)"></i>target</span></div>`;
}
renderGS();

// ---- lessons & playbook
(function(){
  const S = DATA.synthesis; const host = $('#lessons');
  if (!S.lessons.length && !S.playbook.length){ host.innerHTML = '<div class="empty">Synthesis appears after the thesis workflow runs.</div>'; return; }
  host.innerHTML = `<div class="grid">
    <section class="lens"><h3>Lessons grounded in this run</h3><ol>${S.lessons.map(l=>`<li><b>${esc(l.lesson)}</b><div class="note">${l.grounded_in.map(esc).join(' · ')}</div></li>`).join('')}</ol></section>
    <section class="lens"><h3>Playbook</h3><ol>${S.playbook.map(p=>`<li><b>${esc(p.step)}</b><div>${esc(p.why)}</div><div class="note">${esc(p.data_backing)}</div></li>`).join('')}</ol></section>
    ${S.quick_buck.length?`<section class="lens"><h3>Quick-buck shortlist</h3><div class="tablewrap"><table><thead><tr><th>Thesis</th><th class="num">Expected net, 90d</th><th class="num">Hours</th><th>Risk</th></tr></thead><tbody>${S.quick_buck.map(q=>{const t=DATA.theses.find(x=>x.id===q.thesis_id);return `<tr><td>${esc(t?t.title:q.thesis_id)}</td><td class="num">${usd(q.expected_net_90d_usd)}</td><td class="num">${num(q.hours_90d,0)}</td><td>${esc(q.risk)}</td></tr>`}).join('')}</tbody></table></div></section>`:''}
    ${S.rerun.length?`<section class="lens"><h3>Next loop</h3><ul>${S.rerun.map(r=>`<li>${esc(r)}</li>`).join('')}</ul></section>`:''}
  </div>`;
})();

// ---- critique
(function(){
  const C = DATA.critique; const host = $('#critique');
  if (!C){ host.innerHTML = '<div class="empty">Run the arc-loop-critic workflow to populate this section.</div>'; return; }
  const sev = s => s==='high' ? 'ko' : (s==='medium' ? 'wn' : '');
  host.innerHTML = `<div class="grid">
    <section class="lens"><h3>Weak spots</h3><ul>${C.missing_or_weak.map(m=>`<li><span class="pill ${sev(m.severity)}">${esc(m.severity)}</span> <b>${esc(m.what)}</b><div class="note">${esc(m.why_it_matters)}</div></li>`).join('')}</ul></section>
    <section class="lens"><h3>Unverified claims</h3><ul>${C.unverified_claims.map(u=>`<li><b>${esc(u.claim)}</b>${u.used_by?` <span class="note">(${esc(u.used_by)})</span>`:''}<div class="note">Verify: ${esc(u.how_to_verify)}</div></li>`).join('')}</ul></section>
    <section class="lens"><h3>Fills the critic proposed (since run)</h3><ul>${C.fills.map(f=>`<li><b>${esc(f.title)}</b> · ${f.budget_calls} metered call${f.budget_calls===1?'':'s'}<div class="note">${esc(f.value)}</div></li>`).join('')}</ul>${C.skip.length?`<p class="note"><b>Deliberately skipped:</b> ${C.skip.map(esc).join(' · ')}</p>`:''}</section>
  </div><details><summary>Coverage summary</summary><p class="note">${esc(C.coverage_summary)}</p></details>`;
})();

// ---- ops
(function(){
  const B = DATA.budget; const calls = (B.carbon_arc?.calls||[]);
  const unrec = B.carbon_arc?.unrecorded_tokens||0;
  const spent = calls.reduce((s,c)=>s+(c.price||0),0) + unrec; const waste = calls.filter(c=>c.price>0 && !c.useful).reduce((s,c)=>s+c.price,0) + unrec;
  $('#ops').innerHTML = `
    <section class="lens"><h3>Cost of this loop</h3><div class="result"><div class="stat"><div class="k">Carbon Arc daily MCP tokens used</div><div class="n">${num(spent,0)}</div><div class="k">of a 2,000/day allotment included in the subscription · ${calls.filter(c=>c.price>0).length} metered calls · ${num(waste,0)} lost to misroutes and timed-out narrative questions · cash spent $0</div></div><div class="stat"><div class="k">Tokens per call observed</div><div class="n">${num(B.carbon_arc?.observed_min_price_per_call,2)}</div><div class="k">for category calls on card spend, web, foot traffic, apps; 100 for a narrative question; 177 and 291 for job openings and the GPT Store catalog</div></div></div>
      <details><summary>Every billed call</summary><div class="tablewrap"><table><thead><tr><th>Tool</th><th>What</th><th class="num">tokens</th></tr></thead><tbody>${calls.map(c=>`<tr><td>${esc(c.tool)}</td><td>${esc(c.what)}</td><td class="num">${c.price?num(c.price,2):'–'}</td></tr>`).join('')}</tbody></table></div></details></section>
    <section class="lens"><h3>How to run the loop again</h3>
      <ol><li>In Claude Code, run the saved workflow <code>arc-loop-scouts</code> with <code>{"run_date": "YYYY-MM-DD"}</code>. Eleven scouts make at most 27 metered Carbon Arc calls against the plan's daily token allotment (never purchased tokens) and write raw tables to <code>arc-loop/ledger/raw/</code>.</li>
      <li>Save the scouts' result with <code>python3 arc-loop/engine/ledger_tools.py save-signals</code>, then run <code>arc-loop-theses</code> with the same <code>run_date</code>; it reads the ledger, generates, researches and adversarially reviews theses using only free web search and QuickBooks industry benchmarks.</li>
      <li>Run <code>python3 arc-loop/engine/ledger_tools.py goalseek YYYY-MM-DD</code> on the researched theses, then <code>python3 arc-loop/dashboard/build.py --run YYYY-MM-DD</code> to rebuild this page.</li>
      <li>Diff <code>ledger/runs/&lt;date&gt;/signals.json</code> against the previous run to see what accelerated.</li></ol>
      <p class="note">Rulebook: <code>arc-loop/prompts/scout_preamble.md</code>. The loop never uses dimension filters, never trusts the natural-language router for time series, and drops partial periods before computing growth.</p></section>`;
})();
})();
</script>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "index.html"))
    ap.add_argument("--external-data", action="store_true",
                    help="write the run data to data.json next to --out and have the page fetch it (used for the published page)")
    a = ap.parse_args()
    html, data = build(a.run, external=a.external_data)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write(html)
    print(f"wrote {a.out} ({len(html)//1024} KB)")
    if a.external_data:
        dp = os.path.join(os.path.dirname(os.path.abspath(a.out)), "data.json")
        with open(dp, "w") as fh:
            json.dump(data, fh, indent=1)
        print(f"wrote {dp} ({os.path.getsize(dp)//1024} KB)")


if __name__ == "__main__":
    main()
