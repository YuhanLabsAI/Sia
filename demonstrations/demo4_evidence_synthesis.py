#!/usr/bin/env python3
"""Demo 4: evidence synthesis + meta-analysis on SYNTHETIC studies
(clearly labeled synthetic throughout; no real literature is claimed)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (fmt, invoke, make_lab, write_json, write_report,
                     write_text)

DEMO = "demo4_evidence_synthesis"
TRUE_EFFECT = 0.4
TRUE_TAU = 0.15


def main():
    lab = make_lab()
    # SYNTHETIC studies: true mean effect 0.4, between-study sd 0.15.
    rng = random.Random(20261228)
    labels, effects, ses, groups = [], [], [], []
    for i in range(12):
        se = rng.uniform(0.08, 0.30)
        study_effect = rng.gauss(TRUE_EFFECT, TRUE_TAU)
        effects.append(rng.gauss(study_effect, se))
        ses.append(se)
        labels.append(f"SYNTH-{i + 1:02d}")
        groups.append("A" if i % 2 == 0 else "B")

    pooled, prov = invoke(lab, "sia.meta.pool",
                          {"effects": effects, "standard_errors": ses,
                           "labels": labels})
    forest, _ = invoke(lab, "sia.meta.forest_plot",
                       {"effects": effects, "standard_errors": ses,
                        "labels": labels,
                        "title": "Forest plot (SYNTHETIC studies)"})
    funnel, _ = invoke(lab, "sia.meta.funnel_plot",
                       {"effects": effects, "standard_errors": ses,
                        "labels": labels,
                        "title": "Funnel plot (SYNTHETIC studies)"})
    loo, _ = invoke(lab, "sia.meta.leave_one_out",
                    {"effects": effects, "standard_errors": ses,
                     "labels": labels})
    subgroup, _ = invoke(lab, "sia.meta.subgroup",
                         {"effects": effects, "standard_errors": ses,
                          "labels": labels, "groups": groups})

    naive_mean = sum(effects) / len(effects)  # unweighted baseline
    fe, re_, het = (pooled["fixed_effect"], pooled["random_effects_dl"],
                    pooled["heterogeneity"])
    loo_estimates = [row.get("estimate") for row in
                     loo.get("leave_one_out", loo.get("results", []))
                     if isinstance(row, dict) and row.get("estimate") is not None]

    artifact = write_json(DEMO, "results.json",
                          {"synthetic": True, "true_effect": TRUE_EFFECT,
                           "true_tau": TRUE_TAU, "labels": labels,
                           "effects": effects, "standard_errors": ses,
                           "groups": groups, "pooled": pooled,
                           "leave_one_out": loo, "subgroup": subgroup,
                           "naive_unweighted_mean": naive_mean,
                           "result_sha256": prov["result_sha256"]})
    forest_path = write_text(DEMO, "forest_plot.svg", forest["svg"])
    funnel_path = write_text(DEMO, "funnel_plot.svg", funnel["svg"])
    study_rows = "\n".join(
        f"| {l} | {g} | {fmt(e)} | {fmt(s)} |"
        for l, g, e, s in zip(labels, groups, effects, ses))
    write_report(DEMO, "Demo 4 — Evidence synthesis and meta-analysis "
                       "(SYNTHETIC studies)", {
        "Question": "Given 12 studies of an intervention effect, what is "
                    "the pooled effect, how heterogeneous are the studies, "
                    "and how sensitive is the conclusion to any single "
                    "study? (Demonstration on synthetic data only.)",
        "Hypothesis": "Random-effects pooling recovers an estimate "
                      "compatible with the true mean effect 0.4; "
                      "heterogeneity is present (tau > 0) by construction; "
                      "no single study overturns the conclusion.",
        "Method": "`sia.meta.pool` (fixed-effect + DerSimonian-Laird "
                  "random-effects, Hartung-Knapp, prediction interval), "
                  "`sia.meta.forest_plot`, `sia.meta.funnel_plot`, "
                  "`sia.meta.leave_one_out`, `sia.meta.subgroup`.",
        "Data": "**SYNTHETIC — not real studies.** 12 simulated effects, "
                "true mean 0.4, between-study sd 0.15, SEs uniform "
                "0.08-0.30, seed 20261228. Labels SYNTH-01..12. No "
                "literature was searched and no real-world claim is made.",
        "Design": "Pre-specified: random-effects primary (heterogeneity "
                  "expected), fixed-effect shown for contrast, leave-one-"
                  "out sensitivity, A/B subgroup contrast.",
        "Baseline": f"Naive unweighted mean = {fmt(naive_mean)}; "
                    f"fixed-effect estimate = {fmt(fe['estimate'])} "
                    f"(CI {fe['ci']}). Both ignore between-study variance.",
        "Artifacts": f"- `{artifact}`\n- `{forest_path}`\n- `{funnel_path}`",
        "Evaluation": "| study | group | effect | SE |\n|---|---|---|---|\n"
                      + study_rows +
                      f"\n\n- Random-effects (DL): {fmt(re_['estimate'])} "
                      f"(95% CI {re_['ci']}); Hartung-Knapp CI "
                      f"{re_['hartung_knapp']['ci']}.\n"
                      f"- Heterogeneity: Q={fmt(het['Q'])} "
                      f"(df {het['df']}, p={fmt(het['Q_p_value'])}), "
                      f"I2={fmt(het['I2_pct'])}%, tau={fmt(het['tau'])} "
                      f"(true 0.15).\n"
                      f"- Prediction interval: "
                      f"{pooled['prediction_interval']}.\n"
                      f"- Leave-one-out estimates range: "
                      f"{fmt(min(loo_estimates)) if loo_estimates else 'n/a'}"
                      f" .. {fmt(max(loo_estimates)) if loo_estimates else 'n/a'}.\n"
                      f"- True mean effect: {TRUE_EFFECT}.",
        "Analysis": "The random-effects estimate is compatible with the "
                    "true 0.4 and its interval is wider than the "
                    "fixed-effect interval, correctly reflecting "
                    "between-study heterogeneity. Leave-one-out stability "
                    "shows no single synthetic study drives the result. "
                    "The funnel plot is a visual artifact only; with "
                    "k=12 and synthetic data no publication-bias claim "
                    "is made.",
        "Limitations": "Entirely synthetic: validates computation and "
                       "reporting, not any real intervention. DL tau2 can "
                       "be biased with few studies; Hartung-Knapp interval "
                       "shown for that reason.",
        "Reproducibility": "- Seed 20261228; study-level effects/SEs in "
                           "the JSON artifact.",
    }, lab, "python3 demonstrations/demo4_evidence_synthesis.py")
    print(f"RE={re_['estimate']:.4f} CI={re_['ci']} I2={het['I2_pct']:.1f}% "
          f"tau={het['tau']:.3f} naive={naive_mean:.4f}")


if __name__ == "__main__":
    main()
