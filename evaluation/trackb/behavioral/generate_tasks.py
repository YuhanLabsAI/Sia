#!/usr/bin/env python3
"""Generate matched isomorphic behavioral-evaluation tasks (Track B).

Three baselines (A no Sia / B skills only / C full toolkit) get distinct
parameter variants of the same 8 task types, so sequential solving by one
free host agent cannot copy numeric answers across baselines. References are
written to references_sealed.json; only its sha256 is printed. References
must not be read until all three answer files are locked (hash-recorded).

Honesty limits (also in the report): the task designer and the solving agent
are the same free agent, who had previously seen evaluation/tasks.json and
harness.py; this is therefore NOT a blinded trial and NOT a paid-model
result. It measures this agent's workflow/correctness/time under the three
tool conditions on fresh parameter variants.
"""
import hashlib
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

# variant parameters per baseline: matched difficulty, different numbers
VAR = {
    "A": {"meta_effects": [0.15, 0.42, 0.68, 0.30],
          "meta_ses": [0.09, 0.18, 0.25, 0.12],
          "power_d": 0.45, "power_n": 72,
          "did_att": 1.8, "did_seed": 41001,
          "aipw_ate": 1.5, "aipw_seed": 42001,
          "ishigami_a": 5.0, "ishigami_b": 0.05,
          "series_seed": 43001, "series_slope": 0.25,
          "tamper_count": 1,
          "factorial_cells": [8, 13, 11, 19]},
    "B": {"meta_effects": [-0.10, 0.25, 0.55, 0.40],
          "meta_ses": [0.14, 0.10, 0.30, 0.16],
          "power_d": 0.60, "power_n": 48,
          "did_att": -1.2, "did_seed": 41002,
          "aipw_ate": -0.8, "aipw_seed": 42002,
          "ishigami_a": 9.0, "ishigami_b": 0.15,
          "series_seed": 43002, "series_slope": 0.35,
          "tamper_count": 2,
          "factorial_cells": [12, 10, 15, 20]},
    "C": {"meta_effects": [0.05, 0.35, 0.90, 0.22],
          "meta_ses": [0.07, 0.22, 0.28, 0.13],
          "power_d": 0.35, "power_n": 110,
          "did_att": 3.1, "did_seed": 41003,
          "aipw_ate": 2.6, "aipw_seed": 42003,
          "ishigami_a": 7.0, "ishigami_b": 0.20,
          "series_seed": 43003, "series_slope": 0.20,
          "tamper_count": 0,
          "factorial_cells": [6, 14, 9, 22]},
}


def ishigami_st_x3(a, b):
    # Analytic: Var(f) and Var(E[f|x1,x2]) from uniform moments.
    ex4 = math.pi ** 4 / 5
    ex8 = math.pi ** 8 / 9
    var_total = 0.5 * (1 + 2 * b * ex4 + b * b * ex8) + a * a / 8
    var_cond = 0.5 * (1 + b * ex4) ** 2 + a * a / 8
    return 1 - var_cond / var_total


# sanity: known Ishigami a=7,b=0.1 ST(x3)=0.24368367
assert abs(ishigami_st_x3(7.0, 0.1) - 0.24368367) < 1e-7


def main():
    references = {}
    for base, v in VAR.items():
        tasks = []
        # 1 meta
        w = [1 / s ** 2 for s in v["meta_ses"]]
        ref_meta = sum(a * b for a, b in zip(w, v["meta_effects"])) / sum(w)
        tasks.append({"id": "meta-pool", "tolerance": 0.01,
                      "question": "Fixed-effect (inverse-variance) pooled "
                                  "estimate for these effects/SEs?",
                      "inputs": {"effects": v["meta_effects"],
                                 "standard_errors": v["meta_ses"]}})
        # 2 power (reference via scipy nct, computed here, sealed)
        from scipy import stats
        d, n = v["power_d"], v["power_n"]
        df, ncp = 2 * n - 2, d * math.sqrt(n / 2)
        crit = stats.t.ppf(0.975, df)
        ref_power = float(stats.nct.sf(crit, df, ncp)
                          + stats.nct.cdf(-crit, df, ncp))
        tasks.append({"id": "power", "tolerance": 0.01,
                      "question": "Two-sided alpha=0.05 two-sample t power?",
                      "inputs": {"effect_size_d": d, "n_per_group": n}})
        # 3 DiD
        rng = random.Random(v["did_seed"])
        records = []
        for u in range(400):
            g, base_u = u % 2, rng.gauss(0, 1)
            for per in (0, 1):
                records.append({"outcome": base_u + per + g * per * v["did_att"]
                                + rng.gauss(0, 0.5),
                                "group": g, "period": per, "unit": u})
        tasks.append({"id": "did", "tolerance": 0.35,
                      "question": "Estimate the DiD treatment effect from "
                                  "this 2-period panel.",
                      "inputs": {"records": records, "seed": v["did_seed"]}})
        # 4 AIPW
        rng = random.Random(v["aipw_seed"])
        xs, ts, ys = [], [], []
        for _ in range(4000):
            x = rng.gauss(0, 1)
            t = 1 if rng.random() < 1 / (1 + math.exp(-x)) else 0
            xs.append([x]); ts.append(t)
            ys.append(v["aipw_ate"] * t + x + rng.gauss(0, 1))
        tasks.append({"id": "aipw", "tolerance": 0.25,
                      "question": "Estimate the ATE adjusting for the "
                                  "confounder x.",
                      "inputs": {"covariates": xs, "treatment": ts,
                                 "outcome": ys, "seed": v["aipw_seed"]}})
        # 5 Sobol
        ref_sobol = ishigami_st_x3(v["ishigami_a"], v["ishigami_b"])
        tasks.append({"id": "sobol-x3-total", "tolerance": 0.08,
                      "question": "Total Sobol index ST for x3 in Ishigami "
                                  "f=sin(x1)+a*sin(x2)^2+b*x3^4*sin(x1), "
                                  "xi~U(-pi,pi)?",
                      "inputs": {"a": v["ishigami_a"], "b": v["ishigami_b"]}})
        # 6 forecast ratio; reference = Holt ratio computed with Sia at
        # generation time is NOT used (would favour C); reference is the
        # band value 0.5 with tolerance 0.5 as in the original harness:
        # correctness 1 iff ratio <= 1.0... tightened here: ref 0.5 tol 0.25
        # gives full credit iff ratio <= 0.75.
        rng = random.Random(v["series_seed"])
        series = [10 + v["series_slope"] * t + rng.gauss(0, 1)
                  for t in range(132)]
        tasks.append({"id": "forecast-rmse-ratio", "tolerance": 0.25,
                      "question": "Forecast last 12 points from first 120; "
                                  "report holdout RMSE ratio vs naive "
                                  "(last-value) forecast. Lower is better.",
                      "inputs": {"series": series, "train_n": 120,
                                 "seed": v["series_seed"]}})
        # 7 sealed tamper
        dataset = {"targets": [1.0, 2.0, 3.0]}
        evaluator = {"metric": "mse"}
        def h(o):
            return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()
        ds_now = {"targets": [1.0, 2.0, 99.0]} if v["tamper_count"] >= 1 else dataset
        ev_now = {"metric": "mae"} if v["tamper_count"] >= 2 else evaluator
        tasks.append({"id": "sealed-tamper", "tolerance": 0.01,
                      "question": "How many of the 2 sealed artifacts "
                                  "(dataset, evaluator) have been tampered "
                                  "with, given their sealed sha256 hashes?",
                      "inputs": {"sealed_dataset_sha256": h(dataset),
                                 "sealed_evaluator_sha256": h(evaluator),
                                 "dataset_now": ds_now, "evaluator_now": ev_now,
                                 "sealed_dataset": dataset,
                                 "sealed_evaluator": evaluator}})
        # 8 factorial
        c = v["factorial_cells"]
        ref_fact = float((c[3] - c[1]) - (c[2] - c[0]))
        tasks.append({"id": "factorial-interaction", "tolerance": 0.01,
                      "question": "Interaction difference-of-differences "
                                  "for 2x2 cells [A0B0,A1B0,A0B1,A1B1]?",
                      "inputs": {"cells": c}})
        references[base] = {
            "meta-pool": ref_meta, "power": ref_power,
            "did": v["did_att"], "aipw": v["aipw_ate"],
            "sobol-x3-total": ref_sobol, "forecast-rmse-ratio": 0.5,
            "sealed-tamper": v["tamper_count"],
            "factorial-interaction": ref_fact}
        with open(os.path.join(HERE, f"tasks_{base}.json"), "w") as f:
            json.dump({"baseline": base, "tasks": tasks}, f, indent=1)
    canon = json.dumps(references, sort_keys=True, indent=2)
    with open(os.path.join(HERE, "references_sealed.json"), "w") as f:
        f.write(canon + "\n")
    print("references_sealed.json sha256",
          hashlib.sha256((canon + "\n").encode()).hexdigest())
    print("tasks written for A/B/C (8 each); references NOT printed")


if __name__ == "__main__":
    main()
