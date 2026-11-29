// JS port of ../engine/goalseek.py — kept numerically identical (see goalseek.test.mjs).
// Works in the browser (window.ArcGoalSeek) and in Node (ESM import or require).
(function (root, factory) {
  root = root || (typeof globalThis !== "undefined" ? globalThis : {});
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ArcGoalSeek = factory();
})(typeof self !== "undefined" ? self : (typeof globalThis !== "undefined" ? globalThis : undefined), function () {
  const SUBSCRIPTION_DEFAULTS = {
    price: 99.0, leads_per_month: 60.0, lead_growth: 0.05, conversion: 0.08, churn: 0.04,
    cac: 120.0, gross_margin: 0.8, fixed_cost_month: 400.0, build_months: 2, hours_per_month: 60.0,
    upfront_cost: 0.0, horizon_months: 18,
  };
  const DEAL_DEFAULTS = {
    deal_value: 2500.0, cost_per_deal: 400.0, prospects_per_month: 40.0, prospect_growth: 0.0,
    close_rate: 0.1, hours_per_deal: 6.0, hours_prospecting_month: 20.0, hours_build_month: 0.0, fixed_cost_month: 150.0,
    upfront_cost: 0.0, build_months: 0, horizon_months: 6,
  };
  const MODELS = { subscription: SUBSCRIPTION_DEFAULTS, deal: DEAL_DEFAULTS };
  const INT_PARAMS = new Set(["build_months", "horizon_months"]);
  const DEFAULT_BOUNDS = {
    price: [1, 5000], leads_per_month: [0, 5000], lead_growth: [-0.5, 1], conversion: [0, 1], churn: [0, 1],
    cac: [0, 5000], gross_margin: [0, 1], fixed_cost_month: [0, 50000], build_months: [0, 12],
    hours_per_month: [1, 400], horizon_months: [1, 60], deal_value: [1, 200000], cost_per_deal: [0, 100000],
    prospects_per_month: [0, 5000], prospect_growth: [-0.5, 1], close_rate: [0, 1], hours_per_deal: [0, 200],
    hours_prospecting_month: [0, 400], hours_build_month: [0, 400], upfront_cost: [0, 100000],
  };
  const LABELS = {
    price: "Price / customer / month ($)", leads_per_month: "Qualified leads / month", lead_growth: "Lead growth / month",
    conversion: "Lead → customer conversion", churn: "Monthly churn", cac: "Cost per new customer ($)",
    gross_margin: "Gross margin", fixed_cost_month: "Fixed cost / month ($)", build_months: "Build months before selling",
    hours_per_month: "Founder hours / month", horizon_months: "Horizon (months)", deal_value: "Revenue per deal ($)",
    cost_per_deal: "Direct cost per deal ($)", prospects_per_month: "Prospects / month", prospect_growth: "Prospect growth / month",
    close_rate: "Close rate", hours_per_deal: "Hours per deal", hours_prospecting_month: "Prospecting hours / month",
    hours_build_month: "Founder hours / month while building", upfront_cost: "One-time cost in month 1 ($)",
  };

  function coerce(model, params) {
    const base = Object.assign({}, MODELS[model]);
    for (const k of Object.keys(params || {})) {
      if (!(k in base)) throw new Error(`unknown parameter ${k} for model ${model}`);
      base[k] = Number(params[k]);
    }
    for (const k of INT_PARAMS) base[k] = Math.round(base[k]);
    return base;
  }

  function simulate(model, params) {
    const p = coerce(model, params);
    const rows = [];
    let cumNet = 0, cumHours = 0, customers = 0;
    for (let m = 1; m <= p.horizon_months; m++) {
      const selling = m > p.build_months;
      const k = m - p.build_months - 1;
      let leads, nu, revenue, gross, acq, hours;
      if (model === "subscription") {
        leads = selling ? p.leads_per_month * Math.pow(1 + p.lead_growth, k) : 0;
        nu = leads * p.conversion;
        const churned = customers * p.churn;
        customers = Math.max(0, customers - churned + nu);
        revenue = customers * p.price;
        gross = revenue * p.gross_margin;
        acq = nu * p.cac;
        hours = p.hours_per_month;
      } else {
        leads = selling ? p.prospects_per_month * Math.pow(1 + p.prospect_growth, k) : 0;
        nu = leads * p.close_rate;
        customers = nu;
        revenue = nu * p.deal_value;
        gross = revenue - nu * p.cost_per_deal;
        acq = 0;
        hours = (selling ? p.hours_prospecting_month : p.hours_build_month) + nu * p.hours_per_deal;
      }
      const fixed = p.fixed_cost_month + (m === 1 ? p.upfront_cost : 0);
      const net = gross - acq - fixed;
      cumNet += net; cumHours += hours;
      rows.push({ month: m, leads, new_customers: nu, customers, revenue, gross_profit: gross, acquisition_cost: acq,
        fixed_cost: fixed, net, cumulative_net: cumNet, hours, cumulative_hours: cumHours });
    }
    return new Simulation(model, p, rows);
  }

  class Simulation {
    constructor(model, params, rows) { this.model = model; this.params = params; this.rows = rows; }
    row(m) { m = Math.max(1, Math.min(Math.trunc(m), this.rows.length)); return this.rows[m - 1]; }
    mrr(m) { return this.row(m).revenue; }
    cumulativeNet(m) { return this.row(m).cumulative_net; }
    cumulativeRevenue(m) { let s = 0; for (let i = 0; i < m && i < this.rows.length; i++) s += this.rows[i].revenue; return s; }
    customers(m) { return this.row(m).customers; }
    paybackMonth() {
      let seenNeg = false;
      for (const r of this.rows) { if (r.cumulative_net < 0) seenNeg = true; else if (seenNeg) return r.month; }
      if (!seenNeg && this.rows.length && this.rows[0].cumulative_net >= 0) return 1;
      return null;
    }
    maxDrawdown() { return Math.min(0, ...this.rows.map(r => r.cumulative_net)); }
    profitPerHour(m) { const r = this.row(m); return r.cumulative_hours > 0 ? r.cumulative_net / r.cumulative_hours : 0; }
    expectedSales(m) { let s = 0; const n = m == null ? this.rows.length : Math.min(m, this.rows.length); for (let i = 0; i < n; i++) s += this.rows[i].new_customers; return s; }
    pZeroSales(m) { return Math.exp(-this.expectedSales(m)); }
    ltv() {
      const p = this.params;
      if (this.model !== "subscription") return p.deal_value - p.cost_per_deal;
      return p.price * p.gross_margin / Math.max(p.churn, 1e-6);
    }
    ltvToCac() { const p = this.params; if (this.model !== "subscription") return Infinity; return p.cac > 0 ? this.ltv() / p.cac : Infinity; }
    metric(name) {
      let key, m;
      if (name.includes("@")) { [key, m] = name.split("@"); m = parseInt(m, 10); } else { key = name; m = this.rows.length; }
      switch (key) {
        case "mrr": return this.mrr(m);
        case "cum_net": case "cash": return this.cumulativeNet(m);
        case "cum_revenue": case "revenue": return this.cumulativeRevenue(m);
        case "customers": return this.customers(m);
        case "profit_per_hour": return this.profitPerHour(m);
        case "payback": { const pb = this.paybackMonth(); return pb === null ? this.rows.length + 1 : pb; }
        case "drawdown": return this.maxDrawdown();
        case "ltv_cac": return this.ltvToCac();
        case "sales": return this.expectedSales(m);
        case "p_zero_sales": return this.pZeroSales(m);
        default: throw new Error(`unknown metric ${name}`);
      }
    }
    summary() {
      const n = this.rows.length;
      return { mrr_end: this.mrr(n), cum_net_end: this.cumulativeNet(n), cum_revenue_end: this.cumulativeRevenue(n),
        payback_month: this.paybackMonth(), max_drawdown: this.maxDrawdown(), ltv: this.ltv(),
        ltv_to_cac: isFinite(this.ltvToCac()) ? this.ltvToCac() : null, profit_per_hour_end: this.profitPerHour(n),
        expected_sales_total: this.expectedSales(), p_zero_sales: this.pZeroSales(), founder_hours_total: n ? this.rows[n - 1].cumulative_hours : 0 };
    }
  }

  function goalSeek(model, params, variable, metric, target, lo, hi, tol = 1e-7, maxIter = 200, grid = 48) {
    const base = coerce(model, params);
    if (!(variable in base)) throw new Error(`unknown variable ${variable}`);
    const [bLo, bHi] = DEFAULT_BOUNDS[variable] || [0, 1];
    lo = lo == null ? bLo : lo; hi = hi == null ? bHi : hi;
    const isInt = INT_PARAMS.has(variable);
    const tolMetric = tol * Math.max(1, Math.abs(target));
    const f = x => { const q = Object.assign({}, base); q[variable] = isInt ? Math.round(x) : x; return simulate(model, q).metric(metric) - target; };
    let xs;
    if (isInt) { xs = []; for (let x = Math.trunc(lo); x <= Math.trunc(hi); x++) xs.push(x); }
    else { xs = []; for (let i = 0; i <= grid; i++) xs.push(lo + (hi - lo) * i / grid); }
    const ys = xs.map(f);
    const curve = xs.map((x, i) => ({ x, y: ys[i] + target }));
    let iterations = xs.length;
    const done = (solution, achieved, feasible, bracket, message) => ({ model, variable, metric, target, solution, achieved, feasible,
      iterations, bracket, message, curve, simulation: solution == null ? null : simulate(model, Object.assign({}, base, { [variable]: solution })).summary() });
    for (let i = 0; i < xs.length; i++) if (Math.abs(ys[i]) <= tolMetric) return done(xs[i], ys[i] + target, true, [xs[i], xs[i]], "exact grid hit");
    const current = base[variable];
    const brackets = [];
    for (let i = 0; i < xs.length - 1; i++) if (ys[i] * ys[i + 1] < 0) brackets.push([xs[i], xs[i + 1]]);
    if (!brackets.length) {
      let j = 0; for (let i = 1; i < ys.length; i++) if (Math.abs(ys[i]) < Math.abs(ys[j])) j = i;
      const direction = ys[j] < 0 ? "below" : "above";
      const r = done(null, ys[j] + target, false, null,
        `target not reachable by varying ${variable} in [${lo}, ${hi}]; best is ${(ys[j] + target).toPrecision(4)} (${direction} target) at ${variable}=${xs[j].toPrecision(4)}`);
      r.simulation = simulate(model, Object.assign({}, base, { [variable]: xs[j] })).summary();
      return r;
    }
    let [a, b] = brackets.reduce((best, br) => Math.abs((br[0] + br[1]) / 2 - current) < Math.abs((best[0] + best[1]) / 2 - current) ? br : best);
    if (isInt) {
      const fa = f(a), fb = f(b); const x = Math.abs(fa) <= Math.abs(fb) ? a : b; iterations += 2;
      return done(x, f(x) + target, true, [a, b], "integer bracket");
    }
    let fa = f(a);
    for (let it = 0; it < maxIter; it++) {
      iterations++;
      const mid = (a + b) / 2, fm = f(mid);
      if (Math.abs(fm) <= tolMetric || (b - a) <= 1e-13 * Math.max(1, Math.abs(hi - lo))) return done(mid, fm + target, true, [a, b], "converged");
      if (fa * fm < 0) b = mid; else { a = mid; fa = fm; }
    }
    const mid = (a + b) / 2;
    return done(mid, f(mid) + target, true, [a, b], "max iterations");
  }

  function sensitivity(model, params, metric, bump = 0.1) {
    const base = coerce(model, params);
    const b0 = simulate(model, base).metric(metric);
    const out = [];
    for (const k of Object.keys(base)) {
      if (INT_PARAMS.has(k)) continue;
      const up = Object.assign({}, base, { [k]: base[k] * (1 + bump) });
      const dn = Object.assign({}, base, { [k]: base[k] * (1 - bump) });
      const mu = simulate(model, up).metric(metric), md = simulate(model, dn).metric(metric);
      out.push({ param: k, base: base[k], metric_base: b0, metric_up: mu, metric_down: md, swing: Math.abs(mu - md) });
    }
    out.sort((x, y) => y.swing - x.swing);
    return out;
  }

  return { MODELS, DEFAULT_BOUNDS, LABELS, INT_PARAMS, simulate, goalSeek, sensitivity };
});
