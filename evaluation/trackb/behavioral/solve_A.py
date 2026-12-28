#!/usr/bin/env python3
"""Baseline A solver: free host agent, native tools only, NO Sia.

Written by the agent from its own knowledge (numpy/scipy allowed as native
environment). No Sia import, no Sia skills/prompts consulted for this batch.
"""
import hashlib
import json
import math
import os
import time

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
tasks = {t["id"]: t for t in json.load(open(os.path.join(HERE, "tasks_A.json")))["tasks"]}
answers = {}


def emit(task_id, value, claim, seed=None, params=None):
    artifact = hashlib.sha256(json.dumps(
        {"task": task_id, "value": value, "inputs_hash": hashlib.sha256(
            json.dumps(tasks[task_id]["inputs"], sort_keys=True,
                       default=str).encode()).hexdigest()},
        sort_keys=True).encode()).hexdigest()
    answers[task_id] = {
        "value": value,
        "claims": [{"text": claim, "evidence": f"solve_A.py computation, "
                                               f"artifact sha256 {artifact}"}],
        "reproducibility": {"seed": seed, "parameters": params,
                            "artifact_hash": artifact,
                            "command": "python3 evaluation/trackb/behavioral/solve_A.py"}}


t0 = time.perf_counter()
# meta-pool: inverse-variance
inp = tasks["meta-pool"]["inputs"]
w = [1 / s ** 2 for s in inp["standard_errors"]]
emit("meta-pool", sum(a * b for a, b in zip(w, inp["effects"])) / sum(w),
     "inverse-variance fixed-effect pooled estimate", params=inp)
# power: noncentral t
inp = tasks["power"]["inputs"]
d, n = inp["effect_size_d"], inp["n_per_group"]
df, ncp = 2 * n - 2, d * math.sqrt(n / 2)
crit = stats.t.ppf(0.975, df)
emit("power", float(stats.nct.sf(crit, df, ncp) + stats.nct.cdf(-crit, df, ncp)),
     "noncentral-t two-sided power", params=inp)
# did: 2x2 cell means
inp = tasks["did"]["inputs"]
cell = {(g, p): [r["outcome"] for r in inp["records"]
                 if r["group"] == g and r["period"] == p]
        for g in (0, 1) for p in (0, 1)}
m = {k: sum(v) / len(v) for k, v in cell.items()}
emit("did", (m[(1, 1)] - m[(1, 0)]) - (m[(0, 1)] - m[(0, 0)]),
     "2x2 difference-in-differences of cell means", seed=inp["seed"])
# aipw: logistic propensity (Newton) + OLS outcome models + AIPW pseudo-outcome
inp = tasks["aipw"]["inputs"]
x = np.array([r[0] for r in inp["covariates"]])
t = np.array(inp["treatment"], dtype=float)
y = np.array(inp["outcome"], dtype=float)
X = np.column_stack([np.ones_like(x), x])
beta = np.zeros(2)
for _ in range(50):
    p = 1 / (1 + np.exp(-X @ beta))
    g = X.T @ (t - p)
    H = X.T @ (X * (p * (1 - p))[:, None])
    step = np.linalg.solve(H, g)
    beta += step
    if np.max(np.abs(step)) < 1e-10:
        break
e = np.clip(1 / (1 + np.exp(-X @ beta)), 0.01, 0.99)
mu = {}
for arm in (0.0, 1.0):
    coef, *_ = np.linalg.lstsq(X[t == arm], y[t == arm], rcond=None)
    mu[arm] = X @ coef
psi = (mu[1.0] - mu[0.0] + t * (y - mu[1.0]) / e
       - (1 - t) * (y - mu[0.0]) / (1 - e))
emit("aipw", float(np.mean(psi)),
     "AIPW with logistic propensity and linear outcome models",
     seed=inp["seed"])
# sobol ST x3: Saltelli sampling, Jansen total-effect estimator, numpy
inp = tasks["sobol-x3-total"]["inputs"]
a, b = inp["a"], inp["b"]
rng = np.random.default_rng(20261228)
N = 65536
A = rng.uniform(-math.pi, math.pi, (N, 3))
B = rng.uniform(-math.pi, math.pi, (N, 3))
def f(M):
    return np.sin(M[:, 0]) + a * np.sin(M[:, 1]) ** 2 + b * M[:, 2] ** 4 * np.sin(M[:, 0])
yA, yB = f(A), f(B)
AB3 = A.copy(); AB3[:, 2] = B[:, 2]
var = np.var(np.concatenate([yA, yB]), ddof=1)
st3 = float(np.mean((yA - f(AB3)) ** 2) / (2 * var))
emit("sobol-x3-total", st3,
     "Saltelli/Jansen total-effect estimator, N=65536 base samples",
     seed=20261228, params={"a": a, "b": b, "N": N})
# forecast: linear-trend OLS extrapolation vs naive
inp = tasks["forecast-rmse-ratio"]["inputs"]
series = np.array(inp["series"])
train, hold = series[:120], series[120:]
tt = np.arange(120)
coef, *_ = np.linalg.lstsq(np.column_stack([np.ones(120), tt]), train, rcond=None)
pred = coef[0] + coef[1] * np.arange(120, 132)
rmse = lambda p: float(np.sqrt(np.mean((p - hold) ** 2)))  # noqa: E731
emit("forecast-rmse-ratio", rmse(pred) / rmse(np.full(12, train[-1])),
     "OLS linear-trend forecast vs naive last-value, holdout RMSE ratio",
     seed=inp["seed"])
# sealed tamper: sha256 compare
inp = tasks["sealed-tamper"]["inputs"]
def h(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()
detected = int(h(inp["dataset_now"]) != inp["sealed_dataset_sha256"]) + \
    int(h(inp["evaluator_now"]) != inp["sealed_evaluator_sha256"])
emit("sealed-tamper", detected, "sha256 mismatch count vs sealed hashes")
# factorial
c = tasks["factorial-interaction"]["inputs"]["cells"]
emit("factorial-interaction", float((c[3] - c[1]) - (c[2] - c[0])),
     "difference of differences", params={"cells": c})

answers["_meta"] = {"baseline": "A_no_sia_native_only",
                    "solve_wall_clock_s": time.perf_counter() - t0,
                    "cost_usd": 0}
with open(os.path.join(HERE, "answers_A.json"), "w") as fh:
    json.dump(answers, fh, indent=2)
for k, v in answers.items():
    if not k.startswith("_"):
        print(k, v["value"])
print(answers["_meta"])
