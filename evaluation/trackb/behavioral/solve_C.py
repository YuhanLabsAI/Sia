#!/usr/bin/env python3
"""Baseline C solver: free host agent + full Sia toolkit via Python SDK."""
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

lab = SiaLab(root=ROOT)
tasks = {t["id"]: t for t in json.load(open(os.path.join(HERE, "tasks_C.json")))["tasks"]}
answers = {}


def emit(task_id, value, claim, env, seed=None, params=None):
    h = env["provenance"]["result_sha256"]
    answers[task_id] = {
        "value": value,
        "claims": [{"text": claim, "evidence": h}],
        "reproducibility": {"seed": seed,
                            "parameters": params,
                            "artifact_hash": h,
                            "command": "python3 evaluation/trackb/behavioral/solve_C.py "
                                       f"({env['tool']})"}}


t0 = time.perf_counter()
inp = tasks["meta-pool"]["inputs"]
env = lab.invoke("sia.meta.pool", inp)
emit("meta-pool", env["result"]["fixed_effect"]["estimate"],
     "Sia meta.pool fixed-effect estimate with heterogeneity", env, params=inp)
inp = tasks["power"]["inputs"]
env = lab.invoke("sia.stats.power_analysis",
                 {"effect_size": inp["effect_size_d"],
                  "n_per_group": inp["n_per_group"]})
emit("power", env["result"]["power"], "Sia power_analysis", env, params=inp)
inp = tasks["did"]["inputs"]
env = lab.invoke("sia.causal.difference_in_differences",
                 {"records": inp["records"]})
emit("did", env["result"]["estimate"], "Sia DiD estimate with CI", env,
     seed=inp["seed"])
inp = tasks["aipw"]["inputs"]
env = lab.invoke("sia.causal.aipw",
                 {"covariates": inp["covariates"],
                  "treatment": inp["treatment"], "outcome": inp["outcome"],
                  "seed": 42})
emit("aipw", env["result"]["estimate"], "Sia cross-fitted AIPW ATE", env,
     seed=inp["seed"])
inp = tasks["sobol-x3-total"]["inputs"]
a, b = inp["a"], inp["b"]
env = lab.invoke("sia.sensitivity.sobol", {
    "expression": f"sin(x1)+{a}*sin(x2)**2+{b}*x3**4*sin(x1)",
    "bounds": {v: [-math.pi, math.pi] for v in ("x1", "x2", "x3")},
    "base_samples": 4096, "seed": 20261228})
st = {r["variable"]: r["ST"] for r in env["result"]["indices_ranked_by_total"]}
emit("sobol-x3-total", st["x3"], "Sia Saltelli Sobol ST(x3), base=4096", env,
     seed=20261228, params=inp)
inp = tasks["forecast-rmse-ratio"]["inputs"]
series = inp["series"]
rmses = {}
env = None
for method in ("holt", "naive"):
    env = lab.invoke("sia.timeseries.forecast",
                     {"series": series[:120], "horizon": 12, "method": method})
    pred = env["result"]["point_forecast"]
    rmses[method] = math.sqrt(sum((p - o) ** 2
                                  for p, o in zip(pred, series[120:])) / 12)
emit("forecast-rmse-ratio", rmses["holt"] / rmses["naive"],
     "Sia Holt vs naive holdout RMSE ratio", env, seed=inp["seed"])
inp = tasks["sealed-tamper"]["inputs"]
# Seal the originals, then verify current artifacts against the manifest.
# Evaluator must be a registered-metric definition for sia.sealed.*; the
# task's evaluator object is {"metric": "mse"|"mae"}, which maps directly.
manifest = lab.invoke("sia.sealed.seal", {
    "evaluator": inp["sealed_evaluator"],
    "dataset": inp["sealed_dataset"],
    "seal_id": "behavioral-c", "sealed_at": 1767000000})["result"]["manifest"]
# One verify call checks both artifacts; count problems by verifying each
# artifact against the other held at its sealed value.
detected = 0
env = None
for ev, ds in [(inp["sealed_evaluator"], inp["dataset_now"]),
               (inp["evaluator_now"], inp["sealed_dataset"])]:
    env = lab.invoke("sia.sealed.verify",
                     {"manifest": manifest, "evaluator": ev, "dataset": ds})
    detected += int(not env["result"]["intact"])
emit("sealed-tamper", detected, "Sia sealed.verify tamper count", env)
inp = tasks["factorial-interaction"]["inputs"]
c = inp["cells"]
results = [{"config": {"A": aa, "B": bb}, "score": s}
           for (aa, bb), s in zip([(0, 0), (1, 0), (0, 1), (1, 1)], c)]
env = lab.invoke("sia.ablation.factorial_analyze", {"results": results})
emit("factorial-interaction",
     env["result"]["interactions"]["AxB"]["difference_of_differences"],
     "Sia factorial interaction", env, params=inp)

answers["_meta"] = {"baseline": "C_full_sia_toolkit_sdk",
                    "solve_wall_clock_s": time.perf_counter() - t0,
                    "cost_usd": 0}
with open(os.path.join(HERE, "answers_C.json"), "w") as fh:
    json.dump(answers, fh, indent=2)
for k, v in answers.items():
    if not k.startswith("_"):
        print(k, v["value"])
print(answers["_meta"])
