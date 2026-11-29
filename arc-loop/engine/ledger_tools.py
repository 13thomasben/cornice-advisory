"""
Ledger plumbing for the Arc Loop.

    python3 ledger_tools.py save-signals <run_date> <workflow_result.json>   # -> ledger/runs/<date>/signals.json (+ compact signals for round 2)
    python3 ledger_tools.py save-theses  <run_date> <workflow_result.json>   # -> ledger/runs/<date>/theses.json
    python3 ledger_tools.py save-revisions <run_date> <workflow_result.json> # merge revised theses + re-reviews + synthesis into theses.json
    python3 ledger_tools.py goalseek     <run_date>                          # goal-seek every researched thesis (revised draft if present) -> goalseek.json
    python3 ledger_tools.py diff         <run_a> <run_b>                     # which signals appeared / flipped / accelerated between runs
    python3 ledger_tools.py signals      <run_date> <text> [<text> ...]      # look up signals whose lens/entity/metric contains any of the texts
    python3 ledger_tools.py thesis       <run_date> <thesis_id>              # one thesis with its research and review verdicts
Stdlib only.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import goalseek as gs  # noqa: E402


def _unwrap(obj: dict, key: str) -> dict:
    """Workflow output files wrap the script's return value under "result"; accept either shape."""
    if key not in obj and isinstance(obj.get("result"), dict) and key in obj["result"]:
        return obj["result"]
    return obj


def runs_dir(run: str) -> str:
    d = os.path.join(ROOT, "ledger", "runs", run)
    os.makedirs(d, exist_ok=True)
    return d


def save_signals(run: str, src: str) -> None:
    with open(src) as fh:
        res = _unwrap(json.load(fh), "scouts")
    out = os.path.join(runs_dir(run), "signals.json")
    with open(out, "w") as fh:
        json.dump(res, fh, indent=2)
    compact = []
    for s in res.get("scouts", []):
        for sig in s.get("signals", []):
            sig = dict(sig); sig["lens"] = s.get("lens")
            compact.append({k: sig.get(k) for k in ("lens", "entity", "entity_type", "metric", "direction", "magnitude",
                                                    "magnitude_kind", "period", "baseline_period", "evidence",
                                                    "why_it_matters", "confidence")})
    with open(os.path.join(runs_dir(run), "signals_compact.json"), "w") as fh:
        json.dump(compact, fh)
    heads = [{"lens": s["lens"], "headline": s.get("headline")} for s in res.get("scouts", [])]
    with open(os.path.join(runs_dir(run), "headlines.json"), "w") as fh:
        json.dump(heads, fh, indent=2)
    print(f"saved {len(compact)} signals from {len(res.get('scouts', []))} scouts; spend ${res.get('total_spend_usd', 0):.2f}; failed: {res.get('failed_lenses')}")


def save_theses(run: str, src: str) -> None:
    with open(src) as fh:
        res = _unwrap(json.load(fh), "results")
    out = os.path.join(runs_dir(run), "theses.json")
    with open(out, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"saved {len(res.get('results', []))} researched theses; survivors: {res.get('survivors')}")


def save_revisions(run: str, src: str) -> None:
    """Merge the arc-loop-revise workflow result into theses.json (first drafts and their verdicts are kept)."""
    with open(src) as fh:
        res = _unwrap(json.load(fh), "revisions")
    path = os.path.join(runs_dir(run), "theses.json")
    with open(path) as fh:
        th = json.load(fh)
    by = {x["thesis"]["id"]: x for x in th.get("results", [])}
    n = 0
    for o in res.get("revisions", []):
        x = by.get(o.get("id"))
        if not x or not o.get("revised"):
            continue
        review = o.get("review") or {}
        x["revised"] = {"round": o.get("round"), "thesis": o["revised"], "verdicts": review.get("verdicts", []),
                        "goalseek_check": review.get("goalseek_check"), "refutations": o.get("refutations"),
                        "review_complete": o.get("review_complete"), "survives": bool(o.get("survives"))}
        n += 1
    if res.get("synthesis"):
        th["synthesis"] = res["synthesis"]
    th["revised_survivors"] = [x["thesis"]["id"] for x in th.get("results", []) if (x.get("revised") or {}).get("survives")]
    with open(path, "w") as fh:
        json.dump(th, fh, indent=2)
    print(f"merged {n} revisions; survivors after re-review: {th['revised_survivors']}; synthesis: {bool(th.get('synthesis'))}")


def run_goalseek(run: str) -> None:
    with open(os.path.join(runs_dir(run), "theses.json")) as fh:
        th = json.load(fh)
    out = []
    for x in th.get("results", []):
        rv = x.get("revised")
        t = rv["thesis"] if rv else x["thesis"]
        params = t["params"] if rv else ((x.get("research") or {}).get("adjusted_params") or t["params"])
        model = t["model"]
        # keep only known keys, drop junk the agents may have added
        params = {k: v for k, v in params.items() if k in gs.MODELS[model]}
        goal = t["primary_goal"]
        solve = goal["solve_for"] if goal["solve_for"] in gs.MODELS[model] else ("close_rate" if model == "deal" else "conversion")
        try:
            r = gs.goal_seek(model, params, solve, goal["metric"], float(goal["target"]))
            d = r.to_dict()
            d.pop("curve", None)
            d["simulation"] = d["simulation"]["summary"] if d.get("simulation") else None
            d["params_used"] = params
            d["current_value"] = gs._coerce(model, params)[solve]
            base_sim = gs.simulate(model, params)
            d["at_current_params"] = {"metric_value": base_sim.metric(goal["metric"]), **base_sim.to_dict()["summary"]}
            goal_month = int(goal["metric"].split("@")[1]) if "@" in goal["metric"] else len(base_sim.rows)
            d["goal_month"] = goal_month
            d["expected_sales_by_goal_month"] = base_sim.expected_sales(goal_month)
            d["p_zero_sales_by_goal_month"] = base_sim.p_zero_sales(goal_month)
            selling = [r for r in base_sim.rows if r.month > base_sim.params["build_months"]] or base_sim.rows
            d["founder_hours_per_month_at_current"] = sum(r.hours for r in selling) / len(selling)
            d["sensitivity_top3"] = [s["param"] for s in gs.sensitivity(model, params, goal["metric"])[:3]]
        except Exception as e:  # noqa: BLE001
            d = {"model": model, "variable": solve, "metric": goal["metric"], "target": goal["target"], "feasible": False,
                 "solution": None, "achieved": None, "message": f"error: {e}", "params_used": params}
        d["id"] = x["thesis"]["id"]
        d["title"] = t["title"]
        d["draft"] = "revised" if rv else "first"
        out.append(d)
    with open(os.path.join(runs_dir(run), "goalseek.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    feas = sum(1 for d in out if d.get("feasible"))
    print(f"goal-seek: {feas}/{len(out)} theses reach their target by moving '{'/'.join(sorted(set(d['variable'] for d in out)))}'")
    for d in out:
        sol = d.get("solution")
        print(f" - {d['id']:<24} {d['metric']:<14} target {d['target']:>10,.0f}  {d['variable']} -> {sol if sol is None else round(sol, 4)}  {d.get('message')}")


def diff(run_a: str, run_b: str) -> None:
    def load(run):
        with open(os.path.join(ROOT, "ledger", "runs", run, "signals_compact.json")) as fh:
            return {(s["lens"], s["entity"], s["metric"]): s for s in json.load(fh)}
    a, b = load(run_a), load(run_b)
    new = [b[k] for k in b if k not in a]
    gone = [a[k] for k in a if k not in b]
    changed = []
    for k in a.keys() & b.keys():
        ma, mb = a[k].get("magnitude"), b[k].get("magnitude")
        if a[k].get("direction") != b[k].get("direction") or (isinstance(ma, (int, float)) and isinstance(mb, (int, float)) and abs(mb - ma) >= 0.03):
            changed.append((a[k], b[k]))
    print(json.dumps({"new": new, "gone": gone, "changed": [{"before": x, "after": y} for x, y in changed]}, indent=2))


def show_thesis(run: str, thesis_id: str) -> None:
    """Print one researched thesis with its research findings and review verdicts (for reviser and reviewer agents)."""
    with open(os.path.join(ROOT, "ledger", "runs", run, "theses.json")) as fh:
        th = json.load(fh)
    for x in th.get("results", []):
        if x["thesis"]["id"] == thesis_id:
            r = x.get("research") or {}
            out = {"thesis": x["thesis"],
                   "research": {k: r.get(k) for k in ("competitors", "demand_evidence", "industry_benchmark", "adjusted_params",
                                                      "param_rationale", "red_flags", "green_flags", "sources_used")},
                   "verdicts": [{k: v.get(k) for k in ("lens", "refuted", "confidence", "reasoning", "strongest_counterargument", "fix_if_any")}
                                for v in x.get("verdicts", [])]}
            if x.get("revised"):
                out["revised"] = x["revised"]
            print(json.dumps(out, indent=1))
            return
    print(f"no thesis {thesis_id!r} in run {run}", file=sys.stderr)
    sys.exit(1)


def find_signals(run: str, needles) -> None:
    with open(os.path.join(ROOT, "ledger", "runs", run, "signals_compact.json")) as fh:
        sigs = json.load(fh)
    needles = [n.lower() for n in needles]
    hits = [s for s in sigs if any(n in " ".join(str(s.get(k) or "") for k in ("lens", "entity", "metric")).lower() for n in needles)]
    for s in hits:
        print(json.dumps(s))
    print(f"# {len(hits)} of {len(sigs)} signals matched {needles}", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "save-signals":
        save_signals(sys.argv[2], sys.argv[3])
    elif cmd == "save-theses":
        save_theses(sys.argv[2], sys.argv[3])
    elif cmd == "goalseek":
        run_goalseek(sys.argv[2])
    elif cmd == "save-revisions":
        save_revisions(sys.argv[2], sys.argv[3])
    elif cmd == "diff":
        diff(sys.argv[2], sys.argv[3])
    elif cmd == "signals":
        find_signals(sys.argv[2], sys.argv[3:])
    elif cmd == "thesis":
        show_thesis(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(1)
