"""Audit regression tests (Sia 1.0 M1-M3 audit).

Each test pins a defect found by auditing the v0.3.0 tree: it fails on
the pre-fix code and passes after. Reference values are hand-computed
or from SciPy where noted.
Run: PYTHONPATH=src python -m unittest tests.test_audit_regressions -v
"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab  # noqa: E402
from sia.errors import ValidationError, ExecutionError  # noqa: E402

LAB = SiaLab()


def inv(tool, params):
    return LAB.invoke(tool, params)["result"]


class TestCounts(unittest.TestCase):
    def test_readme_not_counted_as_skill_or_prompt(self):
        # skills/README.md and prompts/README.md are index documents;
        # counting them made runtime discovery report 38/30 against
        # the registries' and documentation's 37/29.
        skills = LAB.list_skills()
        prompts = LAB.list_prompts()
        self.assertEqual(skills["count"], 37)
        self.assertEqual(prompts["count"], 29)
        self.assertNotIn("README", [s["id"] for s in skills["skills"]])
        self.assertNotIn("README", [p["id"] for p in prompts["prompts"]])

    def test_inventory_counts(self):
        cap = LAB.capabilities()
        self.assertEqual(cap["engines"], 50)
        self.assertEqual(cap["tools"], 210)
        self.assertEqual(len(cap["operations"]), 29)


class TestChronology(unittest.TestCase):
    """sia.literature.chronology was the matrix's one Not Yet Tested."""

    def test_order_decades_undated(self):
        r = inv("sia.literature.chronology", {"works": [
            {"title": "b", "year": 2001}, {"title": "a", "year": 1999},
            {"title": "c"}, {"title": "d", "year": 1995}]})
        self.assertEqual([w["title"] for w in r["ordered"]],
                         ["d", "a", "b"])
        self.assertEqual(r["undated_count"], 1)
        self.assertEqual(r["by_decade"], {"1990": 2, "2000": 1})


class TestOLSQR(unittest.TestCase):
    def test_large_offset_and_tiny_scale_not_singular(self):
        # Normal equations squared the condition number and reported
        # these identified designs singular.
        for off, scale in [(1e9, 1.0), (0.0, 1e-9), (0.0, 1e9)]:
            r = inv("sia.stats.cross_validation", {
                "y": [float(i) for i in range(20)],
                "X": [[off + scale * i] for i in range(20)],
                "model": "linear", "shuffle": False})
            self.assertLess(r["pooled_rmse"], 1e-5, (off, scale))

    def test_exact_collinearity_still_singular(self):
        with self.assertRaises(ExecutionError):
            inv("sia.stats.cross_validation", {
                "y": [float(i) for i in range(20)],
                "X": [[i, 2 * i] for i in range(20)],
                "model": "linear", "shuffle": False})

    def test_negative_ridge_rejected(self):
        with self.assertRaises(ValidationError):
            inv("sia.stats.cross_validation", {
                "y": [1, 2, 3, 4, 5, 6, 7, 8],
                "X": [[i] for i in range(8)],
                "model": "ridge", "ridge_lambda": -100})


class TestStatisticsFixes(unittest.TestCase):
    def test_one_sided_power_normal_approx_is_signed(self):
        # Effect opposite the alternative: exact power ~1.8e-5; the
        # normal approximation reported 0.81 (mirrored) before the fix.
        for d, alt in [(-0.8, "greater"), (0.8, "less")]:
            r = inv("sia.stats.power_analysis", {
                "effect_size": d, "n_per_group": 20, "alternative": alt})
            self.assertLess(r["power"], 0.001)
            self.assertLess(r["power_normal_approx"], 0.001)
            self.assertAlmostEqual(r["power"], r["power_normal_approx"],
                                   delta=0.01)
        r = inv("sia.stats.power_analysis", {
            "effect_size": 0.8, "n_per_group": 20,
            "alternative": "greater"})
        self.assertGreater(r["power_normal_approx"], 0.7)

    def test_effect_table_empty_arm_and_fractional_counts(self):
        with self.assertRaises(ValidationError):
            inv("sia.stats.effect_sizes", {"table": [[0, 0], [5, 5]]})
        with self.assertRaises(ValidationError):
            inv("sia.stats.effect_sizes",
                {"table": [[0.5, 1.5], [2.5, 3.5]]})

    def test_bayesian_beta_map_at_boundary(self):
        self.assertEqual(inv("sia.stats.bayesian_beta",
                             {"successes": 0, "trials": 10})["map"], 0.0)
        self.assertEqual(inv("sia.stats.bayesian_beta",
                             {"successes": 10, "trials": 10})["map"], 1.0)
        self.assertAlmostEqual(
            inv("sia.stats.bayesian_beta",
                {"successes": 3, "trials": 10})["map"], 0.3)

    def test_regression_perfect_fit_p_values(self):
        r = inv("sia.stats.regression",
                {"xs": [1, 2, 3, 4], "ys": [2, 4, 6, 8]})
        self.assertEqual(r["slope_p_value"], 0.0)
        r = inv("sia.stats.regression",
                {"xs": [1, 2, 3, 4], "ys": [5, 5, 5, 5]})
        self.assertEqual(r["slope_p_value"], 1.0)
        self.assertEqual(r["slope_t"], 0.0)

    def test_uncertainty_and_diff_means_bounds(self):
        with self.assertRaises(ValidationError):
            inv("sia.uncertainty.monte_carlo", {
                "expression": "x",
                "inputs": {"x": {"dist": "uniform", "low": 0, "high": 1}},
                "samples": 10 ** 9})
        with self.assertRaises(ValidationError):
            inv("sia.causal.difference_in_means", {
                "treated": [1, 2, 3], "control": [1, 2, 3],
                "bootstrap": 0})


class TestCausalFixes(unittest.TestCase):
    def test_smd_infinite_not_zero_for_separated_constant(self):
        r = inv("sia.causal.propensity", {
            "covariates": [[1]] * 4 + [[0]] * 4,
            "treatment": [1, 1, 1, 1, 0, 0, 0, 0],
            "outcome": [2, 2, 2, 2, 1, 1, 1, 1]})
        # Infinite SMD serialises as null, with an explicit warning;
        # it must never read as 0.0 (perfect balance).
        self.assertIsNone(r["balance_smd"][0]["before"])
        self.assertIsNotNone(r["balance_warning"])

    def test_negative_caliper_rejected(self):
        with self.assertRaises(ValidationError):
            inv("sia.causal.propensity", {
                "covariates": [[float(i)] for i in range(8)],
                "treatment": [0, 0, 0, 0, 1, 1, 1, 1],
                "outcome": [float(i) for i in range(8)],
                "caliper_sd": -1})

    def test_rosenbaum_large_n_no_overflow(self):
        # Direct comb() sum raised OverflowError at n=2000.
        r = inv("sia.causal.sensitivity_bounds", {
            "pair_differences": [1] * 1500 + [-1] * 500,
            "gammas": [1.0, 2.0]})
        bounds = r["rosenbaum_sign_score"]["bounds"]
        # P(Bin(2000, .5) >= 1500) = 7.37e-116 (SciPy binom.sf).
        self.assertAlmostEqual(math.log10(bounds[0]["p_value_upper_bound"]),
                               math.log10(7.371987614882002e-116), places=6)
        self.assertGreater(bounds[1]["p_value_upper_bound"],
                           bounds[0]["p_value_upper_bound"])

    def test_sensitivity_invalid_inputs(self):
        with self.assertRaises(ValidationError):
            inv("sia.causal.sensitivity_bounds", {"odds_ratio": -2})
        with self.assertRaises(ValidationError):
            inv("sia.causal.sensitivity_bounds",
                {"odds_ratio": 2, "baseline_risk": 2})
        with self.assertRaises(ValidationError):
            inv("sia.causal.sensitivity_bounds",
                {"risk_ratio": 2, "ci_limit": 0})

    def test_did_unit_length_and_cluster_df(self):
        base = {"outcome": [1, 2, 3, 4, 1, 2, 3, 5],
                "group": [0, 0, 1, 1, 0, 0, 1, 1],
                "period": [0, 1, 0, 1, 0, 1, 0, 1]}
        with self.assertRaises(ValidationError):
            inv("sia.causal.difference_in_differences",
                {**base, "unit": ["a", "b"]})
        r = inv("sia.causal.difference_in_differences",
                {**base, "unit": ["a", "a", "b", "b",
                                  "c", "c", "d", "d"]})
        self.assertEqual(r["n_clusters"], 4)
        self.assertEqual(r["inference_df"], 3)  # G-1, not n-p=4
        with self.assertRaises(ValidationError):
            inv("sia.causal.difference_in_differences",
                {**base, "unit": ["a"] * 8})

    def test_iv_names_mismatch_and_perfect_first_stage(self):
        with self.assertRaises(ValidationError):
            inv("sia.causal.instrumental_variable", {
                "outcome": [1, 2, 3, 4, 5, 6, 7, 8],
                "treatment": [0, 0, 0, 0, 1, 1, 1, 1],
                "instrument": [0, 0, 0, 0, 1, 1, 1, 1],
                "covariates": [[i] for i in range(8)],
                "covariate_names": ["x", "y", "z"]})
        r = inv("sia.causal.instrumental_variable", {
            "outcome": [1, 2, 1, 2, 5, 6, 5, 6],
            "treatment": [0, 0, 0, 0, 1, 1, 1, 1],
            "instrument": [0, 0, 0, 0, 1, 1, 1, 1]})
        # Perfect first stage: F infinite -> null, note must not claim
        # the weak-instrument branch.
        self.assertIsNone(r["first_stage"]["F"])
        self.assertIn("perfect first stage",
                      r["first_stage"]["partial_r2_note"])


class TestTimeSeriesFixes(unittest.TestCase):
    def test_change_points_large_offset(self):
        # Prefix-sum SSE cancelled catastrophically at offset 1e9 and
        # the unit shift at t=20 vanished.
        y = [1e9] * 20 + [1e9 + 1] * 20
        r = inv("sia.timeseries.change_points", {"series": y})
        self.assertEqual(r["change_points"], [20])

    def test_change_points_negative_penalty_rejected(self):
        with self.assertRaises(ValidationError):
            inv("sia.timeseries.change_points", {
                "series": [0] * 20 + [1] * 20, "penalty_factor": -1})

    def test_kpss_negative_lags_rejected(self):
        with self.assertRaises(ValidationError):
            inv("sia.timeseries.stationarity", {
                "series": [float(i % 7) for i in range(50)],
                "test": "kpss", "lags": -5})

    def test_ar_aic_common_sample_reported(self):
        rng = random.Random(0)
        y = [rng.gauss(0, 1) for _ in range(60)]
        r = inv("sia.timeseries.forecast", {
            "series": y, "method": "ar", "max_order": 5, "horizon": 3})
        self.assertEqual(r["aic_common_sample_n"], 55)  # 60 - max_order
        self.assertIn("common", r["aic_note"])

    def test_ar_auto_skips_singular_orders(self):
        # sin + linear trend obeys an exact AR(3) recurrence, so
        # orders 4-5 are singular; auto selection must skip them,
        # not crash (and not return garbage coefficients).
        y = [math.sin(t / 3) + t * 0.1 for t in range(60)]
        r = inv("sia.timeseries.forecast",
                {"series": y, "method": "ar", "horizon": 5})
        self.assertLessEqual(r["order"], 3)
        self.assertEqual(len(r["point_forecast"]), 5)


if __name__ == "__main__":
    unittest.main()
