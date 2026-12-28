#!/usr/bin/env python3
"""Track B algorithm-correctness spot-verification (fresh seeds, zero cost).

Independent references: hand formulas, SciPy noncentral-t computed here,
published Ishigami analytic indices, known DGP effects (synthetic, labeled),
sealed-evaluation tamper cases. Fresh seeds differ from benchmark seeds so
this is not a rerun of the shipped fixtures.
"""
import hashlib
import json
import math
import os
import platform
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

lab = SiaLab(root=ROOT)
checks = []


def record(name, sia_value, reference, tolerance, detail=None):
    err = abs(sia_value - reference) if isinstance(sia_value, (int, float)) else None
    checks.append({"check": name, "sia_value": sia_value, "reference": reference,
                   "abs_error": err, "tolerance": tolerance,
                   "passed": (err is not None and err <= tolerance),
                   "detail": detail or {}})


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t


# 1. Meta-analysis pooling vs hand calculation (new fixture)
effects, ses = [0.12, -0.05, 0.44, 0.31, 0.02], [0.08, 0.15, 0.11, 0.20, 0.06]
w = [1 / s ** 2 for s in ses]
mu_fe = sum(a * b for a, b in zip(w, effects)) / sum(w)
Q = sum(a * (y - mu_fe) ** 2 for a, y in zip(w, effects))
C = sum(w) - sum(a * a for a in w) / sum(w)
tau2 = max(0.0, (Q - 4) / C)
wr = [1 / (s ** 2 + tau2) for s in ses]
mu_re = sum(a * b for a, b in zip(wr, effects)) / sum(wr)
r, dt = timed(lambda: lab.invoke("sia.meta.pool", {"effects": effects,
                                                   "standard_errors": ses})["result"])
record("meta.pool FE estimate vs hand", r["fixed_effect"]["estimate"], mu_fe, 1e-12,
       {"seconds": dt})
record("meta.pool Q vs hand", r["heterogeneity"]["Q"], Q, 1e-12)
record("meta.pool tau2_DL vs hand", r["heterogeneity"]["tau2_dl"], tau2, 1e-12)
record("meta.pool RE_DL estimate vs hand", r["random_effects_dl"]["estimate"], mu_re, 1e-12)
record("meta.pool I2 vs hand", r["heterogeneity"]["I2_pct"],
       max(0.0, (Q - 4) / Q) * 100, 1e-9)

# 2. Power vs independent SciPy noncentral-t + known textbook value
from scipy import stats as _st  # noqa: E402
for d, n in [(0.5, 64), (0.2, 100), (0.8, 26), (0.0, 50)]:
    df = 2 * n - 2
    ncp = d * math.sqrt(n / 2)
    crit = _st.t.ppf(0.975, df)
    ref = float(_st.nct.sf(crit, df, ncp) + _st.nct.cdf(-crit, df, ncp))
    r, dt = timed(lambda d=d, n=n: lab.invoke(
        "sia.stats.power_analysis", {"effect_size": d, "n_per_group": n})["result"])
    record(f"power d={d} n={n}/group vs scipy nct (independent)",
           r["power"], ref, 1e-6, {"seconds": dt, "method_reported": r["method"]})
r = lab.invoke("sia.stats.power_analysis",
               {"effect_size": 0.5, "n_per_group": 64})["result"]
record("power d=0.5 n=64 vs published 0.8015 (Cohen/G*Power convention)",
       r["power"], 0.8015, 5e-4)
ss = lab.invoke("sia.stats.sample_size",
                {"effect_size": 0.5, "power": 0.8})["result"]
record("sample_size d=0.5 power=0.8 n/group vs known 64",
       ss["n_per_group"], 64, 0, {"achieved_power": ss["achieved_power"]})

# 3. Sobol vs Ishigami analytic indices (fresh seed; two sample sizes)
S1 = {"x1": 0.31390519, "x2": 0.44241114, "x3": 0.0}
ST = {"x1": 0.55764855, "x2": 0.44241114, "x3": 0.24368367}
for base, seed in [(4096, 12345), (16384, 12345)]:
    r, dt = timed(lambda base=base: lab.invoke("sia.sensitivity.sobol", {
        "expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
        "bounds": {v: [-math.pi, math.pi] for v in ("x1", "x2", "x3")},
        "base_samples": base, "seed": seed})["result"])
    got = {row["variable"]: row for row in r["indices_ranked_by_total"]}
    worst = 0.0
    for v in S1:
        for kind, refd in (("S1", S1), ("ST", ST)):
            err = abs(got[v][kind] - refd[v])
            worst = max(worst, err)
            record(f"sobol Ishigami {kind}({v}) base={base} seed={seed}",
                   got[v][kind], refd[v], 0.08 if base == 4096 else 0.04,
                   {"seconds": dt, "model_evaluations": r.get("model_evaluations")})
    record(f"sobol Ishigami worst-index error base={base}", worst, 0.0,
           0.08 if base == 4096 else 0.04)

# 4. Causal estimators on known-effect synthetic data, 3 fresh seeds each
for seed in (777001, 777002, 777003):
    rng = random.Random(seed)
    records = []
    for u in range(400):
        g, base = u % 2, rng.gauss(0, 1)
        for per in (0, 1):
            records.append({"outcome": base + per + g * per * 2.5 + rng.gauss(0, 0.5),
                            "group": g, "period": per, "unit": u})
    r, dt = timed(lambda: lab.invoke(
        "sia.causal.difference_in_differences", {"records": records})["result"])
    record(f"DiD known ATT=2.5 seed={seed} (SYNTHETIC)", r["estimate"], 2.5, 0.35,
           {"ci": r["ci"], "ci_contains_truth": r["ci"][0] <= 2.5 <= r["ci"][1],
            "se": r["se"], "seconds": dt})

for seed in (888001, 888002, 888003):
    rng = random.Random(seed)
    z_list, d_list, y_list = [], [], []
    for _ in range(8000):
        z, u = rng.randint(0, 1), rng.gauss(0, 1)
        d = 1 if 1.5 * z + u > 0 else 0
        z_list.append(z); d_list.append(d)
        y_list.append(3.0 * d + 2.0 * u + rng.gauss(0, 1))
    r, dt = timed(lambda: lab.invoke("sia.causal.instrumental_variable", {
        "outcome": y_list, "treatment": d_list, "instrument": z_list})["result"])
    record(f"IV known effect=3.0 seed={seed} (SYNTHETIC; LATE under DGP)",
           r["estimate"], 3.0, 0.5,
           {"ci": r["ci"], "ci_contains_truth": r["ci"][0] <= 3.0 <= r["ci"][1],
            "first_stage_F": r["first_stage"]["F"], "seconds": dt})

for seed in (999001, 999002, 999003):
    rng = random.Random(seed)
    xs, ts, ys = [], [], []
    for _ in range(4000):
        x = rng.gauss(0, 1)
        t = 1 if rng.random() < 1 / (1 + math.exp(-x)) else 0
        xs.append([x]); ts.append(t); ys.append(2.0 * t + x + rng.gauss(0, 1))
    naive = (sum(y for t, y in zip(ts, ys) if t == 1) / sum(ts)
             - sum(y for t, y in zip(ts, ys) if t == 0) / (len(ts) - sum(ts)))
    r, dt = timed(lambda: lab.invoke("sia.causal.aipw", {
        "covariates": xs, "treatment": ts, "outcome": ys, "seed": 42})["result"])
    record(f"AIPW known ATE=2.0 seed={seed} (SYNTHETIC, confounded)",
           r["estimate"], 2.0, 0.25,
           {"ci": r["ci"], "ci_contains_truth": r["ci"][0] <= 2.0 <= r["ci"][1],
            "naive_diff_in_means": naive, "naive_abs_error": abs(naive - 2.0),
            "seconds": dt})

# 5. Sealed evaluation: intact control + 3 tamper types + refusal path
evaluator = {"id": "trackb-eval", "metric": "mse", "direction": "lower",
             "description": "tamper spot-check", "version": "1"}
dataset = {"id": "trackb-ds", "records": [{"id": i, "v": float(i)} for i in range(5)],
           "targets": [1.0, 2.0, 3.0]}
manifest = lab.invoke("sia.sealed.seal", {
    "evaluator": evaluator, "dataset": dataset, "seal_id": "trackb-tamper",
    "sealed_at": 1767000000,
    "split": {"dev_ids": [0, 1], "final_ids": [2, 3, 4]}})["result"]["manifest"]


def verify(ev, ds, man=None):
    return lab.invoke("sia.sealed.verify", {
        "manifest": man or manifest, "evaluator": ev, "dataset": ds})["result"]


cases = {
    "intact control (expect intact)": verify(evaluator, dataset)["intact"],
    "dataset tampered (expect detected)":
        not verify(evaluator, {**dataset, "targets": [1.0, 2.0, 99.0]})["intact"],
    "evaluator tampered (expect detected)":
        not verify({**evaluator, "metric": "mae"}, dataset)["intact"],
    "manifest edited (expect detected)":
        not verify(evaluator, dataset,
                   {**manifest, "seal_id": "forged"})["intact"],
}
for name, ok in cases.items():
    record(f"sealed {name}", int(ok), 1, 0)
try:
    lab.invoke("sia.sealed.final_evaluate", {
        "manifest": manifest, "evaluator": evaluator,
        "dataset": {**dataset, "targets": [1.0, 2.0, 99.0]},
        "predictions": [1.0, 2.0, 3.0]})
    refused = 0
except Exception as e:  # noqa: BLE001 - refusal is the expected behaviour
    refused = 1
    refusal_msg = f"{type(e).__name__}: {e}"
record("sealed final_evaluate refuses tampered dataset", refused, 1, 0,
       {"error": refusal_msg if refused else None})
try:
    lab.invoke("sia.sealed.final_evaluate", {
        "manifest": manifest, "evaluator": evaluator, "dataset": dataset,
        "predictions": [1.0, 2.0, 3.0],
        "access_log": [{"split": "final", "phase": "dev", "actor": "test"}]})
    refused2 = 0
except Exception as e:  # noqa: BLE001
    refused2 = 1
    refusal2_msg = f"{type(e).__name__}: {e}"
record("sealed final_evaluate refuses dev-phase final access", refused2, 1, 0,
       {"error": refusal2_msg if refused2 else None})

# 6. Factorial interaction exactness (new cells)
results = [{"config": {"A": a, "B": b}, "score": s}
           for (a, b), s in [((0, 0), 5), ((1, 0), 9), ((0, 1), 7), ((1, 1), 16)]]
r = lab.invoke("sia.ablation.factorial_analyze", {"results": results})["result"]
record("factorial interaction (16-9)-(7-5)=5",
       r["interactions"]["AxB"]["difference_of_differences"], 5.0, 1e-12)

out = {"kind": "algorithm_correctness_spot_verification_fresh_seeds",
       "cost_usd": 0, "paid_services_used": False,
       "environment": {"python": platform.python_version(),
                       "platform": platform.platform(),
                       "sia_version": lab.capabilities()["version"]},
       "n_checks": len(checks),
       "n_passed": sum(c["passed"] for c in checks),
       "checks": checks}
canon = json.dumps(out, sort_keys=True, indent=2, default=str)
with open(os.path.join(HERE, "algorithm_verification.json"), "w") as f:
    f.write(canon + "\n")
print(f"{out['n_passed']}/{out['n_checks']} passed")
print("sha256", hashlib.sha256((canon + "\n").encode()).hexdigest())
for c in checks:
    print(("PASS" if c["passed"] else "FAIL"), c["check"],
          "sia=", c["sia_value"], "ref=", c["reference"], "err=", c["abs_error"])
