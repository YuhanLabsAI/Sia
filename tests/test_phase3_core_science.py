"""Phase III core-science tests: log-space p-values, meta-analysis
estimators vs published metafor BCG values, Sobol vs analytic indices,
and degenerate/invalid-input behaviour of the estimators.

Reference values: Viechtbauer (2010) / metafor project BCG worked
example (Colditz et al. 1994 data): REML tau2=0.3132 (SE 0.1664),
estimate -0.7145 (SE 0.1798), I2=92.22%, H2=12.86, Q(df=12)=152.2330;
DL tau2=0.3088, estimate -0.7141 (SE 0.1787), I2=92.12%, H2=12.69;
meta-regression on ablat (REML): tau2=0.0764, intercept 0.2515
(SE 0.2491), slope -0.0291 (SE 0.0072), QE(df=11)=30.7331,
QM(df=1)=16.3571, I2=68.39%, R2=75.62%.
Ishigami analytic Sobol indices: S1=(0.3139,0.4424,0),
ST=(0.5576,0.4424,0.2437), S13=0.2437.
Run: PYTHONPATH=src python -m unittest tests.test_phase3_core_science -v
"""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab, numerics as N  # noqa: E402
from sia.errors import ValidationError, ExecutionError  # noqa: E402

try:
    from scipy import stats as _sstats
except Exception:  # pragma: no cover
    _sstats = None

# BCG trials: (tpos, tneg, cpos, cneg, ablat) -- metafor dat.bcg
BCG = [(4, 119, 11, 128, 44), (6, 300, 29, 274, 55), (3, 228, 11, 209, 42),
       (62, 13536, 248, 12619, 52), (33, 5036, 47, 5761, 13),
       (180, 1361, 372, 1079, 44), (8, 2537, 10, 619, 19),
       (505, 87886, 499, 87892, 13), (29, 7470, 45, 7232, 27),
       (17, 1699, 65, 1600, 42), (186, 50448, 141, 27197, 18),
       (5, 2493, 3, 2338, 33), (27, 16886, 29, 17825, 33)]


def bcg_yi_vi():
    yi, vi = [], []
    for a, b, c, d, _ in BCG:
        yi.append(math.log((a / (a + b)) / (c / (c + d))))
        vi.append(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d))
    return yi, vi


class LabCase(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab()

    def run_tool(self, tool_id, params=None):
        return self.lab.invoke(tool_id, params or {})["result"]


class TestLogPValues(unittest.TestCase):
    def test_old_defect_reproduced_and_fixed(self):
        import statistics
        # the historical formula cancels to exactly 0.0
        self.assertEqual(2 * (1 - statistics.NormalDist().cdf(10.0)), 0.0)
        p = N.two_sided_p_from_z(10.0)
        self.assertGreater(p, 0.0)
        self.assertAlmostEqual(math.log(p), N.log_two_sided_p_from_z(10.0),
                               places=12)

    def test_extreme_tails_finite_log(self):
        for z in (20, 40, 100, 1000):
            self.assertTrue(math.isfinite(N.log_two_sided_p_from_z(z)))
        self.assertEqual(N.two_sided_p_from_z(40), 0.0)  # underflow only
        self.assertAlmostEqual(N.log_two_sided_p_from_z(40),
                               -803.915, delta=0.01)
        self.assertTrue(math.isfinite(N.log_t_sf(1e6, 1)))
        self.assertTrue(math.isfinite(N.log_chi2_sf(5000, 100)))
        self.assertTrue(math.isfinite(N.log_f_sf(1e8, 3, 20)))

    def test_invalid_and_limits(self):
        with self.assertRaises(ValueError):
            N.log_norm_sf(float("nan"))
        with self.assertRaises(ValueError):
            N.log_t_sf(1.0, 0)
        with self.assertRaises(ValueError):
            N.log_chi2_sf(1.0, -2)
        self.assertEqual(N.norm_sf(math.inf), 0.0)
        self.assertEqual(N.norm_sf(-math.inf), 1.0)
        self.assertEqual(N.t_sf(0.0, 5), 0.5)
        self.assertEqual(N.chi2_sf(0.0, 3), 1.0)

    @unittest.skipIf(_sstats is None, "scipy unavailable")
    def test_vs_scipy_grid(self):
        for z in (0, 0.5, 1.96, 3, 5, 8.3, 10, 20, 37):
            self.assertAlmostEqual(N.log_norm_sf(z),
                                   float(_sstats.norm.logsf(z)), delta=1e-9)
        for t, df in [(0, 5), (2, 10), (10, 5), (100, 3), (30, 1000),
                      (-3, 7)]:
            self.assertAlmostEqual(N.log_t_sf(t, df),
                                   float(_sstats.t.logsf(t, df)), delta=1e-9)
        for x, df in [(0.1, 3), (10, 3), (100, 10), (1000, 5)]:
            self.assertAlmostEqual(N.log_chi2_sf(x, df),
                                   float(_sstats.chi2.logsf(x, df)),
                                   delta=1e-9)
        for f, d1, d2 in [(1, 3, 20), (10, 3, 20), (1000, 5, 50)]:
            self.assertAlmostEqual(N.log_f_sf(f, d1, d2),
                                   float(_sstats.f.logsf(f, d1, d2)),
                                   delta=1e-9)


class TestMetaBCG(LabCase):
    def test_reml_matches_metafor_published(self):
        yi, vi = bcg_yi_vi()
        r = self.run_tool("sia.meta.pool",
                          {"effects": yi, "variances": vi, "method": "REML"})
        re_ = r["random_effects"]
        self.assertAlmostEqual(re_["tau2"], 0.3132, delta=5e-4)
        self.assertAlmostEqual(re_["tau2_se"], 0.1664, delta=5e-4)
        self.assertAlmostEqual(re_["estimate"], -0.7145, delta=5e-4)
        self.assertAlmostEqual(re_["se"], 0.1798, delta=5e-4)
        self.assertAlmostEqual(re_["I2_pct"], 92.22, delta=0.05)
        self.assertAlmostEqual(re_["H2"], 12.86, delta=0.05)
        self.assertAlmostEqual(r["heterogeneity"]["Q"], 152.2330, delta=1e-3)
        self.assertLess(r["heterogeneity"]["Q_log_p_value"], -50)
        # metafor predict() PI (z) on RR scale: 0.15 to 1.55
        pi = r["prediction_intervals"]["pi_z"]
        self.assertAlmostEqual(math.exp(pi[0]), 0.15, delta=0.01)
        self.assertAlmostEqual(math.exp(pi[1]), 1.55, delta=0.01)

    def test_dl_matches_metafor_published(self):
        yi, vi = bcg_yi_vi()
        r = self.run_tool("sia.meta.pool",
                          {"effects": yi, "variances": vi, "method": "DL"})
        dl = r["random_effects_dl"]
        self.assertAlmostEqual(dl["tau2"], 0.3088, delta=5e-4)
        self.assertAlmostEqual(dl["estimate"], -0.7141, delta=5e-4)
        self.assertAlmostEqual(dl["se"], 0.1787, delta=5e-4)
        self.assertAlmostEqual(dl["I2_pct"], 92.12, delta=0.05)
        self.assertAlmostEqual(r["fixed_effect"]["estimate"], -0.4303,
                               delta=5e-4)

    def test_all_estimators_reported_and_ordered_sanely(self):
        yi, vi = bcg_yi_vi()
        r = self.run_tool("sia.meta.pool", {"effects": yi, "variances": vi})
        est = r["estimators"]
        self.assertEqual(set(est), {"FE", "DL", "PM", "ML", "REML"})
        # ML tau2 <= REML tau2 on this dataset; PM close to REML
        self.assertLessEqual(est["ML"]["tau2"], est["REML"]["tau2"])
        self.assertAlmostEqual(est["PM"]["tau2"], 0.3181, delta=2e-3)
        # Hartung-Knapp SE >= model SE here (q > 1), t df = k-1
        hk = est["REML"]["hartung_knapp"]
        self.assertGreater(hk["se"], est["REML"]["se"])
        self.assertEqual(hk["df"], 12)

    def test_meta_regression_ablat_matches_metafor(self):
        yi, vi = bcg_yi_vi()
        r = self.run_tool("sia.meta.meta_regression", {
            "effects": yi, "variances": vi,
            "moderator": [row[4] for row in BCG],
            "moderator_name": "ablat", "method": "REML"})
        self.assertAlmostEqual(r["tau2_residual"], 0.0764, delta=1e-3)
        coefs = {c["term"]: c for c in r["coefficients"]}
        self.assertAlmostEqual(coefs["intercept"]["estimate"], 0.2515,
                               delta=1e-3)
        self.assertAlmostEqual(coefs["ablat"]["estimate"], -0.0291,
                               delta=1e-3)
        self.assertAlmostEqual(coefs["ablat"]["se"], 0.0072, delta=5e-4)
        self.assertAlmostEqual(r["Q_residual"], 30.7331, delta=1e-3)
        # 16.3582 measured; published 16.3571 (their tau2 printed rounded)
        self.assertAlmostEqual(r["QM_test_of_moderators"]["QM"], 16.3571,
                               delta=0.01)
        self.assertAlmostEqual(r["I2_residual_pct"], 68.39, delta=0.1)
        self.assertAlmostEqual(r["R2_analog_pct"], 75.62, delta=0.5)

    def test_homogeneous_boundary_tau2_zero_all_estimators(self):
        r = self.run_tool("sia.meta.pool", {
            "effects": [0.5, 0.51, 0.49, 0.5], "variances": [0.04] * 4})
        for m, block in r["estimators"].items():
            self.assertEqual(block["tau2"], 0.0, m)

    def test_influence_and_publication_bias(self):
        yi, vi = bcg_yi_vi()
        r = self.run_tool("sia.meta.leave_one_out",
                          {"effects": yi, "variances": vi})
        diag = r["influence_diagnostics"]["studies"]
        self.assertEqual(len(diag), 13)
        self.assertTrue(all(d["cooks_distance"] >= 0 for d in diag))
        self.assertTrue(all(0 <= d["hat"] < 1 for d in diag))
        f = self.run_tool("sia.meta.funnel_plot",
                          {"effects": yi, "variances": vi})
        pb = f["publication_bias"]
        self.assertAlmostEqual(pb["egger"]["p_value"], 0.1887, delta=1e-3)
        self.assertIn("trim_and_fill", pb)
        self.assertGreater(pb["rosenthal_failsafe_n"], 0)

    def test_trim_fill_recovers_direction_on_asymmetric(self):
        sei = [0.05] * 5 + [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5]
        yi = [0.3, 0.28, 0.32, 0.29, 0.31] + [0.3 + 1.5 * s
                                               for s in sei[5:]]
        f = self.run_tool("sia.meta.funnel_plot", {
            "effects": yi, "variances": [s * s for s in sei]})
        tf = f["publication_bias"]["trim_and_fill"]
        self.assertGreaterEqual(tf["k0_imputed"], 1)
        self.assertLess(tf["adjusted_estimate"],
                        f["publication_bias"]["pooled_estimate"] + 0.05)

    def test_multilevel_recovers_variance_components(self):
        rng = random.Random(7)
        yi, vi, cl = [], [], []
        for c in range(20):
            bc = rng.gauss(0, 0.5)          # tau2_between = 0.25
            for _ in range(4):
                yi.append(0.5 + bc + rng.gauss(0, 0.3)
                          + rng.gauss(0, 0.2))   # tau2_within = 0.09
                vi.append(0.04)
                cl.append(f"c{c}")
        r = self.run_tool("sia.meta.pool", {"effects": yi, "variances": vi,
                                            "clusters": cl})
        ml = r["multilevel_three_level"]
        self.assertAlmostEqual(ml["tau2_between_cluster"], 0.25, delta=0.15)
        self.assertAlmostEqual(ml["tau2_within_cluster"], 0.09, delta=0.08)
        self.assertAlmostEqual(ml["beta"][0], 0.5, delta=0.3)


class TestSobolAnalytic(LabCase):
    def test_ishigami_halton_and_second_order(self):
        pi = math.pi
        r = self.run_tool("sia.sensitivity.sobol", {
            "expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
            "bounds": {"x1": [-pi, pi], "x2": [-pi, pi], "x3": [-pi, pi]},
            "base_samples": 8192, "seed": 2, "bootstrap": 50,
            "sampling": "halton", "calc_second_order": True})
        idx = {x["variable"]: x for x in r["indices_ranked_by_total"]}
        self.assertAlmostEqual(idx["x1"]["S1"], 0.3139, delta=0.02)
        self.assertAlmostEqual(idx["x2"]["S1"], 0.4424, delta=0.02)
        self.assertAlmostEqual(idx["x3"]["S1"], 0.0, delta=0.02)
        self.assertAlmostEqual(idx["x1"]["ST"], 0.5576, delta=0.02)
        self.assertAlmostEqual(idx["x3"]["ST"], 0.2437, delta=0.02)
        self.assertAlmostEqual(
            r["S2_second_order_raw_unclipped"]["x1:x3"], 0.2437, delta=0.03)
        self.assertIsNotNone(idx["x1"]["S1_sampling_se"])
        self.assertEqual(len(r["convergence_nested_prefixes"]), 3)

    def test_sobol_g_function_analytic(self):
        # g(x)=prod (|4xi-2|+ai)/(1+ai), a=(0,1,4.5); Di=1/(3(1+ai)^2)
        a = [0, 1, 4.5]
        Di = [1 / (3 * (1 + v) ** 2) for v in a]
        D = 1.0
        for d in Di:
            D *= 1 + d
        D -= 1
        expr = ("(abs(4*x1-2)+0)/1 * (abs(4*x2-2)+1)/2 "
                "* (abs(4*x3-2)+4.5)/5.5")
        r = self.run_tool("sia.sensitivity.sobol", {
            "expression": expr,
            "bounds": {"x1": [0, 1], "x2": [0, 1], "x3": [0, 1]},
            "base_samples": 16384, "seed": 3, "bootstrap": 0,
            "sampling": "halton"})
        idx = {x["variable"]: x for x in r["indices_ranked_by_total"]}
        for j, v in enumerate(("x1", "x2", "x3")):
            self.assertAlmostEqual(idx[v]["S1"], Di[j] / D, delta=0.02)

    def test_raw_unclipped_negative_preserved(self):
        pi = math.pi
        r = self.run_tool("sia.sensitivity.sobol", {
            "expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
            "bounds": {"x1": [-pi, pi], "x2": [-pi, pi], "x3": [-pi, pi]},
            "base_samples": 8192, "seed": 2, "bootstrap": 0})
        idx = {x["variable"]: x for x in r["indices_ranked_by_total"]}
        self.assertTrue(idx["x3"]["raw_unclipped"])
        self.assertLess(idx["x3"]["S1"], 0.02)  # noise around 0, unclipped


class TestDegenerateInputs(LabCase):
    def test_effect_sizes_zero_variance_structured_error(self):
        with self.assertRaises(ExecutionError):
            self.run_tool("sia.stats.effect_sizes",
                          {"a": [1, 1, 1], "b": [2, 2, 2]})

    def test_nan_rejected_not_propagated(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.stats.describe",
                          {"data": [1.0, float("nan"), 3.0]})

    def test_bayesian_prior_must_be_proper(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.stats.bayesian_beta", {
                "successes": 0, "trials": 10,
                "prior_alpha": 0, "prior_beta": 1})
        r = self.run_tool("sia.stats.bayesian_beta",
                          {"successes": 3, "trials": 10})
        lo, hi = r["credible_interval_95"]
        self.assertTrue(0 < lo < r["posterior_mean"] < hi < 1)

    def test_integrate_endpoint_singularity(self):
        r = self.run_tool("sia.numeric.integrate",
                          {"expression": "1/sqrt(x)", "a": 0, "b": 1})
        self.assertAlmostEqual(r["value"], 2.0, delta=1e-6)
        r = self.run_tool("sia.numeric.integrate",
                          {"expression": "log(x)", "a": 0, "b": 1})
        self.assertAlmostEqual(r["value"], -1.0, delta=1e-9)

    def test_derivative_kink_flagged(self):
        r = self.run_tool("sia.numeric.derivative",
                          {"expression": "abs(x)", "x": 0})
        self.assertTrue(r["possibly_nondifferentiable"])
        self.assertAlmostEqual(r["left_derivative"], -1.0, delta=1e-6)
        self.assertAlmostEqual(r["right_derivative"], 1.0, delta=1e-6)

    def test_ode_stiff_instability_flagged(self):
        r = self.run_tool("sia.simulation.ode_rk4", {
            "expression": "-100*y", "y0": 1, "x0": 0, "x_end": 1,
            "steps": 10})
        self.assertIsNotNone(r["stability_warning"])
        r = self.run_tool("sia.simulation.ode_rk4", {
            "expression": "-y", "y0": 1, "x0": 0, "x_end": 1, "steps": 100})
        self.assertAlmostEqual(r["y_final"], math.exp(-1), delta=1e-8)
        self.assertIsNone(r["stability_warning"])

    def test_stationarity_constant_series(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.timeseries.stationarity",
                          {"series": [1.0] * 20})

    def test_propensity_separation_warning(self):
        r = self.run_tool("sia.causal.propensity", {
            "covariates": [[0], [1], [2], [3]], "treatment": [0, 0, 1, 1],
            "outcome": [1, 2, 3, 4]})
        self.assertIsNotNone(
            r["propensity_model"]["separation_warning"])

    def test_t_test_extreme_log_p(self):
        r = self.run_tool("sia.stats.t_test", {
            "a": [0, 0.001] * 50, "b": [10, 10.001] * 50})
        self.assertEqual(r["p_value_two_sided"], 0.0)  # underflow
        self.assertTrue(r["p_value_underflow"])
        self.assertLess(r["log_p_value_two_sided"], -1000)

    def test_uncertainty_validation_and_heavy_tail(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.uncertainty.monte_carlo", {
                "expression": "x", "samples": 1000,
                "inputs": {"x": {"dist": "normal", "mean": 0, "std": -1}}})
        r = self.run_tool("sia.uncertainty.monte_carlo", {
            "expression": "x/y", "samples": 1000, "seed": 42,
            "inputs": {"x": {"dist": "normal", "mean": 0, "std": 1},
                       "y": {"dist": "normal", "mean": 0, "std": 1}}})
        self.assertIsNotNone(r["heavy_tail_warning"])
        self.assertGreater(r["mean_mc_se"], 0)


if __name__ == "__main__":
    unittest.main()
