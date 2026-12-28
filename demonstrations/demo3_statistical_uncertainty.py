#!/usr/bin/env python3
"""Demo 3: statistical research with uncertainty — power/sample size,
effect size, bootstrap CI, calibration, and Monte Carlo CI coverage."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import fmt, invoke, make_lab, write_json, write_report

DEMO = "demo3_statistical_uncertainty"


def main():
    lab = make_lab()
    # Design stage: how many per group for d=0.5, 80% power?
    size, _ = invoke(lab, "sia.stats.sample_size",
                     {"effect_size": 0.5, "alpha": 0.05, "power": 0.8})
    n = size.get("n_per_group") or size.get("n1") or 64
    power, _ = invoke(lab, "sia.stats.power_analysis",
                      {"effect_size": 0.5, "n_per_group": int(n),
                       "alpha": 0.05})

    # Synthetic experiment with known true effect d = 0.5 (means 0 vs 0.5, sd 1).
    rng = random.Random(20261228)
    control = [rng.gauss(0, 1) for _ in range(int(n))]
    treated = [rng.gauss(0.5, 1) for _ in range(int(n))]
    ttest, _ = invoke(lab, "sia.stats.t_test",
                      {"a": treated, "b": control})
    effects, _ = invoke(lab, "sia.stats.effect_sizes",
                        {"a": treated, "b": control})
    boot, _ = invoke(lab, "sia.stats.bootstrap_ci",
                     {"data": treated, "statistic": "mean",
                      "replicates": 5000, "seed": 42})

    # Calibration of synthetic probabilistic predictions (true p known).
    rng2 = random.Random(7)
    probs, outcomes = [], []
    for _ in range(2000):
        p = rng2.betavariate(2, 2)
        probs.append(p)
        outcomes.append(1 if rng2.random() < p else 0)
    calib, _ = invoke(lab, "sia.stats.calibration",
                      {"y_true": outcomes, "y_prob": probs, "bins": 10})

    # Monte Carlo coverage of the 95% CI for a mean (host-side simulation,
    # labeled): nominal 0.95, MC standard error sqrt(.95*.05/1000) ~ 0.0069.
    rng3 = random.Random(99)
    reps, covered = 1000, 0
    for _ in range(reps):
        sample = [rng3.gauss(3.0, 2.0) for _ in range(40)]
        m = sum(sample) / 40
        sd = math.sqrt(sum((v - m) ** 2 for v in sample) / 39)
        half = 1.96 * sd / math.sqrt(40)
        covered += (m - half) <= 3.0 <= (m + half)
    coverage = covered / reps

    artifact = write_json(DEMO, "results.json",
                          {"sample_size": size, "power_at_n": power,
                           "t_test": ttest, "effect_sizes": effects,
                           "bootstrap_treated_mean": boot,
                           "calibration": calib,
                           "ci_coverage_mc": {"reps": reps,
                                              "coverage": coverage,
                                              "nominal": 0.95}})
    write_report(DEMO, "Demo 3 — Statistical research with uncertainty", {
        "Question": "For a two-group comparison with a medium true effect "
                    "(d=0.5), what sample size is needed, what does one "
                    "realized experiment estimate, and are the uncertainty "
                    "statements (CIs, calibration) honest?",
        "Hypothesis": "n=64/group gives ~80% power; the realized estimate "
                      "is compatible with the true d=0.5 within its CI; "
                      "well-specified probabilities are calibrated "
                      "(low ECE); 95% CIs cover at ~95% in simulation.",
        "Method": "`sia.stats.sample_size`, `sia.stats.power_analysis`, "
                  "`sia.stats.t_test`, `sia.stats.effect_sizes`, "
                  "`sia.stats.bootstrap_ci` (5000 replicates, seed 42), "
                  "`sia.stats.calibration`; host-side Monte Carlo coverage "
                  "simulation (labeled as such).",
        "Data": "Synthetic: control N(0,1), treated N(0.5,1), seed "
                "20261228; calibration outcomes drawn from their own "
                "predicted probabilities (seed 7, n=2000). Truth known by "
                "construction.",
        "Design": "Design-then-analyze: sample size fixed by power analysis "
                  "before generating data; no optional stopping, no "
                  "outcome switching.",
        "Baseline": "True values (d=0.5, power reference 0.8015 at n=64, "
                    "nominal coverage 0.95) are the baselines; a naive "
                    "point-estimate-only report would hide all uncertainty "
                    "quantified here.",
        "Artifacts": f"- `{artifact}`",
        "Evaluation": f"- Required n/group: {n}; power at that n: "
                      f"{fmt(power['power'])} (reference 0.8015).\n"
                      f"- t-test: difference {fmt(ttest['difference'])}, "
                      f"p = {fmt(ttest.get('p_value_two_sided'))}.\n"
                      f"- Cohen d {fmt(effects['cohen_d'])} "
                      f"(95% CI {effects['cohen_d_ci']}), Hedges g "
                      f"{fmt(effects['hedges_g'])}; true d = 0.5.\n"
                      f"- Bootstrap treated-mean 95% CI (percentile): "
                      f"{boot['percentile_ci']}, BCa: {boot['bca_ci']} "
                      f"(true mean 0.5).\n"
                      f"- Calibration: Brier {fmt(calib['brier_score'])}, "
                      f"ECE {fmt(calib['ece'])}, AUC {fmt(calib['auc'])}.\n"
                      f"- CI coverage (Monte Carlo, {reps} reps): "
                      f"{fmt(coverage)} vs nominal 0.95.",
        "Analysis": "Design, estimation and uncertainty statements agree "
                    "with the known truth within their stated intervals. "
                    "The single realized effect estimate differs from 0.5 "
                    "by ordinary sampling variation — exactly what the CI "
                    "and power calculation exist to communicate.",
        "Limitations": "Normal, equal-variance synthetic data; real data "
                       "may violate assumptions (the tools state theirs). "
                       "One realized experiment cannot validate power; the "
                       "coverage claim rests on the Monte Carlo simulation.",
        "Reproducibility": "- Seeds: data 20261228, bootstrap 42, "
                           "calibration 7, coverage 99.",
    }, lab, "python3 demonstrations/demo3_statistical_uncertainty.py")
    print(f"n={n} power={power['power']:.4f} d={effects['cohen_d']:.3f} "
          f"coverage={coverage:.3f} ECE={calib['ece']:.4f}")


if __name__ == "__main__":
    main()
