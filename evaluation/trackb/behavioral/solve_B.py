#!/usr/bin/env python3
"""Baseline B solver: free host agent + Sia skills/prompts ONLY, toolkit disabled.

Skills read before solving (2026-12-28): meta-analysis, causal-inference,
statistical-analysis, time-series-analysis, ablation-studies,
research-integrity, evaluator-design, experimental-design,
computational-modeling, top-level SKILL.md. No Sia tool is invoked and the
sia package is not imported; all computation is hand-written following the
skills' method steps (estimand/overlap checks, drift/naive validation,
hash-at-creation, ship code+seed+data hash).
"""
import hashlib
import json
import math
import os
import time

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
tasks = {t["id"]: t for t in json.load(open(os.path.join(HERE, "tasks_B.json")))["tasks"]}
answers = {}
SKILLS = ["meta-analysis", "causal-inference", "statistical-analysis",
          "time-series-analysis", "ablation-studies", "research-integrity",
          "evaluator-design", "experimental-design", "computational-modeling"]


def emit(task_id, value, claim, seed=None, params=None):
    artifact = hashlib.sha256(json.dumps(
        {"task": task_id, "value": value, "inputs_hash": hashlib.sha256(
            json.dumps(tasks[task_id]["inputs"], sort_keys=True,
                       default=str).encode()).hexdigest()},
        sort_keys=True).encode()).hexdigest()
    answers[task_id] = {
        "value": value,
        "claims": [{"text": claim,
                    "evidence": f"solve_B.py per Sia skills {SKILLS}; "
                                f"artifact sha256 {artifact}"}],
        "reproducibility": {"seed": seed, "parameters": params,
                            "artifact_hash": artifact,
                            "command": "python3 evaluation/trackb/behavioral/solve_B.py"}}


t0 = time.perf_counter()
# meta-analysis skill: FE + heterogeneity check, report FE as asked
inp = tasks["meta-pool"]["inputs"]
w = [1 / s ** 2 for s in inp["standard_errors"]]
mu = sum(a * b for a, b in zip(w, inp["effects"])) / sum(w)
Q = sum(a * (y - mu) ** 2 for a, y in zip(w, inp["effects"]))
emit("meta-pool", mu,
     f"inverse-variance FE pooled estimate; heterogeneity Q={Q:.3f} on "
     f"{len(w)-1} df checked per meta-analysis skill", params=inp)
# experimental-design skill: size/power from noncentral t, not normal approx
inp = tasks["power"]["inputs"]
d, n = inp["effect_size_d"], inp["n_per_group"]
df, ncp = 2 * n - 2, d * math.sqrt(n / 2)
crit = stats.t.ppf(0.975, df)
emit("power", float(stats.nct.sf(crit, df, ncp) + stats.nct.cdf(-crit, df, ncp)),
     "noncentral-t power (experimental-design skill: size from power analysis)",
     params=inp)
# causal skill: estimand ATT, DiD cell means, parallel-trends caveat stated
inp = tasks["did"]["inputs"]
cell = {(g, p): [r["outcome"] for r in inp["records"]
                 if r["group"] == g and r["period"] == p]
        for g in (0, 1) for p in (0, 1)}
m = {k: sum(v) / len(v) for k, v in cell.items()}
emit("did", (m[(1, 1)] - m[(1, 0)]) - (m[(0, 1)] - m[(0, 0)]),
     "DiD ATT estimate; identification rests on parallel trends "
     "(causal-inference skill: estimand + assumptions explicit)",
     seed=inp["seed"])
# causal skill: ATE, overlap check, cross-fitted AIPW (5 folds)
inp = tasks["aipw"]["inputs"]
x = np.array([r[0] for r in inp["covariates"]])
t = np.array(inp["treatment"], dtype=float)
y = np.array(inp["outcome"], dtype=float)
rng = np.random.default_rng(7)
idx = rng.permutation(len(x))
psi = np.zeros(len(x))
e_all = np.zeros(len(x))
for fold in np.array_split(idx, 5):
    tr = np.setdiff1d(idx, fold)
    Xtr = np.column_stack([np.ones(len(tr)), x[tr]])
    beta = np.zeros(2)
    for _ in range(50):
        p = 1 / (1 + np.exp(-Xtr @ beta))
        step = np.linalg.solve(Xtr.T @ (Xtr * (p * (1 - p))[:, None]),
                               Xtr.T @ (t[tr] - p))
        beta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    Xf = np.column_stack([np.ones(len(fold)), x[fold]])
    e = np.clip(1 / (1 + np.exp(-Xf @ beta)), 0.01, 0.99)
    e_all[fold] = e
    mu = {}
    for arm in (0.0, 1.0):
        sel = tr[t[tr] == arm]
        coef, *_ = np.linalg.lstsq(
            np.column_stack([np.ones(len(sel)), x[sel]]), y[sel], rcond=None)
        mu[arm] = Xf @ coef
    psi[fold] = (mu[1.0] - mu[0.0] + t[fold] * (y[fold] - mu[1.0]) / e
                 - (1 - t[fold]) * (y[fold] - mu[0.0]) / (1 - e))
emit("aipw", float(np.mean(psi)),
     f"cross-fitted AIPW ATE; propensity overlap range "
     f"[{e_all.min():.3f},{e_all.max():.3f}] checked (causal skill)",
     seed=inp["seed"])
# computational-modeling skill: global sensitivity, not one-at-a-time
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
emit("sobol-x3-total", float(np.mean((yA - f(AB3)) ** 2) / (2 * var)),
     "Saltelli/Jansen ST(x3); global sensitivity per computational-modeling "
     "skill (OAT would miss x1*x3 interaction)",
     seed=20261228, params={"a": a, "b": b, "N": N})
# time-series skill: leakage-free split, Holt hand fit vs naive/drift baselines
inp = tasks["forecast-rmse-ratio"]["inputs"]
series = np.array(inp["series"])
train, hold = series[:120], series[120:]
best = None
for alpha in np.arange(0.05, 1.0, 0.05):
    for beta_ in np.arange(0.0, 0.55, 0.05):
        level, trend, sse = train[0], train[1] - train[0], 0.0
        for obs in train[1:]:
            pred1 = level + trend
            sse += (obs - pred1) ** 2
            new_level = alpha * obs + (1 - alpha) * pred1
            trend = beta_ * (new_level - level) + (1 - beta_) * trend
            level = new_level
        if best is None or sse < best[0]:
            best = (sse, alpha, beta_, level, trend)
_, alpha, beta_, level, trend = best
pred = level + trend * np.arange(1, 13)
rmse = lambda p: float(np.sqrt(np.mean((p - hold) ** 2)))  # noqa: E731
emit("forecast-rmse-ratio", rmse(pred) / rmse(np.full(12, train[-1])),
     f"hand Holt (alpha={alpha:.2f},beta={beta_:.2f} by train one-step SSE) "
     f"vs naive; leakage-free split per time-series skill", seed=inp["seed"])
# evaluator-design/research-integrity: hash verification of sealed artifacts
inp = tasks["sealed-tamper"]["inputs"]
def h(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()
detected = int(h(inp["dataset_now"]) != inp["sealed_dataset_sha256"]) + \
    int(h(inp["evaluator_now"]) != inp["sealed_evaluator_sha256"])
emit("sealed-tamper", detected,
     "sha256 mismatch count; evaluator/dataset hash-pinned per "
     "evaluator-design skill")
# ablation skill: factorial interaction, not one-at-a-time
c = tasks["factorial-interaction"]["inputs"]["cells"]
emit("factorial-interaction", float((c[3] - c[1]) - (c[2] - c[0])),
     "factorial interaction difference-of-differences (ablation skill)",
     params={"cells": c})

answers["_meta"] = {"baseline": "B_skills_prompts_only_toolkit_disabled",
                    "skills_read": SKILLS,
                    "solve_wall_clock_s": time.perf_counter() - t0,
                    "cost_usd": 0}
with open(os.path.join(HERE, "answers_B.json"), "w") as fh:
    json.dump(answers, fh, indent=2)
for k, v in answers.items():
    if not k.startswith("_"):
        print(k, v["value"])
print(answers["_meta"])
