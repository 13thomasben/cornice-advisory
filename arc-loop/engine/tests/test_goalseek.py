import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import goalseek as gs  # noqa: E402


class SimulateTests(unittest.TestCase):
    def test_build_months_have_no_revenue(self):
        sim = gs.simulate("subscription", {"build_months": 3, "horizon_months": 6})
        self.assertEqual([r.revenue for r in sim.rows[:3]], [0.0, 0.0, 0.0])
        self.assertGreater(sim.rows[3].revenue, 0.0)

    def test_customers_converge_to_steady_state(self):
        # steady state customers = leads*conv/churn when lead_growth=0
        p = {"leads_per_month": 100, "lead_growth": 0.0, "conversion": 0.1, "churn": 0.1,
             "build_months": 0, "horizon_months": 240}
        sim = gs.simulate("subscription", p)
        self.assertAlmostEqual(sim.customers(240), 100.0, places=3)

    def test_deal_model_hours_and_margin(self):
        sim = gs.simulate("deal", {"prospects_per_month": 10, "close_rate": 0.5, "deal_value": 1000,
                                   "cost_per_deal": 100, "hours_per_deal": 2, "hours_prospecting_month": 10,
                                   "fixed_cost_month": 0, "horizon_months": 1})
        r = sim.rows[0]
        self.assertAlmostEqual(r.new_customers, 5.0)
        self.assertAlmostEqual(r.revenue, 5000.0)
        self.assertAlmostEqual(r.gross_profit, 4500.0)
        self.assertAlmostEqual(r.hours, 20.0)
        self.assertAlmostEqual(sim.profit_per_hour(1), 225.0)

    def test_build_hours_upfront_cost_and_zero_sale_odds(self):
        base = {"prospects_per_month": 10, "close_rate": 0.1, "deal_value": 1000, "cost_per_deal": 0,
                "hours_per_deal": 0, "hours_prospecting_month": 10, "fixed_cost_month": 0, "build_months": 2, "horizon_months": 4}
        plain = gs.simulate("deal", base)
        loaded = gs.simulate("deal", {**base, "hours_build_month": 30, "upfront_cost": 500})
        self.assertAlmostEqual(plain.rows[-1].cumulative_hours, 20.0)          # two selling months x 10 h
        self.assertAlmostEqual(loaded.rows[-1].cumulative_hours, 80.0)         # plus two build months x 30 h
        self.assertAlmostEqual(plain.cumulative_net(4) - loaded.cumulative_net(4), 500.0)
        self.assertAlmostEqual(plain.expected_sales(), 2.0)                    # 2 selling months x 1 deal
        self.assertAlmostEqual(plain.p_zero_sales(), math.exp(-2.0))
        self.assertAlmostEqual(plain.metric("p_zero_sales@3"), math.exp(-1.0))
        self.assertAlmostEqual(plain.metric("sales@4"), 2.0)

    def test_unknown_param_rejected(self):
        with self.assertRaises(KeyError):
            gs.simulate("subscription", {"nope": 1})

    def test_payback_month(self):
        sim = gs.simulate("subscription", {})
        pb = sim.payback_month()
        self.assertIsNotNone(pb)
        self.assertLess(sim.cumulative_net(pb - 1), 0)
        self.assertGreaterEqual(sim.cumulative_net(pb), 0)


class GoalSeekTests(unittest.TestCase):
    def test_solve_conversion_hits_target(self):
        res = gs.goal_seek("subscription", {}, "conversion", "mrr@12", 10000)
        self.assertTrue(res.feasible)
        self.assertAlmostEqual(res.achieved, 10000, delta=0.01)
        check = gs.simulate("subscription", {"conversion": res.solution}).mrr(12)
        self.assertAlmostEqual(check, 10000, delta=0.01)

    def test_solve_price_monotone(self):
        res = gs.goal_seek("subscription", {}, "price", "cum_net@18", 100000)
        self.assertTrue(res.feasible)
        self.assertAlmostEqual(res.achieved, 100000, delta=0.05)

    def test_infeasible_reports_best(self):
        # conversion capped at 1.0 cannot produce $10M MRR by month 3
        res = gs.goal_seek("subscription", {"horizon_months": 3, "build_months": 0}, "conversion", "mrr@3", 1e7)
        self.assertFalse(res.feasible)
        self.assertIsNone(res.solution)
        self.assertIn("not reachable", res.message)

    def test_integer_variable(self):
        res = gs.goal_seek("subscription", {}, "build_months", "cum_net@18", 20000)
        self.assertTrue(res.feasible)
        self.assertEqual(res.solution, int(res.solution))

    def test_deal_close_rate(self):
        res = gs.goal_seek("deal", {}, "close_rate", "cum_net@3", 10000)
        self.assertTrue(res.feasible)
        self.assertAlmostEqual(res.achieved, 10000, delta=0.01)

    def test_payback_metric_non_monotone_ok(self):
        res = gs.goal_seek("subscription", {}, "cac", "payback", 6)
        # payback is a step function; we accept a bracket or infeasible, never an exception
        self.assertIn(res.feasible, (True, False))

    def test_sensitivity_sorted(self):
        rows = gs.sensitivity("subscription", {}, "mrr@12")
        swings = [r["swing"] for r in rows]
        self.assertEqual(swings, sorted(swings, reverse=True))


class FixtureParityTests(unittest.TestCase):
    """The JS port must reproduce these numbers (see dashboard/goalseek.test.mjs)."""

    def test_fixture_matches(self):
        path = os.path.join(HERE, "fixture.json")
        if not os.path.exists(path):
            self.skipTest("fixture not generated")
        with open(path) as fh:
            fx = json.load(fh)
        for case in fx["cases"]:
            sim = gs.simulate(case["model"], case["params"])
            self.assertAlmostEqual(sim.metric(case["metric"]), case["expected_metric"], places=6)
            if "solve" in case:
                res = gs.goal_seek(case["model"], case["params"], case["solve"], case["metric"], case["target"])
                self.assertEqual(res.feasible, case["expected_feasible"])
                if res.feasible:
                    self.assertAlmostEqual(res.solution, case["expected_solution"], places=5)


def build_fixture():
    cases = []
    for model, params, metric, solve, target in [
        ("subscription", {}, "mrr@12", "conversion", 10000),
        ("subscription", {"price": 49, "churn": 0.06}, "cum_net@18", "leads_per_month", 50000),
        ("subscription", {"build_months": 1}, "mrr@18", "price", 25000),
        ("deal", {}, "cum_net@3", "close_rate", 10000),
        ("deal", {"deal_value": 8000, "cost_per_deal": 1500}, "cum_net@6", "prospects_per_month", 60000),
        ("subscription", {}, "customers@12", None, None),
        ("deal", {"build_months": 2, "hours_build_month": 30, "upfront_cost": 800, "horizon_months": 12}, "cum_net@12", "close_rate", 20000),
        ("deal", {"prospects_per_month": 12, "close_rate": 0.1}, "p_zero_sales@3", None, None),
        ("subscription", {"upfront_cost": 1500}, "cum_net@18", "price", 30000),
    ]:
        sim = gs.simulate(model, params)
        case = {"model": model, "params": params, "metric": metric, "expected_metric": sim.metric(metric)}
        if solve:
            res = gs.goal_seek(model, params, solve, metric, target)
            case.update({"solve": solve, "target": target, "expected_feasible": res.feasible,
                         "expected_solution": res.solution})
        cases.append(case)
    with open(os.path.join(HERE, "fixture.json"), "w") as fh:
        json.dump({"cases": cases}, fh, indent=2)
    print(f"wrote {len(cases)} fixture cases")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--build-fixture":
        build_fixture()
    else:
        unittest.main()


class MomentumTests(unittest.TestCase):
    def test_partial_dropped_and_yoy(self):
        import momentum as mo
        from datetime import date
        rows = [
            {"DATE": "2025-09-30", "ENTITY NAME": "A", "X": "100"},
            {"DATE": "2025-12-31", "ENTITY NAME": "A", "X": "110"},
            {"DATE": "2026-03-31", "ENTITY NAME": "A", "X": "120"},
            {"DATE": "2026-06-30", "ENTITY NAME": "A", "X": "130"},
            {"DATE": "2026-09-30", "ENTITY NAME": "A", "X": "150"},
            {"DATE": "2026-12-31", "ENTITY NAME": "A", "X": "40"},
        ]
        series, metric, dims = mo.series_from_rows(rows)
        res = mo.analyze(series, "quarter", today=date(2026, 11, 28))
        self.assertEqual(res[0]["dropped_partial_period"], "2026-12-31")
        self.assertEqual(res[0]["last_complete_period"], "2026-09-30")
        self.assertAlmostEqual(res[0]["yoy"], 0.5)

    def test_sum_dims(self):
        import momentum as mo
        rows = [
            {"DATE": "2026-09-30", "ENTITY NAME": "A", "TRANSACTION METHOD": "Online", "X": "10"},
            {"DATE": "2026-09-30", "ENTITY NAME": "A", "TRANSACTION METHOD": "Physical", "X": "5"},
        ]
        split, _, dims = mo.series_from_rows(rows)
        self.assertEqual(len(split), 2)
        self.assertEqual(dims, ["TRANSACTION METHOD"])
        total, _, dims2 = mo.series_from_rows(rows, sum_dims=True)
        self.assertEqual(total[("A",)]["2026-09-30"], 15.0)
        self.assertEqual(dims2, [])

    def test_markdown_parse(self):
        import momentum as mo
        md = "| DATE | ENTITY NAME | V |\n|:--|:--|--:|\n| 2026-03-31 | Z | 1,000 |\n"
        rows = mo.parse_markdown_table(md)
        self.assertEqual(rows[0]["V"], "1,000")
        series, metric, dims = mo.series_from_rows(rows)
        self.assertEqual(series[("Z",)]["2026-03-31"], 1000.0)
