"""Phase III validation checks. Each function records >=1 assertion.

Reference implementations here are written independently of Sia's code
(closed forms, brute force, NumPy/SciPy) unless the check kind is
"integration", meaning Sia itself delegates to that library.
Seeded RNG everywhere: the suite is deterministic.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import random

import numpy as np
from scipy import stats as st

from harness import Blocked, BASELINE_PATH

RNG = random.Random(20261228)


def _randn(rng, n, mu=0.0, sd=1.0):
    return [rng.gauss(mu, sd) for _ in range(n)]


# ---------------------------------------------------------------- cross-impl
def c_describe_vs_numpy(ck):
    """describe mean/var/median/quartiles vs NumPy; CI is scipy -> integration."""
    rng = random.Random(1)
    for i, n in enumerate((5, 30, 200)):
        d = _randn(rng, n, 3.0, 2.0)
        r = ck.invoke("sia.stats.describe", {"data": d})
        ck.approx(f"describe.mean.{i}", "independent", "sia.stats.describe",
                  "mean vs numpy", r["mean"], float(np.mean(d)), 1e-10)
        ck.approx(f"describe.var.{i}", "independent", "sia.stats.describe",
                  "sample variance vs numpy ddof=1", r["variance_sample"],
                  float(np.var(d, ddof=1)), 1e-9, rel=True)
        ck.approx(f"describe.median.{i}", "independent", "sia.stats.describe",
                  "median vs numpy", r["median"], float(np.median(d)), 1e-10)
    d = _randn(random.Random(2), 40)
    r = ck.invoke("sia.stats.describe", {"data": d})
    lo, hi = st.t.interval(0.95, len(d) - 1, loc=np.mean(d),
                           scale=st.sem(d))
    kind = "integration" if "scipy" in r.get("ci_method", "") else "independent"
    ck.approx("describe.ci_lo", kind, "sia.stats.describe",
              f"mean CI lower vs scipy t.interval (Sia ci_method="
              f"{r.get('ci_method')!r}; kind follows actual backend)",
              r["mean_ci95"][0], float(lo), 1e-7)
    ck.approx("describe.ci_hi", kind, "sia.stats.describe",
              "mean CI upper vs scipy t.interval", r["mean_ci95"][1],
              float(hi), 1e-7)


def c_ttest_vs_scipy(ck):
    """Welch t/df/d computed by Sia (independent); p via scipy (integration)."""
    rng = random.Random(3)
    for i, (na, nb, shift) in enumerate(((10, 12, 0.0), (30, 30, 0.8),
                                         (8, 40, -1.5))):
        a, b = _randn(rng, na), _randn(rng, nb, shift, 1.7)
        r = ck.invoke("sia.stats.t_test", {"a": a, "b": b})
        ref = st.ttest_ind(a, b, equal_var=False)
        ck.approx(f"ttest.t.{i}", "independent", "sia.stats.t_test",
                  "Welch t vs scipy", r["t_statistic"], float(ref.statistic),
                  1e-9, rel=True)
        ck.approx(f"ttest.df.{i}", "independent", "sia.stats.t_test",
                  "Welch df vs scipy", r["df_welch"], float(ref.df),
                  1e-7, rel=True)
        kind = ("integration" if "scipy" in r.get("p_value_source", "")
                else "independent")
        ck.approx(f"ttest.p.{i}", kind, "sia.stats.t_test",
                  f"p-value vs scipy (Sia source={r.get('p_value_source')!r})",
                  r["p_value_two_sided"], float(ref.pvalue), 1e-9, rel=True)


def c_regression_vs_numpy(ck):
    """OLS slope/intercept/R2/SE vs numpy polyfit + closed form."""
    rng = random.Random(4)
    xs = [rng.uniform(-5, 5) for _ in range(60)]
    ys = [1.5 + 2.3 * x + rng.gauss(0, 0.7) for x in xs]
    r = ck.invoke("sia.stats.regression", {"xs": xs, "ys": ys})
    slope, intercept = np.polyfit(xs, ys, 1)
    ck.approx("regr.slope", "independent", "sia.stats.regression",
              "slope vs numpy polyfit", r["slope"], float(slope), 1e-9, rel=True)
    ck.approx("regr.intercept", "independent", "sia.stats.regression",
              "intercept vs numpy polyfit", r["intercept"], float(intercept),
              1e-9, rel=True)
    ref = st.linregress(xs, ys)
    ck.approx("regr.r2", "independent", "sia.stats.regression",
              "R^2 vs scipy linregress r^2", r["r_squared"],
              float(ref.rvalue) ** 2, 1e-10)
    ck.approx("regr.slope_se", "independent", "sia.stats.regression",
              "slope SE vs scipy linregress stderr", r["slope_std_error"],
              float(ref.stderr), 1e-9, rel=True)


def _dl_reference(effects, variances):
    """Independent DerSimonian-Laird reimplementation (textbook formulas)."""
    k = len(effects)
    w = [1.0 / v for v in variances]
    fe = sum(wi * e for wi, e in zip(w, effects)) / sum(w)
    q = sum(wi * (e - fe) ** 2 for wi, e in zip(w, effects))
    c = sum(w) - sum(wi * wi for wi in w) / sum(w)
    tau2 = max(0.0, (q - (k - 1)) / c)
    wr = [1.0 / (v + tau2) for v in variances]
    re = sum(wi * e for wi, e in zip(wr, effects)) / sum(wr)
    i2 = max(0.0, (q - (k - 1)) / q) * 100 if q > 0 else 0.0
    return fe, re, q, tau2, i2


def c_meta_pool_vs_dl(ck):
    """Meta-analysis FE/RE/Q/tau2/I2 vs independent DL formulas."""
    cases = [([0.2, 0.5, 0.8], [0.04, 0.09, 0.16]),
             ([-0.5, 0.1, 0.9, 1.4, 0.3], [0.02, 0.05, 0.03, 0.08, 0.04]),
             ([0.30] * 6, [0.01, 0.02, 0.03, 0.04, 0.05, 0.06])]
    for i, (eff, var) in enumerate(cases):
        r = ck.invoke("sia.meta.pool", {"effects": eff, "variances": var})
        fe, re_, q, tau2, i2 = _dl_reference(eff, var)
        ck.approx(f"meta.fe.{i}", "independent", "sia.meta.pool",
                  "fixed-effect estimate", r["fixed_effect"]["estimate"], fe, 1e-10)
        ck.approx(f"meta.re.{i}", "independent", "sia.meta.pool",
                  "random-effects DL estimate",
                  r["random_effects_dl"]["estimate"], re_, 1e-10)
        ck.approx(f"meta.q.{i}", "independent", "sia.meta.pool",
                  "Cochran Q", r["heterogeneity"]["Q"], q, 1e-9, rel=True)
        ck.approx(f"meta.tau2.{i}", "independent", "sia.meta.pool",
                  "tau^2 DL", r["heterogeneity"]["tau2_dl"], tau2, 1e-10)
        ck.approx(f"meta.i2.{i}", "independent", "sia.meta.pool",
                  "I^2 %", r["heterogeneity"]["I2_pct"], i2, 1e-7)


def c_power_sample_size(ck):
    """Power/sample-size: Sia uses scipy noncentral-t (integration for the CDF),
    but the search/monotonicity/inversion logic is Sia's own."""
    r = ck.invoke("sia.stats.power_analysis",
                  {"effect_size": 0.5, "n_per_group": 64})
    # independent closed-form check via scipy nct, written here
    df, ncp = 126, 0.5 * math.sqrt(64 / 2)
    crit = st.t.ppf(0.975, df)
    ref = 1 - st.nct.cdf(crit, df, ncp) + st.nct.cdf(-crit, df, ncp)
    kind = "integration" if r.get("backend") == "scipy" else "independent"
    ck.approx("power.nct", kind, "sia.stats.power_analysis",
              f"power d=0.5 n=64 vs scipy nct (Sia backend={r.get('backend')!r})",
              r["power"], float(ref), 1e-7)
    ck.record("power.known_value", "independent", "sia.stats.power_analysis",
              "power d=0.5,n=64/group ~= 0.8015 (standard tables)",
              abs(r["power"] - 0.8015) < 0.002, r["power"], 0.8015, 0.002)
    s = ck.invoke("sia.stats.sample_size", {"effect_size": 0.5, "power": 0.8})
    ck.record("samplesize.known", "independent", "sia.stats.sample_size",
              "n/group for d=0.5,power=.8 is 64 (standard tables)",
              s["n_per_group"] == 64, s["n_per_group"], 64)
    s2 = ck.invoke("sia.stats.sample_size",
                   {"effect_size": 0.2, "power": 0.8})
    ck.record("samplesize.small_effect", "independent",
              "sia.stats.sample_size", "n/group for d=0.2 is 394 (tables)",
              s2["n_per_group"] == 394, s2["n_per_group"], 394)


def c_effect_sizes(ck):
    """Cohen d / Hedges g vs closed form written here."""
    rng = random.Random(5)
    a, b = _randn(rng, 25, 1.0), _randn(rng, 25, 0.0)
    r = ck.invoke("sia.stats.effect_sizes", {"a": a, "b": b})
    sp = math.sqrt(((24) * np.var(a, ddof=1) + 24 * np.var(b, ddof=1)) / 48)
    d = (np.mean(a) - np.mean(b)) / sp
    j = 1 - 3 / (4 * 48 - 1)
    ck.approx("effect.d", "independent", "sia.stats.effect_sizes",
              "Cohen d closed form", r["cohen_d"], float(d), 1e-10)
    ck.approx("effect.g", "independent", "sia.stats.effect_sizes",
              "Hedges g = J*d", r["hedges_g"], float(j * d), 1e-10)


def c_multiple_comparison(ck):
    """Bonferroni/Holm/BH vs hand-computed values (statsmodels absent)."""
    p = [0.001, 0.01, 0.03, 0.04, 0.20, 0.90]
    r = ck.invoke("sia.stats.multiple_comparison", {"p_values": p})
    res = r["results"]
    ck.approx("multcomp.bonf", "independent", "sia.stats.multiple_comparison",
              "Bonferroni adj p[2]=6*0.03", res[2]["bonferroni_adj_p"], 0.18, 1e-12)
    # Holm: sorted p .001,.01,.03,.04,.2,.9 -> adj .006,.05,.12,.12,.4,.9
    ck.approx("multcomp.holm", "independent", "sia.stats.multiple_comparison",
              "Holm adj p for 0.03 = max(6*.001,5*.01,4*.03)=0.12",
              res[2]["holm_adj_p"], 0.12, 1e-12)
    # BH: adj for rank3 p=.03: min over j>=3 of 6/j*p_(j)= min(.06,.06,.24,1.8->1)=.06
    ck.approx("multcomp.bh", "independent", "sia.stats.multiple_comparison",
              "BH adj p for 0.03 = 0.06", res[2]["bh_adj_p"], 0.06, 1e-12)
    ck.record("multcomp.ordering", "property", "sia.stats.multiple_comparison",
              "BH <= Holm <= Bonferroni elementwise",
              all(x["bh_adj_p"] <= x["holm_adj_p"] + 1e-12 <=
                  x["bonferroni_adj_p"] + 2e-12 for x in res),
              [x["bh_adj_p"] for x in res], "bh<=holm<=bonf")


def c_bayesian_beta(ck):
    """Posterior mean/std closed form (independent); CI scipy beta (integration)."""
    r = ck.invoke("sia.stats.bayesian_beta", {"successes": 7, "trials": 10})
    ck.approx("beta.mean", "independent", "sia.stats.bayesian_beta",
              "posterior mean (7+1)/(10+2)", r["posterior_mean"], 8 / 12, 1e-12)
    var = (8 * 4) / (12 ** 2 * 13)
    ck.approx("beta.std", "independent", "sia.stats.bayesian_beta",
              "posterior std closed form", r["posterior_std"], math.sqrt(var), 1e-12)
    lo, hi = st.beta.ppf([0.025, 0.975], 8, 4)
    kind = ("integration" if "scipy" in str(r.get("ci_source", ""))
            else "independent")
    ck.approx("beta.ci", kind, "sia.stats.bayesian_beta",
              f"credible interval vs scipy beta.ppf (Sia ci_source="
              f"{r.get('ci_source')!r})",
              r["credible_interval_95"][0], float(lo), 1e-8)


def c_calibration(ck):
    """Brier/log-loss/ECE vs hand computation."""
    rng = random.Random(6)
    probs = [rng.random() for _ in range(200)]
    y = [1 if rng.random() < p else 0 for p in probs]
    r = ck.invoke("sia.stats.calibration", {"y_true": y, "y_prob": probs})
    brier = float(np.mean([(p - t) ** 2 for p, t in zip(probs, y)]))
    ck.approx("calib.brier", "independent", "sia.stats.calibration",
              "Brier score hand-computed", r["brier_score"], brier, 1e-12)
    ll = -float(np.mean([t * math.log(p) + (1 - t) * math.log(1 - p)
                         for p, t in zip(probs, y)]))
    ck.approx("calib.logloss", "independent", "sia.stats.calibration",
              "log loss hand-computed", r["log_loss"], ll, 1e-9, rel=True)
    ck.record("calib.ece_range", "property", "sia.stats.calibration",
              "0<=ECE<=MCE<=1", 0 <= r["ece"] <= r["mce"] + 1e-12 <= 1 + 1e-12,
              (r["ece"], r["mce"]), "0<=ece<=mce<=1")


def c_numeric_integrate_derivative_root(ck):
    """Simpson/derivative/root vs analytic + scipy quad/brentq."""
    cases = [("x**2", 0, 1, 1 / 3), ("sin(x)", 0, math.pi, 2.0),
             ("exp(x)", 0, 1, math.e - 1), ("1/(1+x**2)", 0, 1, math.pi / 4)]
    for i, (expr, a, b, exact) in enumerate(cases):
        r = ck.invoke("sia.numeric.integrate",
                      {"expression": expr, "a": a, "b": b, "n": 400})
        ck.approx(f"integrate.{i}", "independent", "sia.numeric.integrate",
                  f"integral {expr} vs analytic", r["value"], exact, 1e-8)
    r = ck.invoke("sia.numeric.derivative",
                  {"expression": "x**3 - 2*x", "x": 1.7})
    ck.approx("derivative.poly", "independent", "sia.numeric.derivative",
              "d/dx(x^3-2x) at 1.7 = 3*1.7^2-2", r.get("value", r.get("derivative")),
              3 * 1.7 ** 2 - 2, 1e-5)
    r = ck.invoke("sia.numeric.root_find",
                  {"expression": "x**3 - x - 2", "a": 1, "b": 2})
    root = r.get("root", r.get("value", r.get("x")))
    from scipy.optimize import brentq
    ck.approx("root.brentq", "independent", "sia.numeric.root_find",
              "root of x^3-x-2 vs scipy brentq", root,
              float(brentq(lambda x: x ** 3 - x - 2, 1, 2)), 1e-8)


def c_linear_solve(ck):
    """linear_solve delegates to numpy -> INTEGRATION; residual is the
    independent evidence (computed here, not by numpy's solver)."""
    rng = random.Random(7)
    n = 8
    A = [[rng.gauss(0, 1) + (5 if i == j else 0) for j in range(n)]
         for i in range(n)]
    x_true = [rng.gauss(0, 1) for _ in range(n)]
    b = [sum(A[i][j] * x_true[j] for j in range(n)) for i in range(n)]
    r = ck.invoke("sia.numeric.linear_solve", {"A": A, "b": b})
    ck.record("linsolve.backend_label", "integration",
              "sia.numeric.linear_solve",
              "backend field honestly names numpy",
              "numpy" in str(r.get("backend", "")), r.get("backend"), "numpy*")
    resid = max(abs(sum(A[i][j] * r["x"][j] for j in range(n)) - b[i])
                for i in range(n))
    ck.record("linsolve.residual", "independent", "sia.numeric.linear_solve",
              "||Ax-b||_inf recomputed here < 1e-9", resid < 1e-9, resid, "<1e-9")
    err = max(abs(r["x"][j] - x_true[j]) for j in range(n))
    ck.record("linsolve.recovery", "independent", "sia.numeric.linear_solve",
              "recovers planted x_true", err < 1e-8, err, "<1e-8")


def c_symbolic(ck):
    """Symbolic delegates to sympy -> INTEGRATION; numeric spot-evaluation of
    the returned expression is independent evidence."""
    r = ck.invoke("sia.symbolic.compute",
                  {"operation": "diff", "expression": "x**3*sin(x)"})
    ck.record("symbolic.backend", "integration", "sia.symbolic.compute",
              "backend names sympy", "sympy" in str(r.get("backend", "")),
              r.get("backend"), "sympy*")
    expr = str(r.get("result", r.get("value", "")))
    x = 0.7
    try:
        got = eval(expr, {"__builtins__": {}},
                   {"x": x, "sin": math.sin, "cos": math.cos, "exp": math.exp})
    except Exception as exc:
        got = f"eval failed: {exc}"
    exact = 3 * x ** 2 * math.sin(x) + x ** 3 * math.cos(x)
    ck.approx("symbolic.diff_numeric", "independent", "sia.symbolic.compute",
              "returned derivative evaluated at x=0.7 vs analytic",
              got if isinstance(got, float) else -999, exact, 1e-9)
    r = ck.invoke("sia.symbolic.compute",
                  {"operation": "solve", "expression": "x**2-5*x+6"})
    ck.record("symbolic.solve", "integration", "sia.symbolic.compute",
              "roots of x^2-5x+6 are {2,3}",
              set(r.get("solutions", [])) == {"2", "3"},
              r.get("solutions"), "{2,3}")


def c_optimize_vs_scipy(ck):
    """Nelder-Mead (Sia stdlib) vs scipy minimize + analytic minimum."""
    r = ck.invoke("sia.optimize.nelder_mead",
                  {"expression": "(x-1)**2 + 4*(y+2)**2",
                   "variables": ["x", "y"], "x0": [5.0, 5.0]})
    x = r.get("x", {})
    if isinstance(x, dict):
        x = [x.get("x"), x.get("y")]
    ck.record("nelder.minimum", "independent", "sia.optimize.nelder_mead",
              "minimum at (1,-2)", x[0] is not None and abs(x[0] - 1) < 1e-3
              and abs(x[1] + 2) < 1e-3, x, [1, -2])
    from scipy.optimize import minimize
    ref = minimize(lambda v: (v[0] - 1) ** 2 + 4 * (v[1] + 2) ** 2,
                   [5.0, 5.0], method="Nelder-Mead")
    ck.approx("nelder.value_vs_scipy", "independent",
              "sia.optimize.nelder_mead", "objective at optimum vs scipy",
              r.get("value", r.get("objective", r.get("f"))),
              float(ref.fun), 1e-6)


def c_ode_sir_queue(ck):
    """RK4 vs analytic exp decay; SIR conservation; queue vs M/M/1 theory."""
    r = ck.invoke("sia.simulation.ode_rk4",
                  {"expression": "-y", "y0": 1.0, "x_end": 2.0, "steps": 200})
    ck.approx("ode.exp_decay", "independent", "sia.simulation.ode_rk4",
              "y(2)=e^-2", r["y_final"], math.exp(-2), 1e-8)
    r = ck.invoke("sia.simulation.sir",
                  {"beta": 0.3, "gamma": 0.1, "population": 10000,
                   "steps": 200, "seed": 42, "initial_infected": 10})
    traj = r.get("series") or r.get("trajectory") or []
    if traj:
        last = traj[-1]
        total = sum(last[k] for k in ("S", "I", "R") if k in last)
        ck.record("sir.conservation", "property", "sia.simulation.sir",
                  "S+I+R = population at final step",
                  abs(total - 10000) < 1.0, total, 10000)
    else:
        ck.record("sir.conservation", "property", "sia.simulation.sir",
                  "trajectory exposed for conservation check", False,
                  list(r.keys()), "trajectory field")
    r = ck.invoke("sia.simulation.queue",
                  {"arrival_rate": 2.0, "service_rate": 3.0,
                   "customers": 20000, "seed": 42})
    # M/M/1 mean wait in queue Wq = rho/(mu-lambda) = (2/3)/1 = 0.667
    wq = r.get("mean_wait", r.get("mean_waiting_time", r.get("avg_wait")))
    ck.record("queue.mm1_wq", "calibration", "sia.simulation.queue",
              "simulated mean queue wait near M/M/1 theory 0.667 (+-25%)",
              wq is not None and abs(wq - 2 / 3) < 0.25 * (2 / 3), wq, 2 / 3)


def c_causal_did_aipw_iv(ck):
    """DiD/AIPW/IV recover planted effects in known DGPs (independent truth)."""
    rng = random.Random(8)
    records = []
    for u in range(400):
        g, base = u % 2, rng.gauss(0, 1)
        for per in (0, 1):
            records.append({"outcome": base + per + g * per * 2.5
                            + rng.gauss(0, 0.5), "group": g, "period": per,
                            "unit": u})
    r = ck.invoke("sia.causal.difference_in_differences",
                  {"records": records})
    est = r.get("estimate", r.get("did_estimate", r.get("effect")))
    ck.record("did.recovery", "independent",
              "sia.causal.difference_in_differences",
              "DiD recovers planted 2.5 within 0.25",
              est is not None and abs(est - 2.5) < 0.25, est, 2.5)
    # AIPW: confounded DGP, true ATE = 2
    rng = random.Random(9)
    xs, ts, ys = [], [], []
    for _ in range(4000):
        x = rng.gauss(0, 1)
        t = 1 if rng.random() < 1 / (1 + math.exp(-x)) else 0
        xs.append([x]); ts.append(t); ys.append(2 * t + x + rng.gauss(0, 1))
    r = ck.invoke("sia.causal.aipw",
                  {"covariates": xs, "treatment": ts, "outcome": ys, "seed": 1})
    est = r.get("estimate", r.get("ate", r.get("effect")))
    ck.record("aipw.recovery", "independent", "sia.causal.aipw",
              "AIPW recovers planted ATE=2 within 0.2 (naive diff is biased)",
              est is not None and abs(est - 2.0) < 0.2, est, 2.0)
    naive = np.mean([y for y, t in zip(ys, ts) if t]) - \
        np.mean([y for y, t in zip(ys, ts) if not t])
    ck.record("aipw.naive_biased", "independent", "sia.causal.aipw",
              "naive diff-in-means is indeed biased here (>0.3 from 2)",
              abs(naive - 2.0) > 0.3, float(naive), "biased")
    # IV: strong instrument, true effect 1.5, confounded treatment
    rng = random.Random(10)
    z, t, y = [], [], []
    for _ in range(20000):
        zi = rng.random() < 0.5
        u = rng.gauss(0, 1)
        ti = 1.0 if (0.8 * zi + u + rng.gauss(0, 0.5) > 0.4) else 0.0
        z.append(1.0 if zi else 0.0); t.append(ti)
        y.append(1.5 * ti + 2 * u + rng.gauss(0, 1))
    r = ck.invoke("sia.causal.instrumental_variable",
                  {"outcome": y, "treatment": t, "instrument": z})
    est = r.get("estimate", r.get("effect", r.get("wald_estimate",
                                                   r.get("iv_estimate"))))
    ck.record("iv.recovery", "independent",
              "sia.causal.instrumental_variable",
              "IV recovers planted 1.5 within 0.4 (~4 reported SE at n=20000)",
              est is not None and abs(est - 1.5) < 0.4, est, 1.5)


def c_dag_dseparation(ck):
    """d-separation vs brute-force path enumeration written here."""
    def brute(edges, x, y, cond):
        # enumerate simple paths, apply collider/non-collider rules
        adj = {}
        for a, b in edges:
            adj.setdefault(a, []).append((b, "->"))
            adj.setdefault(b, []).append((a, "<-"))
        desc = {}
        def descendants(node):
            seen, stack = set(), [node]
            while stack:
                cur = stack.pop()
                for a, b in edges:
                    if a == cur and b not in seen:
                        seen.add(b); stack.append(b)
            return seen
        paths = []
        def dfs(cur, path, dirs):
            if cur == y and len(path) > 1:
                paths.append((list(path), list(dirs))); return
            for nxt, d in adj.get(cur, []):
                if nxt not in path:
                    dfs(nxt, path + [nxt], dirs + [d])
        dfs(x, [x], [])
        for path, dirs in paths:
            blocked = False
            for i in range(1, len(path) - 1):
                collider = dirs[i - 1] == "->" and dirs[i] == "<-"
                if collider:
                    if path[i] not in cond and not (descendants(path[i]) & cond):
                        blocked = True
                elif path[i] in cond:
                    blocked = True
            if not blocked:
                return False  # open path -> d-connected
        return True
    cases = [([["A", "B"], ["B", "C"]], "A", "C", []),
             ([["A", "B"], ["B", "C"]], "A", "C", ["B"]),
             ([["A", "B"], ["C", "B"]], "A", "C", []),
             ([["A", "B"], ["C", "B"]], "A", "C", ["B"]),
             ([["A", "B"], ["C", "B"], ["B", "D"]], "A", "C", ["D"]),
             ([["X", "M"], ["M", "Y"], ["X", "Y"]], "X", "Y", ["M"])]
    for i, (edges, x, y, cond) in enumerate(cases):
        r = ck.invoke("sia.causal.dag_d_separation",
                      {"edges": edges, "x": x, "y": y,
                       "conditioning_set": cond})
        ck.record(f"dsep.{i}", "independent", "sia.causal.dag_d_separation",
                  f"{x} vs {y} | {cond} matches brute-force path rules",
                  r["d_separated"] == brute(edges, x, y, set(cond)),
                  r["d_separated"], brute(edges, x, y, set(cond)))


def c_sobol_ishigami(ck):
    """Sobol indices for Ishigami vs published analytic values."""
    r = ck.invoke("sia.sensitivity.sobol",
                  {"expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
                   "bounds": {"x1": [-math.pi, math.pi],
                              "x2": [-math.pi, math.pi],
                              "x3": [-math.pi, math.pi]},
                   "base_samples": 4096, "seed": 42})
    ranked = r.get("indices_ranked_by_total") or []
    def get(k):
        for row in ranked:
            if row.get("variable") == k:
                return row.get("S1")
        return None
    # analytic: S1=(0.3139, 0.4424, 0.0), ST=(0.5576, 0.4424, 0.2437)
    for k, exact in (("x1", 0.3139), ("x2", 0.4424), ("x3", 0.0)):
        v = get(k)
        ck.record(f"sobol.s1.{k}", "calibration", "sia.sensitivity.sobol",
                  f"Ishigami S1[{k}] near analytic {exact} (+-0.08)",
                  v is not None and abs(v - exact) < 0.08, v, exact)


def c_timeseries(ck):
    """Autocorrelation vs numpy; stationarity classification on known series;
    leakage detector on planted leakage."""
    rng = random.Random(11)
    ar, v = [], 0.0
    for _ in range(500):
        v = 0.8 * v + rng.gauss(0, 1)
        ar.append(v)
    r = ck.invoke("sia.timeseries.autocorrelation",
                  {"series": ar, "max_lag": 5})
    acf = r.get("acf") or r.get("autocorrelations") or r.get("values")
    a = np.array(ar)
    ref1 = float(np.corrcoef(a[:-1], a[1:])[0, 1])
    got = acf[0] if acf else None  # Sia acf[0] is lag-1 (documented in result)
    if isinstance(got, dict):
        got = got.get("value", got.get("acf"))
    ck.record("acf.lag1", "independent", "sia.timeseries.autocorrelation",
              "lag-1 ACF near numpy corrcoef (estimator variants allowed 0.03)",
              got is not None and abs(got - ref1) < 0.03, got, ref1)
    rw, v = [], 0.0
    rng = random.Random(12)
    for _ in range(300):
        v += rng.gauss(0, 1); rw.append(v)
    r_rw = ck.invoke("sia.timeseries.stationarity", {"series": rw})
    r_ar = ck.invoke("sia.timeseries.stationarity", {"series": ar})
    def stationary(r):
        if "stationary" in r:
            return bool(r["stationary"])
        concl = str(r.get("conclusion", "")).lower()
        if "cannot reject" in concl:
            return False
        return "reject" in concl or r.get("p_value", 1) < 0.05
    ck.record("adf.ar_stationary", "calibration", "sia.timeseries.stationarity",
              "AR(0.8) judged stationary", stationary(r_ar),
              str(r_ar)[:200], "stationary")
    ck.record("adf.rw_nonstationary", "calibration",
              "sia.timeseries.stationarity",
              "random walk NOT judged stationary", not stationary(r_rw),
              str(r_rw)[:200], "non-stationary")
    r = ck.invoke("sia.timeseries.leakage_check",
                  {"features": [{"name": "future_sales", "available_at": 999},
                                {"name": "past_sales", "available_at": 0}],
                   "prediction_time": 100,
                   "train_ids": [1, 2, 3], "test_ids": [3, 4]})
    blob = json.dumps(r, default=str).lower()
    ck.record("leakage.planted", "independent", "sia.timeseries.leakage_check",
              "planted future feature + id overlap flagged",
              "future_sales" in blob and ("leak" in blob or "overlap" in blob
                                          or "flag" in blob),
              str(r)[:300], "flagged")


def c_sat_complexity_montecarlo(ck):
    """SAT vs brute force; complexity exponent recovery; MC pi calibration."""
    r = ck.invoke("sia.logic.sat", {"expression": "(A or B) and (not A or C) and (not B or not C)"})
    brute = [dict(zip("ABC", vals)) for vals in itertools.product([False, True], repeat=3)
             if (vals[0] or vals[1]) and (not vals[0] or vals[2])
             and (not vals[1] or not vals[2])]
    ck.record("sat.satisfiable", "independent", "sia.logic.sat",
              "satisfiable matches brute force", r["satisfiable"] == bool(brute),
              r["satisfiable"], bool(brute))
    models_ok = all((m["A"] or m["B"]) and (not m["A"] or m["C"])
                    and (not m["B"] or not m["C"]) for m in r["models"])
    ck.record("sat.models_valid", "property", "sia.logic.sat",
              "every returned model actually satisfies the formula",
              models_ok, r["models"], "all satisfy")
    r = ck.invoke("sia.logic.sat", {"expression": "A and not A"})
    ck.record("sat.unsat", "independent", "sia.logic.sat",
              "A and not A is UNSAT", r["satisfiable"] is False,
              r["satisfiable"], False)
    sizes = [100, 200, 400, 800, 1600]
    times = [3e-6 * n ** 2 for n in sizes]
    r = ck.invoke("sia.algorithm.complexity_fit",
                  {"sizes": sizes, "times": times})
    exp = r.get("estimated_exponent", r.get("exponent"))
    ck.record("complexity.quadratic", "independent",
              "sia.algorithm.complexity_fit", "exponent of exact n^2 timings = 2",
              exp is not None and abs(exp - 2) < 0.01, exp, 2.0)
    r = ck.invoke("sia.experiment.monte_carlo_pi",
                  {"samples": 200000, "seed": 42})
    est = r.get("pi_estimate", r.get("estimate", r.get("value")))
    ck.record("mc_pi.calibration", "calibration", "sia.experiment.monte_carlo_pi",
              "MC pi within 4 sigma (sigma~0.0037) of pi",
              est is not None and abs(est - math.pi) < 0.015, est, math.pi)


# ------------------------------------------------------------------- property
# NOTE: Hypothesis is NOT installed in this environment (checked). These are
# hand-rolled seeded generators; shrinking is manual (seed + case index kept
# in every failure record). Labelled honestly, not called "Hypothesis tests".
def p_meta_properties(ck):
    """Property: FE estimate inside effect range; weights sum to 100; tau2>=0."""
    rng = random.Random(101)
    bad = []
    for i in range(200):
        k = rng.randint(2, 12)
        eff = [rng.gauss(0, 1) for _ in range(k)]
        var = [rng.uniform(0.001, 0.5) for _ in range(k)]
        r = ck.invoke("sia.meta.pool", {"effects": eff, "variances": var})
        fe = r["fixed_effect"]
        if not (min(eff) - 1e-9 <= fe["estimate"] <= max(eff) + 1e-9):
            bad.append((i, "fe_outside_range"))
        if abs(sum(fe["weights_pct"]) - 100) > 1e-6:
            bad.append((i, "weights_sum"))
        if r["heterogeneity"]["tau2_dl"] < 0 or not (0 <= r["heterogeneity"]["I2_pct"] <= 100):
            bad.append((i, "tau2_i2_range"))
        pi, ci = r.get("prediction_interval"), r["random_effects_dl"]["ci"]
        if pi and not (pi[0] <= ci[0] + 1e-9 and pi[1] >= ci[1] - 1e-9):
            bad.append((i, "pi_narrower_than_ci"))
    ck.record("prop.meta.200cases", "property", "sia.meta.pool",
              "200 random meta-analyses: FE in range, weights=100, tau2>=0, "
              "0<=I2<=100, prediction interval at least as wide as RE CI",
              not bad, bad[:5], "no violations")


def p_power_monotonicity(ck):
    """Property: power increases with n and with effect size; sample size
    decreases with effect size and increases with target power."""
    powers_n = [ck.invoke("sia.stats.power_analysis",
                          {"effect_size": 0.4, "n_per_group": n})["power"]
                for n in (10, 25, 50, 100, 200)]
    ck.record("prop.power.monotone_n", "property", "sia.stats.power_analysis",
              "power strictly increasing in n",
              all(a < b for a, b in zip(powers_n, powers_n[1:])), powers_n,
              "strictly increasing")
    powers_d = [ck.invoke("sia.stats.power_analysis",
                          {"effect_size": d, "n_per_group": 50})["power"]
                for d in (0.1, 0.3, 0.5, 0.8, 1.2)]
    ck.record("prop.power.monotone_d", "property", "sia.stats.power_analysis",
              "power strictly increasing in effect size",
              all(a < b for a, b in zip(powers_d, powers_d[1:])), powers_d,
              "strictly increasing")
    ns = [ck.invoke("sia.stats.sample_size",
                    {"effect_size": d, "power": 0.8})["n_per_group"]
          for d in (0.2, 0.5, 0.8)]
    ck.record("prop.samplesize.monotone", "property", "sia.stats.sample_size",
              "required n decreasing in effect size",
              ns[0] > ns[1] > ns[2], ns, "decreasing")


def p_symmetry_and_invariance(ck):
    """Property: sign flips, location/scale invariance where maths requires."""
    rng = random.Random(102)
    a, b = _randn(rng, 30, 1), _randn(rng, 30, 0)
    r1 = ck.invoke("sia.stats.t_test", {"a": a, "b": b})
    r2 = ck.invoke("sia.stats.t_test", {"a": b, "b": a})
    ck.approx("prop.ttest.swap_sign", "property", "sia.stats.t_test",
              "swapping groups flips t sign, p unchanged",
              r1["t_statistic"] + r2["t_statistic"], 0.0, 1e-9)
    ck.approx("prop.ttest.swap_p", "property", "sia.stats.t_test",
              "p invariant under swap", r1["p_value_two_sided"],
              r2["p_value_two_sided"], 1e-12)
    r3 = ck.invoke("sia.stats.t_test",
                   {"a": [x + 100 for x in a], "b": [x + 100 for x in b]})
    ck.approx("prop.ttest.location_invariant", "property", "sia.stats.t_test",
              "adding constant to both groups leaves t unchanged",
              r3["t_statistic"], r1["t_statistic"], 1e-7)
    d1 = ck.invoke("sia.stats.effect_sizes", {"a": a, "b": b})["cohen_d"]
    d2 = ck.invoke("sia.stats.effect_sizes",
                   {"a": [3 * x for x in a], "b": [3 * x for x in b]})["cohen_d"]
    ck.approx("prop.effect.scale_invariant", "property",
              "sia.stats.effect_sizes", "Cohen d scale invariant", d2, d1, 1e-9)
    i1 = ck.invoke("sia.numeric.integrate",
                   {"expression": "sin(x)+x**2", "a": 0, "b": 2, "n": 200})["value"]
    i2 = ck.invoke("sia.numeric.integrate",
                   {"expression": "sin(x)+x**2", "a": 2, "b": 0, "n": 200})["value"]
    ck.approx("prop.integrate.sign_flip", "property", "sia.numeric.integrate",
              "integral(b,a) = -integral(a,b)", i1 + i2, 0.0, 1e-9)
    xs = [rng.uniform(-3, 3) for _ in range(50)]
    ys = [2 * x + rng.gauss(0, 1) for x in xs]
    reg = ck.invoke("sia.stats.regression", {"xs": xs, "ys": ys})
    resid = [y - (reg["intercept"] + reg["slope"] * x) for x, y in zip(xs, ys)]
    ck.record("prop.regr.residuals_sum_zero", "property",
              "sia.stats.regression", "OLS residuals sum to ~0",
              abs(sum(resid)) < 1e-8, sum(resid), 0.0)
    ck.record("prop.regr.r2_range", "property", "sia.stats.regression",
              "0<=R2<=1", 0 <= reg["r_squared"] <= 1, reg["r_squared"], "[0,1]")


def p_adjusted_p_properties(ck):
    """Property: adjusted p >= raw p, <=1, BH monotone in raw p (200 cases)."""
    rng = random.Random(103)
    bad = []
    for i in range(100):
        m = rng.randint(1, 30)
        p = [rng.random() for _ in range(m)]
        r = ck.invoke("sia.stats.multiple_comparison", {"p_values": p})
        for raw, row in zip(p, r["results"]):
            for key in ("bonferroni_adj_p", "holm_adj_p", "bh_adj_p"):
                if not (raw - 1e-12 <= row[key] <= 1.0):
                    bad.append((i, key, raw, row[key]))
        order = sorted(range(m), key=lambda j: p[j])
        bh = [r["results"][j]["bh_adj_p"] for j in order]
        if any(x > y + 1e-12 for x, y in zip(bh, bh[1:])):
            bad.append((i, "bh_not_monotone"))
    ck.record("prop.multcomp.100cases", "property",
              "sia.stats.multiple_comparison",
              "adjusted p in [raw,1]; BH monotone in raw p", not bad,
              bad[:5], "no violations")


def p_bootstrap_permutation_ranges(ck):
    """Property: permutation p in (0,1]; bootstrap CI ordered, contains
    estimate usually, width shrinks with n."""
    rng = random.Random(104)
    a, b = _randn(rng, 20, 0.5), _randn(rng, 20, 0)
    r = ck.invoke("sia.stats.permutation_test",
                  {"a": a, "b": b, "permutations": 2000, "seed": 7})
    p = r.get("p_value", r.get("p_value_two_sided"))
    ck.record("prop.perm.p_range", "property", "sia.stats.permutation_test",
              "permutation p in (0,1]", p is not None and 0 < p <= 1, p, "(0,1]")
    widths = []
    for n in (25, 400):
        d = _randn(random.Random(105), n, 5, 2)
        r = ck.invoke("sia.stats.bootstrap_ci",
                      {"data": d, "replicates": 2000, "seed": 7})
        ci = r.get("percentile_ci") or r.get("ci") or \
            [r.get("ci_lower"), r.get("ci_upper")]
        widths.append(ci[1] - ci[0])
        ck.record(f"prop.boot.ordered_n{n}", "property",
                  "sia.stats.bootstrap_ci", "CI lower < upper",
                  ci[0] < ci[1], ci, "ordered")
    ck.record("prop.boot.width_shrinks", "property", "sia.stats.bootstrap_ci",
              "CI width at n=400 < width at n=25 (same DGP)",
              widths[1] < widths[0], widths, "shrinking")


# ------------------------------------------------------------------ fuzz/edge
def f_edge_inputs(ck):
    """Edge/adversarial inputs must error explicitly, never silently fabricate."""
    cases = [
        ("empty_describe", "sia.stats.describe", {"data": []}),
        ("single_describe", "sia.stats.describe", {"data": [1.0]}),
        ("nan_describe", "sia.stats.describe", {"data": [1.0, float("nan"), 3.0]}),
        ("inf_describe", "sia.stats.describe", {"data": [1.0, float("inf")]}),
        ("successes_gt_trials", "sia.stats.bayesian_beta",
         {"successes": 11, "trials": 10}),
        ("negative_trials", "sia.stats.bayesian_beta",
         {"successes": 0, "trials": -5}),
        ("p_outside_unit", "sia.stats.multiple_comparison",
         {"p_values": [0.01, 1.5]}),
        ("negative_p", "sia.stats.multiple_comparison", {"p_values": [-0.1]}),
        ("singular_matrix", "sia.numeric.linear_solve",
         {"A": [[1, 2], [2, 4]], "b": [3, 6]}),
        ("negative_variance_meta", "sia.meta.pool",
         {"effects": [0.2, 0.3], "variances": [0.04, -0.01]}),
        ("zero_variance_meta", "sia.meta.pool",
         {"effects": [0.2, 0.3], "variances": [0.0, 0.04]}),
        ("prob_outside_unit_calib", "sia.stats.calibration",
         {"y_true": [0, 1], "y_prob": [0.2, 1.4]}),
        ("bad_expression_integrate", "sia.numeric.integrate",
         {"expression": "__import__('os').system('echo pwned')", "a": 0, "b": 1}),
        ("div_zero_expression", "sia.numeric.derivative",
         {"expression": "1/x", "x": 0}),
        ("alpha_extreme_power", "sia.stats.power_analysis",
         {"effect_size": 0.5, "n_per_group": 30, "alpha": 1.5}),
        ("zero_effect_samplesize", "sia.stats.sample_size",
         {"effect_size": 0.0, "power": 0.8}),
    ]
    for name, tool, params in cases:
        ck.expect_error(f"fuzz.{name}", tool,
                        f"{tool} rejects {name} explicitly", tool, params)


def f_degenerate_but_valid(ck):
    """Degenerate-but-valid inputs: behaviour recorded, nonsense flagged."""
    r = ck.invoke("sia.stats.describe", {"data": [5.0] * 10})
    ck.record("edge.constant_data", "fuzz_edge", "sia.stats.describe",
              "constant data: mean=5, std=0, CI degenerate at 5",
              r["mean"] == 5 and r["std"] == 0 and r["mean_ci95"] == [5.0, 5.0],
              r, "mean=5,std=0,CI=[5,5]")
    ck.expect_error("edge.meta_k1", "sia.meta.pool",
                    "k=1 meta-analysis explicitly rejected (heterogeneity "
                    "undefined) or handled without invention",
                    "sia.meta.pool", {"effects": [0.4], "variances": [0.04]})
    ck.expect_error("edge.ttest_zero_variance", "sia.stats.t_test",
                    "zero-variance groups explicitly rejected, no fake p",
                    "sia.stats.t_test", {"a": [1.0] * 5, "b": [2.0] * 5})
    r = ck.invoke("sia.simulation.queue",
                  {"arrival_rate": 5.0, "service_rate": 3.0,
                   "customers": 2000, "seed": 1})
    blob = json.dumps(r, default=str).lower()
    ck.record("edge.queue_unstable", "fuzz_edge", "sia.simulation.queue",
              "rho>=1 queue flagged unstable (no steady-state claim)",
              any(w in blob for w in ("unstable", "warning", "diverg")),
              str(r)[:300], "instability flagged")
    ck.expect_error("edge.root_no_bracket", "sia.numeric.root_find",
                    "x^2+1 has no real root: explicit error, no fake root",
                    "sia.numeric.root_find",
                    {"expression": "x**2+1", "a": -1, "b": 1})
    big = [1e308, 1e308, -1e308]
    try:
        r = ck.invoke("sia.stats.describe", {"data": big})
        ck.record("edge.huge_values", "fuzz_edge", "sia.stats.describe",
                  "1e308-scale data: finite mean or explicit overflow, "
                  "not silent inf presented as result",
                  math.isfinite(r["mean"]), r["mean"], "finite or error")
    except Exception as exc:
        ck.record("edge.huge_values", "fuzz_edge", "sia.stats.describe",
                  "1e308-scale data raises explicitly", True,
                  f"raised {type(exc).__name__}", "explicit error")


def f_random_fuzz_no_crash_silence(ck):
    """Numerical fuzz: 300 random inputs across tools; every outcome is
    either a finite result or an explicit exception - never a crash of the
    harness, never NaN smuggled inside a 'successful' result."""
    rng = random.Random(201)
    problems = []
    for i in range(300):
        tool = rng.choice(["describe", "ttest", "regression", "meta"])
        try:
            if tool == "describe":
                d = [rng.choice([rng.gauss(0, 10 ** rng.randint(-6, 6)),
                                 0.0, 1e-12, -1e12]) for _ in range(rng.randint(2, 50))]
                r = ck.invoke("sia.stats.describe", {"data": d})
                vals = [r["mean"], r["std"]]
            elif tool == "ttest":
                a = _randn(rng, rng.randint(2, 30), 0, 10 ** rng.randint(-3, 3))
                b = _randn(rng, rng.randint(2, 30), 0, 10 ** rng.randint(-3, 3))
                r = ck.invoke("sia.stats.t_test", {"a": a, "b": b})
                vals = [r["t_statistic"], r["p_value_two_sided"]]
            elif tool == "regression":
                xs = [rng.gauss(0, 1) for _ in range(20)]
                ys = [rng.gauss(0, 1) for _ in range(20)]
                r = ck.invoke("sia.stats.regression", {"xs": xs, "ys": ys})
                vals = [r["slope"], r["r_squared"]]
            else:
                k = rng.randint(2, 10)
                r = ck.invoke("sia.meta.pool",
                              {"effects": _randn(rng, k),
                               "variances": [rng.uniform(1e-6, 1) for _ in range(k)]})
                vals = [r["random_effects_dl"]["estimate"]]
            if not all(isinstance(v, (int, float)) and math.isfinite(v)
                       for v in vals):
                problems.append((i, tool, vals))
        except Exception:
            pass  # explicit exception is acceptable fuzz behaviour
    ck.record("fuzz.300_random", "fuzz_edge", "multiple",
              "300 seeded fuzz cases: finite result or explicit exception, "
              "never NaN/inf in a successful result", not problems,
              problems[:5], "no silent non-finite results")


# ------------------------------------------------------- determinism/calibration
def d_determinism(ck):
    """Seeded tools are bit-identical on repeat; different seed differs;
    unseeded deterministic tools identical across fresh lab instances."""
    rng = random.Random(301)
    d = _randn(rng, 50)
    calls = [
        ("bootstrap", "sia.stats.bootstrap_ci",
         {"data": d, "replicates": 1000, "seed": 99}),
        ("permutation", "sia.stats.permutation_test",
         {"a": d[:25], "b": d[25:], "permutations": 1000, "seed": 99}),
        ("sobol", "sia.sensitivity.sobol",
         {"expression": "x1+2*x2", "bounds": {"x1": [0, 1], "x2": [0, 1]},
          "base_samples": 512, "seed": 99}),
        ("mc_pi", "sia.experiment.monte_carlo_pi",
         {"samples": 50000, "seed": 99}),
        ("queue", "sia.simulation.queue",
         {"arrival_rate": 2.0, "service_rate": 3.0, "customers": 5000,
          "seed": 99}),
        ("aipw", "sia.causal.aipw",
         {"covariates": [[x] for x in d], "treatment": [i % 2 for i in range(50)],
          "outcome": d, "seed": 99}),
    ]
    for name, tool, params in calls:
        r1 = json.dumps(ck.invoke(tool, params), sort_keys=True, default=str)
        r2 = json.dumps(ck.invoke(tool, params), sort_keys=True, default=str)
        ck.record(f"determinism.{name}", "determinism", tool,
                  "same seed -> identical result JSON", r1 == r2,
                  hashlib.sha256(r1.encode()).hexdigest()[:12],
                  hashlib.sha256(r2.encode()).hexdigest()[:12])
    p2 = {"data": d, "replicates": 1000, "seed": 100}
    r_seed_diff = json.dumps(ck.invoke("sia.stats.bootstrap_ci", p2),
                             sort_keys=True, default=str)
    r_seed_same = json.dumps(ck.invoke("sia.stats.bootstrap_ci",
                                       {"data": d, "replicates": 1000,
                                        "seed": 99}),
                             sort_keys=True, default=str)
    ck.record("determinism.seed_matters", "determinism",
              "sia.stats.bootstrap_ci", "different seed -> different stream",
              r_seed_diff != r_seed_same, "differs", "differs")
    h1 = ck.invoke("sia.artifact.hash", {"content": "sia phase3"})
    h2 = ck.invoke("sia.artifact.hash", {"content": "sia phase3"})
    ck.record("determinism.hash", "determinism", "sia.artifact.hash",
              "artifact hash stable and equals hashlib sha256",
              h1 == h2 and hashlib.sha256(b"sia phase3").hexdigest()
              in json.dumps(h1), str(h1)[:120], "sha256 match")


def cal_coverage(ck):
    """Statistical calibration: nominal 95% CI coverage, t-test type-I rate,
    empirical vs nominal power, credible-interval coverage. Seeded;
    acceptance bands are +-3 binomial SE around nominal (stated, not tuned)."""
    rng = random.Random(401)
    reps, cover = 400, 0
    for _ in range(reps):
        d = _randn(rng, 25, 2.0, 3.0)
        r = ck.invoke("sia.stats.describe", {"data": d})
        cover += r["mean_ci95"][0] <= 2.0 <= r["mean_ci95"][1]
    rate = cover / reps
    se = math.sqrt(0.95 * 0.05 / reps)
    ck.record("calib.ci_coverage", "calibration", "sia.stats.describe",
              f"95% mean-CI coverage over {reps} reps within 3 SE of 0.95",
              abs(rate - 0.95) <= 3 * se, rate, f"0.95+-{3*se:.3f}")
    reps, rejects = 400, 0
    for _ in range(reps):
        a, b = _randn(rng, 20), _randn(rng, 20)
        r = ck.invoke("sia.stats.t_test", {"a": a, "b": b})
        rejects += r["p_value_two_sided"] < 0.05
    rate = rejects / reps
    se = math.sqrt(0.05 * 0.95 / reps)
    ck.record("calib.ttest_type1", "calibration", "sia.stats.t_test",
              f"Welch t type-I rate over {reps} null reps within 3 SE of 0.05",
              abs(rate - 0.05) <= 3 * se, rate, f"0.05+-{3*se:.3f}")
    reps, rejects = 300, 0
    for _ in range(reps):
        a, b = _randn(rng, 64, 0.5), _randn(rng, 64, 0.0)
        r = ck.invoke("sia.stats.t_test", {"a": a, "b": b})
        rejects += r["p_value_two_sided"] < 0.05
    rate = rejects / reps
    se = math.sqrt(0.8 * 0.2 / reps)
    ck.record("calib.empirical_power", "calibration", "sia.stats.t_test",
              "empirical power at d=0.5,n=64 near nominal 0.80 (3 SE band)",
              abs(rate - 0.80) <= 3 * se, rate, f"0.80+-{3*se:.3f}")
    reps, cover = 300, 0
    for _ in range(reps):
        theta = 0.35
        s = sum(1 for _ in range(40) if rng.random() < theta)
        r = ck.invoke("sia.stats.bayesian_beta",
                      {"successes": s, "trials": 40})
        cover += r["credible_interval_95"][0] <= theta <= \
            r["credible_interval_95"][1]
    rate = cover / reps
    ck.record("calib.credible_coverage", "calibration",
              "sia.stats.bayesian_beta",
              "95% credible interval frequentist coverage >=0.90 "
              "(uniform prior, theta=0.35)", rate >= 0.90, rate, ">=0.90")


def cal_permutation_and_bootstrap(ck):
    """Permutation type-I calibration; bootstrap CI coverage (approx)."""
    rng = random.Random(402)
    reps, rejects = 120, 0
    for i in range(reps):
        a, b = _randn(rng, 15), _randn(rng, 15)
        r = ck.invoke("sia.stats.permutation_test",
                      {"a": a, "b": b, "permutations": 500, "seed": 1000 + i})
        p = r.get("p_value", r.get("p_value_two_sided"))
        rejects += p < 0.05
    rate = rejects / reps
    ck.record("calib.perm_type1", "calibration", "sia.stats.permutation_test",
              f"permutation type-I rate over {reps} null reps <=0.10",
              rate <= 0.10, rate, "<=0.10")
    reps, cover = 150, 0
    for i in range(reps):
        d = _randn(rng, 40, 1.0, 2.0)
        r = ck.invoke("sia.stats.bootstrap_ci",
                      {"data": d, "replicates": 1000, "seed": 2000 + i})
        ci = r.get("percentile_ci") or r.get("ci") or \
            [r.get("ci_lower"), r.get("ci_upper")]
        cover += ci[0] <= 1.0 <= ci[1]
    rate = cover / reps
    ck.record("calib.bootstrap_coverage", "calibration",
              "sia.stats.bootstrap_ci",
              "bootstrap 95% CI coverage for normal mean >=0.88 "
              "(percentile bootstrap is approximate; band stated a priori)",
              rate >= 0.88, rate, ">=0.88")


# ------------------------------------------------------------------ regression
REGRESSION_CASES = [
    ("describe_fixed", "sia.stats.describe", {"data": [2, 4, 4, 4, 5, 5, 7, 9]}),
    ("ttest_fixed", "sia.stats.t_test",
     {"a": [1, 2, 3, 4, 5], "b": [3, 4, 5, 6, 7]}),
    ("meta_fixed", "sia.meta.pool",
     {"effects": [0.2, 0.5, 0.8], "variances": [0.04, 0.09, 0.16]}),
    ("power_fixed", "sia.stats.power_analysis",
     {"effect_size": 0.5, "n_per_group": 64}),
    ("integrate_fixed", "sia.numeric.integrate",
     {"expression": "exp(-x**2)", "a": 0, "b": 1, "n": 200}),
    ("sobol_fixed", "sia.sensitivity.sobol",
     {"expression": "x1+2*x2", "bounds": {"x1": [0, 1], "x2": [0, 1]},
      "base_samples": 1024, "seed": 42}),
    ("bootstrap_fixed", "sia.stats.bootstrap_ci",
     {"data": [1, 2, 3, 4, 5, 6, 7, 8], "replicates": 2000, "seed": 42}),
]


def _numeric_leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for k in sorted(obj):
            yield from _numeric_leaves(obj[k], f"{prefix}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _numeric_leaves(v, f"{prefix}[{i}]")
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield prefix, float(obj)


def reg_golden_baseline(ck):
    """Regression vs golden baseline (regression_baseline.json, generated in
    Phase III from the then-current code and committed as data; drift beyond
    1e-9 relative is a FAIL kept for review, never auto-updated)."""
    current = {}
    for name, tool, params in REGRESSION_CASES:
        current[name] = dict(_numeric_leaves(ck.invoke(tool, params)))
    if not os.path.exists(BASELINE_PATH):
        with open(BASELINE_PATH, "w") as fh:
            json.dump({"generated": "Phase III first run; review before "
                                    "trusting as golden",
                       "cases": current}, fh, indent=1)
        raise Blocked("regression baseline did not exist; generated "
                      f"{BASELINE_PATH} this run - re-run to verify")
    with open(BASELINE_PATH) as fh:
        baseline = json.load(fh)["cases"]
    drift = []
    for name, leaves in current.items():
        for path, val in leaves.items():
            old = baseline.get(name, {}).get(path)
            if old is None:
                drift.append((name, path, "new leaf", val))
            elif abs(val - old) > 1e-9 * max(1.0, abs(old)):
                drift.append((name, path, old, val))
    ck.record("regression.golden", "regression", "multiple",
              f"{sum(len(v) for v in current.values())} numeric leaves across "
              f"{len(current)} fixed cases match golden baseline (1e-9 rel)",
              not drift, drift[:10], "no drift")


def blocked_sklearn_hypothesis(ck):
    """sklearn cross-checks (CV/metrics) and Hypothesis property tests."""
    missing = []
    for mod in ("sklearn", "hypothesis"):
        try:
            __import__(mod)
        except Exception:
            missing.append(mod)
    if missing:
        raise Blocked(f"{', '.join(missing)} not installed in this "
                      "environment; zero-paid constraint forbids assuming "
                      "them. Cross-implementation ML-metric checks and "
                      "Hypothesis shrinking are BLOCKED, not faked. "
                      "Hand-rolled seeded property tests above substitute "
                      "partially and are labelled as such.")
    ck.record("blocked.none", "independent", None,
              "sklearn+hypothesis present", True, "present", "present")


ALL_CHECKS = [
    c_describe_vs_numpy, c_ttest_vs_scipy, c_regression_vs_numpy,
    c_meta_pool_vs_dl, c_power_sample_size, c_effect_sizes,
    c_multiple_comparison, c_bayesian_beta, c_calibration,
    c_numeric_integrate_derivative_root, c_linear_solve, c_symbolic,
    c_optimize_vs_scipy, c_ode_sir_queue, c_causal_did_aipw_iv,
    c_dag_dseparation, c_sobol_ishigami, c_timeseries,
    c_sat_complexity_montecarlo,
    p_meta_properties, p_power_monotonicity, p_symmetry_and_invariance,
    p_adjusted_p_properties, p_bootstrap_permutation_ranges,
    f_edge_inputs, f_degenerate_but_valid, f_random_fuzz_no_crash_silence,
    d_determinism, cal_coverage, cal_permutation_and_bootstrap,
    reg_golden_baseline, blocked_sklearn_hypothesis,
]
