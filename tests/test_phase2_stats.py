"""Phase II Track B tests: statistics / meta-analysis / causal / time-series /
sensitivity / DOE instruments, checked against hand-computed or known
reference values and synthetic data with known ground truth.
Run: PYTHONPATH=src python -m unittest tests.test_phase2_stats -v
"""
import hashlib
import json
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab  # noqa: E402
from sia.errors import ValidationError  # noqa: E402

EXPECTED_TOOLS = {
    "sia.stats.power_analysis", "sia.stats.sample_size",
    "sia.stats.effect_sizes", "sia.stats.multiple_comparison",
    "sia.stats.permutation_test", "sia.stats.bootstrap_ci",
    "sia.stats.calibration", "sia.stats.cross_validation",
    "sia.stats.posterior_predictive_check",
    "sia.meta.pool", "sia.meta.forest_plot", "sia.meta.funnel_plot",
    "sia.meta.subgroup", "sia.meta.meta_regression",
    "sia.meta.leave_one_out",
    "sia.causal.dag_d_separation", "sia.causal.adjustment_set",
    "sia.causal.propensity", "sia.causal.aipw",
    "sia.causal.instrumental_variable",
    "sia.causal.difference_in_differences",
    "sia.causal.sensitivity_bounds",
    "sia.timeseries.decompose", "sia.timeseries.autocorrelation",
    "sia.timeseries.stationarity", "sia.timeseries.forecast",
    "sia.timeseries.change_points", "sia.timeseries.cross_validation",
    "sia.timeseries.leakage_check",
    "sia.sensitivity.sobol", "sia.sensitivity.convergence",
    "sia.experiment.randomization", "sia.experiment.blocking",
    "sia.experiment.replication_power", "sia.experiment.confounding",
    "sia.experiment.preregistration", "sia.experiment.validity_checklist",
}


class TrackBTestCase(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab()

    def run_tool(self, tool_id, params=None):
        return self.lab.invoke(tool_id, params or {})["result"]


class TestRegistration(TrackBTestCase):
    def test_tools_and_engines_registered(self):
        ids = {t["id"] for t in self.lab.registry.list_tools()}
        self.assertTrue(EXPECTED_TOOLS <= ids, EXPECTED_TOOLS - ids)
        engines = {e["id"] for e in self.lab.registry.list_engines()}
        self.assertIn("meta_analysis", engines)
        self.assertIn("time_series", engines)
        for t in self.lab.registry.list_tools():
            if t["id"] in EXPECTED_TOOLS:
                self.assertTrue(t["scientific_basis"], t["id"])
                self.assertFalse(t["resources"]["network"], t["id"])


class TestStatistics(TrackBTestCase):
    def test_power_known_value(self):
        # Cohen: d=0.5, n=64/group, alpha=.05 two-sided -> power ~0.8015
        r = self.run_tool("sia.stats.power_analysis",
                          {"effect_size": 0.5, "n_per_group": 64})
        self.assertAlmostEqual(r["power"], 0.8015, places=3)
        # normal approximation is slightly optimistic here, and shown as such
        self.assertGreater(r["power_normal_approx"], r["power"])
        r0 = self.run_tool("sia.stats.power_analysis",
                           {"effect_size": 0.0, "n_per_group": 50})
        self.assertAlmostEqual(r0["power"], 0.05, places=6)

    def test_sample_size_known_values(self):
        r = self.run_tool("sia.stats.sample_size",
                          {"effect_size": 0.5, "power": 0.8})
        self.assertEqual(r["n_per_group"], 64)
        self.assertGreaterEqual(r["achieved_power"], 0.8)
        # one-sample d=0.5 -> n=34 (standard tables)
        r = self.run_tool("sia.stats.sample_size",
                          {"effect_size": 0.5, "power": 0.8,
                           "design": "one_sample"})
        self.assertEqual(r["n1"], 34)
        r = self.run_tool("sia.stats.sample_size",
                          {"effect_size": 0.5, "power": 0.8,
                           "attrition_rate": 0.2})
        self.assertEqual(r["n1_with_attrition"], 80)

    def test_effect_sizes_continuous_and_table(self):
        r = self.run_tool("sia.stats.effect_sizes",
                          {"mean1": 10, "sd1": 2, "n1": 50,
                           "mean2": 8, "sd2": 2, "n2": 50})
        self.assertAlmostEqual(r["cohen_d"], 1.0)
        self.assertLess(r["hedges_g"], r["cohen_d"])
        self.assertLess(r["cohen_d_ci"][0], 1.0)
        self.assertGreater(r["cohen_d_ci"][1], 1.0)
        r = self.run_tool("sia.stats.effect_sizes",
                          {"table": [[20, 80], [10, 90]]})
        self.assertAlmostEqual(r["odds_ratio"], 2.25)
        self.assertAlmostEqual(r["risk_ratio"], 2.0)
        self.assertAlmostEqual(r["risk_difference"], 0.1)
        self.assertFalse(r["zero_cell_correction_0.5"])
        r = self.run_tool("sia.stats.effect_sizes",
                          {"table": [[0, 50], [5, 45]]})
        self.assertTrue(r["zero_cell_correction_0.5"])
        self.assertTrue(math.isfinite(r["odds_ratio"]))

    def test_multiple_comparison_known(self):
        r = self.run_tool("sia.stats.multiple_comparison",
                          {"p_values": [0.001, 0.01, 0.02, 0.03, 0.5]})
        bh = [row["bh_adj_p"] for row in r["results"]]
        for got, want in zip(bh, [0.005, 0.025, 1 / 30, 0.0375, 0.5]):
            self.assertAlmostEqual(got, want, places=9)
        holm = [row["holm_adj_p"] for row in r["results"]]
        for got, want in zip(holm, [0.005, 0.04, 0.06, 0.06, 0.5]):
            self.assertAlmostEqual(got, want, places=9)
        self.assertEqual(r["rejections"]["reject_bh_fdr"], 4)
        self.assertEqual(r["rejections"]["reject_bonferroni"], 2)

    def test_permutation_exact_and_mc(self):
        r = self.run_tool("sia.stats.permutation_test",
                          {"a": [3, 4], "b": [1, 2]})
        self.assertAlmostEqual(r["p_value"], 1 / 3)
        self.assertIn("exact", r["method"])
        rng = random.Random(1)
        a = [rng.gauss(1, 1) for _ in range(30)]
        b = [rng.gauss(0, 1) for _ in range(30)]
        r = self.run_tool("sia.stats.permutation_test",
                          {"a": a, "b": b, "permutations": 2000, "seed": 3})
        self.assertLess(r["p_value"], 0.01)
        self.assertGreater(r["mc_se"], 0)

    def test_bootstrap_ci(self):
        rng = random.Random(7)
        data = [rng.gauss(5, 2) for _ in range(200)]
        r = self.run_tool("sia.stats.bootstrap_ci",
                          {"data": data, "replicates": 2000, "seed": 11})
        self.assertLess(r["percentile_ci"][0], 5.0)
        self.assertGreater(r["percentile_ci"][1], 5.0)
        self.assertIsNotNone(r["bca_ci"])
        r2 = self.run_tool("sia.stats.bootstrap_ci",
                           {"data": data, "replicates": 2000, "seed": 11})
        self.assertEqual(r["percentile_ci"], r2["percentile_ci"])

    def test_calibration_known(self):
        r = self.run_tool("sia.stats.calibration",
                          {"y_true": [0, 0, 1, 1],
                           "y_prob": [0.1, 0.2, 0.8, 0.9]})
        self.assertAlmostEqual(r["brier_score"], 0.025)
        self.assertAlmostEqual(r["auc"], 1.0)
        self.assertAlmostEqual(r["ece"], 0.15)

    def test_cross_validation_perfect_linear(self):
        X = [[float(i)] for i in range(50)]
        y = [2 * i + 1 for i in range(50)]
        r = self.run_tool("sia.stats.cross_validation",
                          {"X": X, "y": y, "model": "linear", "folds": 5})
        self.assertAlmostEqual(r["pooled_rmse"], 0.0, places=6)
        self.assertAlmostEqual(r["pooled_r2"], 1.0, places=6)
        r = self.run_tool("sia.stats.cross_validation",
                          {"X": X, "y": y, "model": "mean", "mode": "holdout"})
        self.assertGreater(r["pooled_rmse"], 10)

    def test_posterior_predictive_check(self):
        rng = random.Random(5)
        reps = [rng.gauss(0, 1) for _ in range(1000)]
        r = self.run_tool("sia.stats.posterior_predictive_check",
                          {"observed_statistic": 3.0,
                           "replicated_statistics": reps})
        self.assertLess(r["ppp_upper"], 0.01)
        r = self.run_tool("sia.stats.posterior_predictive_check",
                          {"observed_statistic": 0.0,
                           "replicated_statistics": reps})
        self.assertAlmostEqual(r["ppp_two_sided"], 1.0, delta=0.1)

    def test_validation_errors(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.stats.power_analysis", {"n_per_group": 10})
        with self.assertRaises(ValidationError):
            self.run_tool("sia.stats.multiple_comparison",
                          {"p_values": [0.1, 1.5]})


class TestMetaAnalysis(TrackBTestCase):
    # hand-computed: yi=(.2,.5,.8), vi=.04 each -> mu=.5, Q=4.5, df=2,
    # C=50, tau2=(4.5-2)/50=.05, I2=55.6%, RE se=sqrt(1/(3/.09))=.1732
    PARAMS = {"effects": [0.2, 0.5, 0.8], "variances": [0.04, 0.04, 0.04]}

    def test_pool_hand_computed(self):
        r = self.run_tool("sia.meta.pool", self.PARAMS)
        self.assertAlmostEqual(r["fixed_effect"]["estimate"], 0.5)
        self.assertAlmostEqual(r["heterogeneity"]["Q"], 4.5)
        self.assertAlmostEqual(r["heterogeneity"]["tau2_dl"], 0.05)
        self.assertAlmostEqual(r["heterogeneity"]["I2_pct"], 55.556, places=2)
        self.assertAlmostEqual(r["random_effects_dl"]["se"], 0.1732, places=3)
        self.assertIsNotNone(r["prediction_interval"])
        self.assertTrue(r["assumptions"])

    def test_forest_and_funnel_svg(self):
        r = self.run_tool("sia.meta.forest_plot",
                          {**self.PARAMS, "labels": ["A", "B", "C"]})
        self.assertIn("<svg", r["svg"])
        self.assertIn("<polygon", r["svg"])  # pooled diamond
        self.assertIn("Pooled", r["svg"])
        # symmetric funnel: effects centred on 0.5 at every precision
        eff, se = [], []
        for s in (0.1, 0.2, 0.3, 0.4):
            eff += [0.5 - s, 0.5 + s]
            se += [s, s]
        r = self.run_tool("sia.meta.funnel_plot",
                          {"effects": eff, "standard_errors": se})
        self.assertIn("<circle", r["svg"])
        self.assertAlmostEqual(r["egger_test"]["intercept"], 0.0, places=6)
        self.assertGreater(r["egger_test"]["p_value"], 0.9)

    def test_subgroup_and_meta_regression_and_loo(self):
        r = self.run_tool("sia.meta.subgroup", {
            "effects": [0.1, 0.2, 0.9, 1.0],
            "variances": [0.01] * 4, "groups": ["lo", "lo", "hi", "hi"]})
        self.assertLess(r["Q_between_p_value"], 0.001)
        self.assertAlmostEqual(
            r["subgroups"]["hi"]["fixed_effect"]["estimate"], 0.95)
        # effects exactly linear in moderator
        x = [0, 1, 2, 3, 4, 5]
        r = self.run_tool("sia.meta.meta_regression", {
            "effects": [0.1 + 0.2 * v for v in x],
            "variances": [0.01] * 6, "moderator": x})
        coefs = {c["term"]: c for c in r["coefficients"]}
        self.assertAlmostEqual(coefs["intercept"]["estimate"], 0.1, places=6)
        self.assertAlmostEqual(coefs["moderator"]["estimate"], 0.2, places=6)
        r = self.run_tool("sia.meta.leave_one_out", {
            "effects": [0.5, 0.55, 0.45, 3.0],
            "variances": [0.04] * 4,
            "labels": ["a", "b", "c", "outlier"]})
        self.assertEqual(r["most_influential"], "outlier")
        with self.assertRaises(ValidationError):
            self.run_tool("sia.meta.pool",
                          {"effects": [0.1, 0.2], "variances": [0.1, -1]})


class TestCausal(TrackBTestCase):
    def test_d_separation(self):
        chain = {"edges": [["X", "M"], ["M", "Y"]], "x": "X", "y": "Y"}
        self.assertFalse(self.run_tool(
            "sia.causal.dag_d_separation", chain)["d_separated"])
        self.assertTrue(self.run_tool(
            "sia.causal.dag_d_separation",
            {**chain, "conditioning_set": ["M"]})["d_separated"])
        collider = {"edges": [["X", "C"], ["Y", "C"]], "x": "X", "y": "Y"}
        self.assertTrue(self.run_tool(
            "sia.causal.dag_d_separation", collider)["d_separated"])
        self.assertFalse(self.run_tool(
            "sia.causal.dag_d_separation",
            {**collider, "conditioning_set": ["C"]})["d_separated"])
        with self.assertRaises(ValidationError):
            self.run_tool("sia.causal.dag_d_separation",
                          {"edges": [["A", "B"], ["B", "A"]],
                           "x": "A", "y": "B"})

    def test_adjustment_set(self):
        dag = {"edges": [["Z", "T"], ["Z", "Y"], ["T", "Y"], ["T", "M"],
                         ["M", "Y"]],
               "treatment": "T", "outcome": "Y"}
        r = self.run_tool("sia.causal.adjustment_set",
                          {**dag, "adjustment_set": ["Z"]})
        self.assertTrue(r["valid"])
        r = self.run_tool("sia.causal.adjustment_set",
                          {**dag, "adjustment_set": []})
        self.assertFalse(r["valid"])
        self.assertTrue(r["open_backdoor_paths"])
        r = self.run_tool("sia.causal.adjustment_set",
                          {**dag, "adjustment_set": ["Z", "M"]})
        self.assertFalse(r["valid"])  # M is a treatment descendant
        self.assertIn(["Z"], r["minimal_suggested_sets"])

    def _confounded(self, effect, n=600, seed=2):
        rng = random.Random(seed)
        X, t, y = [], [], []
        for _ in range(n):
            x = rng.gauss(0, 1)
            ps = 1 / (1 + math.exp(-(-0.3 + 0.9 * x)))
            ti = 1.0 if rng.random() < ps else 0.0
            X.append([x])
            t.append(ti)
            y.append(effect * ti + 1.5 * x + rng.gauss(0, 1))
        return X, t, y

    def test_propensity_matching_ipw(self):
        X, t, y = self._confounded(2.0)
        r = self.run_tool("sia.causal.propensity",
                          {"covariates": X, "treatment": t, "outcome": y})
        self.assertAlmostEqual(r["ipw"]["estimate"], 2.0, delta=0.5)
        self.assertAlmostEqual(r["matching"]["estimate"], 2.0, delta=0.6)
        bal = r["balance_smd"][0]
        self.assertLess(bal["after_ipw"], bal["before"])
        self.assertTrue(r["assumptions"])

    def test_aipw(self):
        X, t, y = self._confounded(3.0, seed=4)
        r = self.run_tool("sia.causal.aipw",
                          {"covariates": X, "treatment": t, "outcome": y})
        self.assertAlmostEqual(r["estimate"], 3.0, delta=0.5)
        self.assertLess(r["ci"][0], 3.0)
        self.assertGreater(r["ci"][1], 3.0)

    def test_instrumental_variable(self):
        rng = random.Random(9)
        y, d, z = [], [], []
        for _ in range(800):
            zi = 1.0 if rng.random() < 0.5 else 0.0
            di = 1.0 if rng.random() < (0.8 if zi else 0.1) else 0.0
            z.append(zi)
            d.append(di)
            y.append(2.0 * di + rng.gauss(0, 1))
        r = self.run_tool("sia.causal.instrumental_variable",
                          {"outcome": y, "treatment": d, "instrument": z})
        self.assertAlmostEqual(r["estimate"], 2.0, delta=0.4)
        self.assertGreater(r["first_stage"]["F"], 50)
        self.assertAlmostEqual(r["wald"]["wald_ratio"], r["estimate"],
                               places=6)

    def test_difference_in_differences(self):
        rng = random.Random(3)
        records = []
        for unit in range(100):
            group = unit % 2
            base = rng.gauss(0, 1) + group
            for period in (0, 1):
                records.append({
                    "unit": f"u{unit}", "group": group, "period": period,
                    "outcome": base + period
                    + (2.0 if group and period else 0)
                    + rng.gauss(0, 0.5)})
        r = self.run_tool("sia.causal.difference_in_differences",
                          {"records": records})
        self.assertAlmostEqual(r["estimate"], 2.0, delta=0.3)
        self.assertAlmostEqual(r["estimate"], r["estimate_2x2_means"],
                               places=9)
        self.assertEqual(r["se_type"], "cluster-robust by unit")
        self.assertTrue(any("parallel trends" in a
                            for a in r["assumptions"]))

    def test_sensitivity_bounds(self):
        r = self.run_tool("sia.causal.sensitivity_bounds",
                          {"risk_ratio": 2.0, "ci_limit": 1.5})
        self.assertAlmostEqual(r["e_value"], 2 + math.sqrt(2))
        self.assertAlmostEqual(r["e_value_ci_limit"],
                               1.5 + math.sqrt(0.75))
        diffs = [1.0] * 9 + [-1.0]
        r = self.run_tool("sia.causal.sensitivity_bounds",
                          {"pair_differences": diffs,
                           "gammas": [1.0, 2.0]})
        bounds = r["rosenbaum_sign_score"]["bounds"]
        self.assertAlmostEqual(bounds[0]["p_value_upper_bound"], 11 / 1024)
        self.assertGreater(bounds[1]["p_value_upper_bound"],
                           bounds[0]["p_value_upper_bound"])


class TestTimeSeries(TrackBTestCase):
    def test_decompose(self):
        seasonal = [-3, -1, 1, 3]
        y = [10 + 0.5 * t + seasonal[t % 4] for t in range(40)]
        r = self.run_tool("sia.timeseries.decompose",
                          {"series": y, "period": 4})
        for got, want in zip(r["seasonal_indices"], seasonal):
            self.assertAlmostEqual(got, want, delta=0.3)
        self.assertGreater(r["seasonal_strength"], 0.9)
        self.assertIsNone(r["trend"][0])

    def test_autocorrelation_ar1(self):
        rng = random.Random(6)
        y, v = [], 0.0
        for _ in range(500):
            v = 0.8 * v + rng.gauss(0, 1)
            y.append(v)
        r = self.run_tool("sia.timeseries.autocorrelation",
                          {"series": y, "max_lag": 5})
        self.assertAlmostEqual(r["acf"][0], 0.8, delta=0.1)
        self.assertAlmostEqual(r["pacf"][0], 0.8, delta=0.1)
        self.assertLess(abs(r["pacf"][1]), 0.15)
        self.assertLess(r["ljung_box"]["p_value"], 0.001)

    def test_stationarity_adf_kpss(self):
        rng = random.Random(9)
        stat, v = [], 0.0
        for _ in range(300):
            v = 0.3 * v + rng.gauss(0, 1)
            stat.append(v)
        r = self.run_tool("sia.timeseries.stationarity",
                          {"series": stat, "test": "adf"})
        self.assertIn(0.05, r["reject_unit_root_at"])
        walk, v = [], 0.0
        for _ in range(300):
            v += rng.gauss(0, 1)
            walk.append(v)
        r = self.run_tool("sia.timeseries.stationarity",
                          {"series": walk, "test": "adf"})
        self.assertNotIn(0.01, r["reject_unit_root_at"])
        r = self.run_tool("sia.timeseries.stationarity",
                          {"series": stat, "test": "kpss"})
        self.assertNotIn(0.05, r["reject_stationarity_at"])
        r = self.run_tool("sia.timeseries.stationarity",
                          {"series": walk, "test": "kpss"})
        self.assertIn(0.05, r["reject_stationarity_at"])

    def test_forecast_methods(self):
        r = self.run_tool("sia.timeseries.forecast",
                          {"series": [5.0] * 20, "method": "ses",
                           "horizon": 3})
        self.assertEqual(r["point_forecast"], [5.0, 5.0, 5.0])
        y = [float(t) for t in range(30)]
        r = self.run_tool("sia.timeseries.forecast",
                          {"series": y, "method": "drift", "horizon": 2})
        self.assertAlmostEqual(r["point_forecast"][0], 30.0)
        widths = [hi - lo for lo, hi in r["prediction_interval"]]
        r = self.run_tool("sia.timeseries.forecast",
                          {"series": [math.sin(t / 3) + t * 0.1
                                      for t in range(60)],
                           "method": "ar", "horizon": 5})
        self.assertEqual(len(r["point_forecast"]), 5)
        widths = [hi - lo for lo, hi in r["prediction_interval"]]
        self.assertLessEqual(widths[0], widths[-1])
        r = self.run_tool("sia.timeseries.forecast",
                          {"series": y, "method": "holt", "horizon": 2})
        self.assertAlmostEqual(r["point_forecast"][0], 30.0, delta=1.0)

    def test_change_points(self):
        rng = random.Random(12)
        y = [rng.gauss(0, 0.5) for _ in range(50)] \
            + [rng.gauss(3, 0.5) for _ in range(50)]
        r = self.run_tool("sia.timeseries.change_points", {"series": y})
        self.assertEqual(len(r["change_points"]), 1)
        self.assertAlmostEqual(r["change_points"][0], 50, delta=3)
        self.assertAlmostEqual(r["segments"][1]["mean"], 3.0, delta=0.3)

    def test_ts_cv_and_leakage(self):
        y = [float(t) + (1 if t % 2 else -1) for t in range(40)]
        r = self.run_tool("sia.timeseries.cross_validation",
                          {"series": y, "initial_train": 20, "horizon": 2,
                           "method": "drift"})
        self.assertGreater(r["n_origins"], 5)
        self.assertLess(r["rmse"], 2.0)
        self.assertIsNotNone(r["mase"])
        r = self.run_tool("sia.timeseries.leakage_check", {
            "prediction_time": 100,
            "features": [
                {"name": "past_sales", "available_at": 90,
                 "values": [1, 2, 3, 4]},
                {"name": "future_sales", "available_at": 110,
                 "values": [2, 3, 4, 5]},
                {"name": "target_copy", "values": [10, 20, 30, 40]}],
            "target": [10, 20, 30, 40], "target_name": "sales",
            "train_ids": ["a", "b"], "test_ids": ["b", "c"],
            "train_timestamps": [1, 2, 3], "test_timestamps": [3, 4]})
        self.assertGreaterEqual(r["critical_count"], 4)
        self.assertEqual(r["verdict"], "leakage detected")
        r = self.run_tool("sia.timeseries.leakage_check", {
            "prediction_time": 100,
            "features": [{"name": "x", "available_at": 50,
                          "values": [1, 3, 2, 5]}],
            "target": [2, 1, 4, 3]})
        self.assertEqual(r["critical_count"], 0)


class TestSensitivityAndDOE(TrackBTestCase):
    def test_sobol_linear_known_indices(self):
        # Var shares: x1 -> 1/12, 2*x2 -> 4/12, total 5/12 => S=(0.2, 0.8)
        r = self.run_tool("sia.sensitivity.sobol", {
            "expression": "x1 + 2*x2",
            "bounds": {"x1": [0, 1], "x2": [0, 1]},
            "base_samples": 4096, "seed": 1, "bootstrap": 100})
        idx = {row["variable"]: row for row in r["indices_ranked_by_total"]}
        self.assertAlmostEqual(idx["x1"]["S1"], 0.2, delta=0.05)
        self.assertAlmostEqual(idx["x2"]["S1"], 0.8, delta=0.05)
        self.assertAlmostEqual(idx["x2"]["ST"], 0.8, delta=0.05)
        self.assertIsNotNone(idx["x1"]["S1_ci_95"])

    def test_sobol_ishigami(self):
        # Ishigami: S1 ~ (0.314, 0.442, 0), ST ~ (0.558, 0.442, 0.244)
        pi = math.pi
        r = self.run_tool("sia.sensitivity.sobol", {
            "expression": "sin(x1) + 7*sin(x2)**2 + 0.1*x3**4*sin(x1)",
            "bounds": {"x1": [-pi, pi], "x2": [-pi, pi], "x3": [-pi, pi]},
            "base_samples": 8192, "seed": 2, "bootstrap": 0})
        idx = {row["variable"]: row for row in r["indices_ranked_by_total"]}
        self.assertAlmostEqual(idx["x1"]["S1"], 0.314, delta=0.07)
        self.assertAlmostEqual(idx["x2"]["S1"], 0.442, delta=0.07)
        self.assertAlmostEqual(idx["x3"]["S1"], 0.0, delta=0.07)
        self.assertAlmostEqual(idx["x3"]["ST"], 0.244, delta=0.08)

    def test_convergence_richardson(self):
        hs = [0.4, 0.2, 0.1, 0.05]
        vals = [1 + h ** 2 for h in hs]
        r = self.run_tool("sia.sensitivity.convergence",
                          {"step_sizes": hs, "values": vals})
        self.assertAlmostEqual(r["observed_order"], 2.0, places=6)
        self.assertAlmostEqual(r["richardson_extrapolated"], 1.0, places=9)
        r = self.run_tool("sia.sensitivity.convergence",
                          {"step_sizes": hs, "values": vals,
                           "exact_value": 1.0})
        self.assertAlmostEqual(r["observed_order"], 2.0, places=6)

    def test_randomization_and_blocking(self):
        r = self.run_tool("sia.experiment.randomization",
                          {"n_units": 100, "arms": ["treat", "control"],
                           "seed": 5})
        self.assertEqual(r["counts"], {"treat": 50, "control": 50})
        r2 = self.run_tool("sia.experiment.randomization",
                           {"n_units": 100, "arms": ["treat", "control"],
                            "seed": 5})
        self.assertEqual(r["allocation"], r2["allocation"])
        units = [f"u{i}" for i in range(40)]
        strata = {u: ("A" if i < 20 else "B") for i, u in enumerate(units)}
        r = self.run_tool("sia.experiment.randomization",
                          {"units": units, "arms": ["t", "c"],
                           "strata": strata, "seed": 1})
        for s in ("A", "B"):
            arms = [v["arm"] for v in r["allocation"].values()
                    if v["stratum"] == s]
            self.assertEqual(arms.count("t"), 10)
        units = [{"id": f"u{i}", "covariate": float(i)} for i in range(40)]
        r = self.run_tool("sia.experiment.blocking",
                          {"units": units, "arms": ["t", "c"], "seed": 1})
        self.assertGreater(r["variance_reduction_pct"], 90)
        self.assertEqual(len(r["allocation"]), 40)

    def test_replication_power(self):
        r = self.run_tool("sia.experiment.replication_power",
                          {"effect_size": 0.5, "cells": 4, "power": 0.8})
        self.assertEqual(r["replicates_per_cell"], 64)
        self.assertEqual(r["total_runs"], 256)

    def test_confounding_fractional_factorial(self):
        r = self.run_tool("sia.experiment.confounding",
                          {"generators": {"D": "ABC"},
                           "base_factors": ["A", "B", "C"]})
        self.assertEqual(r["resolution"], 4)
        self.assertIn("+ABCD", r["defining_relation"])
        self.assertIn("+CD", r["alias_sets_main_and_2fi"]["AB"])
        self.assertEqual(r["alias_sets_main_and_2fi"]["A"], [])
        r = self.run_tool("sia.experiment.confounding",
                          {"design": {"A": [-1, -1, 1, 1],
                                      "B": [-1, 1, -1, 1],
                                      "C": [1, -1, -1, 1]}})  # C = A*B
        aliased = [p for p in r["confounded_pairs"] if p["fully_aliased"]]
        self.assertTrue(any(set(p["effects"]) == {"C", "A:B"}
                            for p in aliased))

    def test_preregistration_and_validity(self):
        r = self.run_tool("sia.experiment.preregistration", {
            "title": "Trial", "hypotheses": ["H1: effect > 0"],
            "design": "two-arm RCT", "sample_size": "n=128",
            "analysis_plan": "t-test"})
        digest = hashlib.sha256(
            r["canonical_json"].encode("utf-8")).hexdigest()
        self.assertEqual(r["sha256"], digest)
        self.assertIn("exclusion_criteria", r["missing_recommended_fields"])
        self.assertIn("# Pre-registration: Trial", r["markdown"])
        json.loads(r["canonical_json"])
        r = self.run_tool("sia.experiment.validity_checklist",
                          {"answers": {"random_assignment": True,
                                       "blinding": False,
                                       "powered_sample_size": 0.5,
                                       "nonsense": True}})
        self.assertEqual(r["unknown_items"], ["nonsense"])
        self.assertAlmostEqual(r["overall_score_pct"], 50.0)
        self.assertTrue(r["gaps"])


if __name__ == "__main__":
    unittest.main()
