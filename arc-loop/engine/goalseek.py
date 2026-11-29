"""
Goal-seek engine for the Arc Loop.

Two parametric business models and a solver that answers questions like
"what conversion rate do I need to hit $10k MRR by month 12?" or
"how many deals a month to clear $25k in 90 days?".

Pure standard library. Deterministic. Used by the loop (CLI / JSON in-out)
and mirrored in ../dashboard/goalseek.js (kept in sync by tests/fixture.json).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #

SUBSCRIPTION_DEFAULTS: Dict[str, float] = {
    # revenue side
    "price": 99.0,            # $ per customer per month
    "leads_per_month": 60.0,  # qualified leads in month 1 of selling
    "lead_growth": 0.05,      # monthly compounding growth in leads
    "conversion": 0.08,       # lead -> paying customer
    "churn": 0.04,            # monthly logo churn
    # cost side
    "cac": 120.0,             # $ spent per NEW customer (ads, outreach tooling)
    "gross_margin": 0.80,     # after COGS incl. AI inference / tooling
    "fixed_cost_month": 400.0,# $ per month regardless of customers
    # time
    "build_months": 2,        # months before first sale (no revenue, fixed cost only)
    "hours_per_month": 60.0,  # founder hours per month (counted in build months too)
    "upfront_cost": 0.0,      # one-time cost in month 1 (validation tests, set-up, legal)
    "horizon_months": 18,
}

DEAL_DEFAULTS: Dict[str, float] = {
    # one-off deals / arbitrage / services: no recurring revenue
    "deal_value": 2500.0,       # $ revenue per closed deal
    "cost_per_deal": 400.0,     # $ direct cost per closed deal (COGS, tools, subcontract)
    "prospects_per_month": 40.0,# outreach / sourced opportunities per month
    "prospect_growth": 0.0,     # monthly growth in prospects
    "close_rate": 0.10,         # prospects -> closed deals
    "hours_per_deal": 6.0,      # founder hours per closed deal (delivery)
    "hours_prospecting_month": 20.0,
    "hours_build_month": 0.0,   # founder hours per month before selling starts
    "fixed_cost_month": 150.0,
    "upfront_cost": 0.0,        # one-time cost in month 1 (validation tests, set-up, legal)
    "build_months": 0,
    "horizon_months": 6,
}

MODELS: Dict[str, Dict[str, float]] = {
    "subscription": SUBSCRIPTION_DEFAULTS,
    "deal": DEAL_DEFAULTS,
}

INT_PARAMS = {"build_months", "horizon_months"}


@dataclass
class Row:
    month: int
    leads: float
    new_customers: float
    customers: float
    revenue: float
    gross_profit: float
    acquisition_cost: float
    fixed_cost: float
    net: float
    cumulative_net: float
    hours: float
    cumulative_hours: float


@dataclass
class Simulation:
    model: str
    params: Dict[str, float]
    rows: List[Row] = field(default_factory=list)

    # ---- metrics ---------------------------------------------------------- #
    def row(self, month: int) -> Row:
        month = max(1, min(int(month), len(self.rows)))
        return self.rows[month - 1]

    def mrr(self, month: int) -> float:
        """Monthly revenue in `month` (for the deal model this is simply that month's revenue)."""
        return self.row(month).revenue

    def cumulative_net(self, month: int) -> float:
        return self.row(month).cumulative_net

    def cumulative_revenue(self, month: int) -> float:
        return sum(r.revenue for r in self.rows[:month])

    def customers(self, month: int) -> float:
        return self.row(month).customers

    def payback_month(self) -> Optional[int]:
        """First month where cumulative net cash turns >= 0 after having been negative."""
        seen_negative = False
        for r in self.rows:
            if r.cumulative_net < 0:
                seen_negative = True
            elif seen_negative:
                return r.month
        if not seen_negative and self.rows and self.rows[0].cumulative_net >= 0:
            return 1
        return None

    def max_drawdown(self) -> float:
        """Most negative cumulative cash position (how much money you need to survive)."""
        return min([0.0] + [r.cumulative_net for r in self.rows])

    def profit_per_hour(self, month: int) -> float:
        r = self.row(month)
        return r.cumulative_net / r.cumulative_hours if r.cumulative_hours > 0 else 0.0

    def expected_sales(self, month: Optional[int] = None) -> float:
        """Expected number of sales (new customers or closed deals) through `month`."""
        rows = self.rows if month is None else self.rows[:month]
        return sum(r.new_customers for r in rows)

    def p_zero_sales(self, month: Optional[int] = None) -> float:
        """Chance of no sale at all through `month`, treating sales as a Poisson count.
        The model's averages hide this: 1.4 expected sales still means a 25% chance of none."""
        return math.exp(-self.expected_sales(month))

    def ltv(self) -> float:
        p = self.params
        if self.model != "subscription":
            return p["deal_value"] - p["cost_per_deal"]
        churn = max(p["churn"], 1e-6)
        return p["price"] * p["gross_margin"] / churn

    def ltv_to_cac(self) -> float:
        p = self.params
        if self.model != "subscription":
            return float("inf")
        return self.ltv() / p["cac"] if p["cac"] > 0 else float("inf")

    def metric(self, name: str) -> float:
        """Resolve a metric spec: 'mrr@12', 'cum_net@18', 'customers@6', 'payback', 'drawdown', 'ltv_cac', 'profit_per_hour@6', 'cum_revenue@3', 'sales@6', 'p_zero_sales@6'."""
        if "@" in name:
            key, m = name.split("@", 1)
            m = int(m)
        else:
            key, m = name, len(self.rows)
        if key == "mrr":
            return self.mrr(m)
        if key in ("cum_net", "cash"):
            return self.cumulative_net(m)
        if key in ("cum_revenue", "revenue"):
            return self.cumulative_revenue(m)
        if key == "customers":
            return self.customers(m)
        if key == "profit_per_hour":
            return self.profit_per_hour(m)
        if key == "payback":
            pb = self.payback_month()
            return float(pb) if pb is not None else float(len(self.rows) + 1)
        if key == "drawdown":
            return self.max_drawdown()
        if key == "ltv_cac":
            return self.ltv_to_cac()
        if key == "sales":
            return self.expected_sales(m)
        if key == "p_zero_sales":
            return self.p_zero_sales(m)
        raise ValueError(f"unknown metric {name!r}")

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "params": self.params,
            "rows": [r.__dict__ for r in self.rows],
            "summary": {
                "mrr_end": self.mrr(len(self.rows)),
                "cum_net_end": self.cumulative_net(len(self.rows)),
                "cum_revenue_end": self.cumulative_revenue(len(self.rows)),
                "payback_month": self.payback_month(),
                "max_drawdown": self.max_drawdown(),
                "ltv": self.ltv(),
                "ltv_to_cac": None if math.isinf(self.ltv_to_cac()) else self.ltv_to_cac(),
                "profit_per_hour_end": self.profit_per_hour(len(self.rows)),
                "expected_sales_total": self.expected_sales(),
                "p_zero_sales": self.p_zero_sales(),
                "founder_hours_total": self.rows[-1].cumulative_hours if self.rows else 0.0,
            },
        }


def _coerce(model: str, params: Dict[str, float]) -> Dict[str, float]:
    base = dict(MODELS[model])
    for k, v in params.items():
        if k not in base:
            raise KeyError(f"unknown parameter {k!r} for model {model!r}; known: {sorted(base)}")
        base[k] = float(v)
    for k in INT_PARAMS:
        base[k] = int(round(base[k]))
    return base


def simulate(model: str, params: Dict[str, float]) -> Simulation:
    """Month-by-month simulation. Month 1 is the first month of the venture."""
    p = _coerce(model, params)
    sim = Simulation(model=model, params=p)
    cum_net = 0.0
    cum_hours = 0.0
    customers = 0.0
    for m in range(1, p["horizon_months"] + 1):
        selling = m > p["build_months"]
        k = m - p["build_months"] - 1  # 0-based selling month index
        if model == "subscription":
            leads = p["leads_per_month"] * ((1 + p["lead_growth"]) ** k) if selling else 0.0
            new = leads * p["conversion"]
            churned = customers * p["churn"]
            customers = max(0.0, customers - churned + new)
            revenue = customers * p["price"]
            gross = revenue * p["gross_margin"]
            acq = new * p["cac"]
            hours = p["hours_per_month"]
        else:  # deal
            leads = p["prospects_per_month"] * ((1 + p["prospect_growth"]) ** k) if selling else 0.0
            new = leads * p["close_rate"]
            customers = new  # deals closed this month
            revenue = new * p["deal_value"]
            gross = revenue - new * p["cost_per_deal"]
            acq = 0.0
            hours = (p["hours_prospecting_month"] if selling else p["hours_build_month"]) + new * p["hours_per_deal"]
        fixed = p["fixed_cost_month"] + (p["upfront_cost"] if m == 1 else 0.0)
        net = gross - acq - fixed
        cum_net += net
        cum_hours += hours
        sim.rows.append(Row(m, leads, new, customers, revenue, gross, acq, fixed, net, cum_net, hours, cum_hours))
    return sim


# --------------------------------------------------------------------------- #
# Solver
# --------------------------------------------------------------------------- #

# Sensible search ranges per parameter (lo, hi). Used when the caller gives none.
DEFAULT_BOUNDS: Dict[str, tuple] = {
    "price": (1.0, 5000.0),
    "leads_per_month": (0.0, 5000.0),
    "lead_growth": (-0.5, 1.0),
    "conversion": (0.0, 1.0),
    "churn": (0.0, 1.0),
    "cac": (0.0, 5000.0),
    "gross_margin": (0.0, 1.0),
    "fixed_cost_month": (0.0, 50000.0),
    "build_months": (0, 12),
    "hours_per_month": (1.0, 400.0),
    "horizon_months": (1, 60),
    "deal_value": (1.0, 200000.0),
    "cost_per_deal": (0.0, 100000.0),
    "prospects_per_month": (0.0, 5000.0),
    "prospect_growth": (-0.5, 1.0),
    "close_rate": (0.0, 1.0),
    "hours_per_deal": (0.0, 200.0),
    "hours_prospecting_month": (0.0, 400.0),
    "hours_build_month": (0.0, 400.0),
    "upfront_cost": (0.0, 100000.0),
}


@dataclass
class GoalSeekResult:
    model: str
    variable: str
    metric: str
    target: float
    solution: Optional[float]
    achieved: Optional[float]
    feasible: bool
    iterations: int
    bracket: Optional[tuple]
    message: str
    curve: List[dict]       # (variable value, metric value) samples for plotting
    simulation: Optional[dict]

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d["bracket"] = list(self.bracket) if self.bracket else None
        return d


def goal_seek(
    model: str,
    params: Dict[str, float],
    variable: str,
    metric: str,
    target: float,
    lo: Optional[float] = None,
    hi: Optional[float] = None,
    tol: float = 1e-7,
    max_iter: int = 200,
    grid: int = 48,
) -> GoalSeekResult:
    """
    Find the value of `variable` such that metric(simulate(params with variable=x)) == target.

    Strategy: evaluate on a grid over [lo, hi], pick the sign-change bracket nearest the
    current parameter value, then bisect. Works for non-monotone metrics (e.g. 'payback').
    Integer parameters are solved on the integer grid.

    `tol` is relative to the target: converged when |metric - target| <= tol * max(1, |target|),
    or when the bracket collapses to floating-point width.
    """
    tol_metric = tol * max(1.0, abs(target))
    base = _coerce(model, params)
    if variable not in base:
        raise KeyError(f"unknown variable {variable!r}")
    b_lo, b_hi = DEFAULT_BOUNDS.get(variable, (0.0, 1.0))
    lo = b_lo if lo is None else lo
    hi = b_hi if hi is None else hi
    is_int = variable in INT_PARAMS

    def f(x: float) -> float:
        q = dict(base)
        q[variable] = int(round(x)) if is_int else x
        return simulate(model, q).metric(metric) - target

    # ---- grid scan -------------------------------------------------------- #
    if is_int:
        xs = list(range(int(lo), int(hi) + 1))
    else:
        xs = [lo + (hi - lo) * i / grid for i in range(grid + 1)]
    ys = [f(x) for x in xs]
    curve = [{"x": x, "y": y + target} for x, y in zip(xs, ys)]
    iterations = len(xs)

    # exact hit on grid
    for x, y in zip(xs, ys):
        if abs(y) <= tol_metric:
            sim = simulate(model, {**base, variable: x})
            return GoalSeekResult(model, variable, metric, target, x, y + target, True, iterations,
                                  (x, x), "exact grid hit", curve, sim.to_dict())

    # brackets with sign change; prefer the one nearest the current value
    current = base[variable]
    brackets = [(xs[i], xs[i + 1]) for i in range(len(xs) - 1) if ys[i] * ys[i + 1] < 0]
    if not brackets:
        # No crossing: report nearest point and say so
        j = min(range(len(ys)), key=lambda i: abs(ys[i]))
        direction = "below" if ys[j] < 0 else "above"
        sim = simulate(model, {**base, variable: xs[j]})
        return GoalSeekResult(
            model, variable, metric, target, None, ys[j] + target, False, iterations, None,
            f"target not reachable by varying {variable} in [{lo}, {hi}]; best is {ys[j] + target:.4g} "
            f"({direction} target) at {variable}={xs[j]:.4g}",
            curve, sim.to_dict())
    a, b = min(brackets, key=lambda br: abs((br[0] + br[1]) / 2 - current))

    if is_int:
        # choose the integer on the side that satisfies the target direction
        fa, fb = f(a), f(b)
        x = a if abs(fa) <= abs(fb) else b
        sim = simulate(model, {**base, variable: x})
        return GoalSeekResult(model, variable, metric, target, x, f(x) + target, True, iterations + 2,
                              (a, b), "integer bracket", curve, sim.to_dict())

    # ---- bisection -------------------------------------------------------- #
    fa = f(a)
    for _ in range(max_iter):
        iterations += 1
        mid = (a + b) / 2
        fm = f(mid)
        if abs(fm) <= tol_metric or (b - a) <= 1e-13 * max(1.0, abs(hi - lo)):
            sim = simulate(model, {**base, variable: mid})
            return GoalSeekResult(model, variable, metric, target, mid, fm + target, True, iterations,
                                  (a, b), "converged", curve, sim.to_dict())
        if fa * fm < 0:
            b = mid
        else:
            a, fa = mid, fm
    mid = (a + b) / 2
    sim = simulate(model, {**base, variable: mid})
    return GoalSeekResult(model, variable, metric, target, mid, f(mid) + target, True, iterations,
                          (a, b), "max iterations", curve, sim.to_dict())


def sensitivity(model: str, params: Dict[str, float], metric: str, bump: float = 0.10) -> List[dict]:
    """Which lever moves the metric most? +/- bump (10%) on each parameter."""
    base = _coerce(model, params)
    base_val = simulate(model, base).metric(metric)
    out = []
    for k, v in base.items():
        if k in INT_PARAMS:
            continue
        up = dict(base); up[k] = v * (1 + bump)
        dn = dict(base); dn[k] = v * (1 - bump)
        mu = simulate(model, up).metric(metric)
        md = simulate(model, dn).metric(metric)
        out.append({"param": k, "base": v, "metric_base": base_val, "metric_up": mu, "metric_down": md,
                    "swing": abs(mu - md)})
    out.sort(key=lambda d: -d["swing"])
    return out


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _parse_sets(items: List[str]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for it in items or []:
        k, v = it.split("=", 1)
        out[k.strip()] = float(v)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Arc Loop goal-seek engine")
    ap.add_argument("--model", choices=sorted(MODELS), default="subscription")
    ap.add_argument("--set", action="append", default=[], metavar="PARAM=VALUE")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("simulate", help="print month-by-month simulation")
    s.add_argument("--json", action="store_true")

    g = sub.add_parser("solve", help="goal-seek one parameter")
    g.add_argument("--solve", required=True, help="parameter to vary, e.g. conversion")
    g.add_argument("--target", required=True, help="METRIC=VALUE e.g. mrr@12=10000, cum_net@6=25000, payback=6")
    g.add_argument("--lo", type=float)
    g.add_argument("--hi", type=float)
    g.add_argument("--json", action="store_true")

    sv = sub.add_parser("sensitivity", help="rank levers by effect on a metric")
    sv.add_argument("--metric", required=True)
    sv.add_argument("--json", action="store_true")

    b = sub.add_parser("batch", help="run a JSON list of {model, params, solve, metric, target} jobs from stdin")

    a = ap.parse_args(argv)
    params = _parse_sets(a.set)

    if a.cmd == "simulate":
        sim = simulate(a.model, params)
        if a.json:
            print(json.dumps(sim.to_dict(), indent=2))
        else:
            print(f"{'m':>3} {'leads':>8} {'new':>7} {'cust':>8} {'rev':>10} {'net':>10} {'cum':>11} {'hrs':>6}")
            for r in sim.rows:
                print(f"{r.month:>3} {r.leads:>8.1f} {r.new_customers:>7.2f} {r.customers:>8.1f} "
                      f"{r.revenue:>10.0f} {r.net:>10.0f} {r.cumulative_net:>11.0f} {r.cumulative_hours:>6.0f}")
            print(json.dumps(sim.to_dict()["summary"], indent=2))
        return 0

    if a.cmd == "solve":
        metric, val = a.target.split("=", 1)
        res = goal_seek(a.model, params, a.solve, metric, float(val), a.lo, a.hi)
        if a.json:
            print(json.dumps(res.to_dict(), indent=2))
        else:
            print(f"{res.message}")
            if res.solution is not None:
                print(f"{res.variable} = {res.solution:.6g}  ->  {res.metric} = {res.achieved:.4g} (target {res.target:g})")
            print(f"iterations={res.iterations} feasible={res.feasible}")
        return 0 if res.feasible else 2

    if a.cmd == "sensitivity":
        rows = sensitivity(a.model, params, a.metric)
        if a.json:
            print(json.dumps(rows, indent=2))
        else:
            for r in rows:
                print(f"{r['param']:<24} swing={r['swing']:>12.2f}  (-10%: {r['metric_down']:.1f}, +10%: {r['metric_up']:.1f})")
        return 0

    if a.cmd == "batch":
        jobs = json.load(sys.stdin)
        out = []
        for j in jobs:
            res = goal_seek(j.get("model", "subscription"), j.get("params", {}), j["solve"], j["metric"],
                            float(j["target"]), j.get("lo"), j.get("hi"))
            d = res.to_dict()
            d.pop("curve", None)
            d["simulation"] = d["simulation"]["summary"] if d.get("simulation") else None
            d["id"] = j.get("id")
            out.append(d)
        print(json.dumps(out, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
