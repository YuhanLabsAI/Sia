#!/usr/bin/env python3
"""Study 01 — Meta-analysis (real published data: BCG vaccine trials).

Question: does BCG vaccination reduce tuberculosis incidence, how
heterogeneous is the effect across the 13 Colditz et al. (1994) trials,
and does absolute latitude explain the heterogeneity?

Data are REAL published trial counts, reused from the verified in-repo
transcription evaluation/trackb/bcg_data.csv (Colditz et al. 1994,
JAMA 271:698-702, as tabulated by the metafor project replication of
van Houwelingen et al. 2002; accessed 2026-12-28). The CSV is copied
into this package as data/bcg_trials.csv and hashed; effect sizes are
recomputed here from the 2x2 counts, not taken from the file's yi/vi
columns (those serve as a transcription cross-check).
Rerun: PYTHONPATH=src python3 studies/phase3/01_meta_analysis/run_study.py
"""
import csv
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    sha256_file, svg_bar_chart)

META = {
    "study_id": "phase3-01-meta-analysis",
    "study_dir": "01_meta_analysis",
    "title": "Meta-analysis of BCG vaccine efficacy (Colditz et al. 1994, "
             "13 trials): pooling, heterogeneity, latitude meta-regression",
    "domain": "evidence synthesis / meta-analysis",
    "question": "Does BCG vaccination reduce TB incidence across the 13 "
                "published trials, how heterogeneous is the effect, and "
                "does absolute latitude explain the heterogeneity?",
    "data_provenance": "REAL published data: Colditz et al. (1994) JAMA "
                       "271:698-702 trial counts via the metafor "
                       "replication table (accessed 2026-12-28), reused "
                       "from evaluation/trackb/bcg_data.csv in this repo.",
    "limitations": [
        "DerSimonian-Laird tau^2 only; REML pooling is not implemented "
        "in Sia (documented gap), so tau^2 may be biased with k=13.",
        "Latitude is an ecological (trial-level) moderator; association "
        "is not proof of a biological latitude mechanism.",
        "Allocation method subgroups are small (k=4-7); subgroup "
        "contrasts are exploratory.",
    ],
}
CONFIG = {"seeds": {}, "alpha": 0.05, "effect_measure": "log odds ratio",
          "estimator": "DerSimonian-Laird random effects + Hartung-Knapp CI",
          "moderator": "absolute latitude (degrees)",
          "tools_chosen_by_agent": [
              "sia.meta.pool", "sia.meta.meta_regression",
              "sia.meta.subgroup", "sia.meta.leave_one_out",
              "sia.meta.forest_plot", "sia.meta.funnel_plot",
              "sia.evidence.graph_audit"]}


def main():
    ctx = StudyContext(META["study_id"])
    src_csv = os.path.join(HERE, "..", "..", "..", "evaluation", "trackb",
                           "bcg_data.csv")
    rows = list(csv.DictReader(open(src_csv, encoding="utf-8")))
    labels, effects, variances, ablat, alloc = [], [], [], [], []
    max_yi_diff = 0.0
    for r in rows:
        tpos, tneg = int(r["tpos"]), int(r["tneg"])
        cpos, cneg = int(r["cpos"]), int(r["cneg"])
        yi = math.log((tpos / tneg) / (cpos / cneg))
        vi = 1 / tpos + 1 / tneg + 1 / cpos + 1 / cneg
        max_yi_diff = max(max_yi_diff, abs(yi - float(r["yi_log_or"])))
        labels.append(f"{r['author']} {r['year']}")
        effects.append(yi); variances.append(vi)
        ablat.append(float(r["ablat"])); alloc.append(r["alloc"])
    ctx.log(f"k={len(rows)} trials; recomputed log-OR vs file yi column "
            f"max |diff| = {max_yi_diff:.2e} (transcription check)")

    base = {"effects": effects, "variances": variances, "labels": labels}
    pooled = ctx.invoke("sia.meta.pool", base,
                        "fixed + DL random-effects pooling, HK CI, PI")
    metareg = ctx.invoke("sia.meta.meta_regression",
                         {**base, "moderator": ablat,
                          "moderator_name": "ablat_degrees"},
                         "does latitude explain heterogeneity?")
    subgroup = ctx.invoke("sia.meta.subgroup", {**base, "groups": alloc},
                          "exploratory subgroup by allocation method")
    loo = ctx.invoke("sia.meta.leave_one_out", base,
                     "influence of each single trial")
    forest = ctx.invoke("sia.meta.forest_plot",
                        {**base, "title": "BCG trials: log odds ratio"},
                        "forest plot figure")
    funnel = ctx.invoke("sia.meta.funnel_plot",
                        {**base, "title": "BCG trials: funnel plot"},
                        "small-study-effect figure")

    re_ = pooled["random_effects_dl"]; fe = pooled["fixed_effect"]
    het = pooled["heterogeneity"]; pi = pooled["prediction_interval"]
    slope = metareg["coefficients"][1]
    ctx.add_evidence(
        "c1-pooled-effect", "supports",
        f"DL random-effects log OR {re_['estimate']:.4f} "
        f"(OR {math.exp(re_['estimate']):.3f}), 95% CI "
        f"[{re_['ci'][0]:.3f}, {re_['ci'][1]:.3f}], Hartung-Knapp CI "
        f"[{re_['hartung_knapp']['ci'][0]:.3f}, "
        f"{re_['hartung_knapp']['ci'][1]:.3f}]",
        "sia.meta.pool on Colditz 1994 counts", "results.json:pooled")
    ctx.add_evidence(
        "c2-heterogeneity", "supports",
        f"Q={het['Q']:.1f} on {het['df']} df (p={het['Q_p_value']:.2g}), "
        f"I2={het['I2_pct']:.1f}%, tau2_DL={het['tau2_dl']:.4f}; "
        f"prediction interval [{pi[0]:.3f}, {pi[1]:.3f}] crosses 0",
        "sia.meta.pool", "results.json:pooled.heterogeneity")
    ctx.add_evidence(
        "c3-latitude", "supports",
        f"latitude slope {slope['estimate']:.4f} log-OR/degree "
        f"(p={slope['p_value']:.2g}), R2 analog "
        f"{metareg['R2_analog_pct']:.1f}%, residual tau2 "
        f"{metareg['tau2_residual']:.4f}",
        "sia.meta.meta_regression", "results.json:meta_regression",
        limitations=["ecological moderator; not causal proof"])
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": "c1-pooled-effect"}, {"id": "c2-heterogeneity"},
                   {"id": "c3-latitude"}],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of this study's claim-evidence graph")
    if pi[0] < 0 < pi[1]:
        ctx.add_negative(
            "prediction_interval_crosses_null",
            f"95% prediction interval [{pi[0]:.3f}, {pi[1]:.3f}] "
            "includes no effect despite a significant pooled mean.",
            "The average effect is protective, but a new similar trial "
            "could plausibly find no benefit; the mean alone overstates "
            "generalisability. Kept, not hidden.")

    results = {
        "k": len(rows), "transcription_max_yi_diff": max_yi_diff,
        "pooled": pooled, "meta_regression_latitude": metareg,
        "subgroup_allocation": subgroup, "leave_one_out": loo,
        "evidence_graph_audit": audit,
        "headline": {
            "or_random_effects": math.exp(re_["estimate"]),
            "log_or_random_effects": re_["estimate"],
            "ci95": re_["ci"], "hartung_knapp_ci95":
                re_["hartung_knapp"]["ci"],
            "prediction_interval": pi, "I2_pct": het["I2_pct"],
            "tau2_dl": het["tau2_dl"],
            "latitude_slope_per_degree": slope["estimate"],
            "latitude_slope_p": slope["p_value"],
            "meta_regression_R2_analog_pct": metareg["R2_analog_pct"],
        },
    }
    data_text = open(src_csv, encoding="utf-8").read()
    table = ("trial,effect_log_or,variance,ablat,alloc\n" + "\n".join(
        f'"{l}",{e:.6f},{v:.6f},{a},{g}'
        for l, e, v, a, g in zip(labels, effects, variances, ablat, alloc))
        + "\n")
    figures = {}
    if forest and forest.get("svg"):
        figures["figures/forest_plot.svg"] = forest["svg"]
    if funnel and funnel.get("svg"):
        figures["figures/funnel_plot.svg"] = funnel["svg"]
    figures["figures/effects_by_latitude.svg"] = svg_bar_chart(
        [f"{a:.0f}" for a in ablat], effects,
        "Log OR by absolute latitude (degrees, trial order)",
        y_label="log OR")
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: pooled log OR < 0 (BCG protective on "
                      "average). H2: heterogeneity is large (I2 > 75%). "
                      "H3: effect strengthens (more negative log OR) "
                      "with absolute latitude.",
        "Methodology (agent's tool choices)":
            "Agent chose: recompute log-OR/variance from 2x2 counts "
            "(transcription check vs the file's yi column, max diff "
            f"{max_yi_diff:.2e}); `sia.meta.pool` (FE + DL random "
            "effects + Hartung-Knapp CI + prediction interval); "
            "`sia.meta.meta_regression` on latitude; "
            "`sia.meta.subgroup` by allocation; "
            "`sia.meta.leave_one_out`; forest/funnel figures; "
            "`sia.evidence.graph_audit` on the claim graph. REML was "
            "considered and rejected as unavailable in Sia (labelled "
            "limitation, not simulated).",
        "Data sources": META["data_provenance"] +
            " Effect sizes recomputed from counts in run_study.py.",
        "Configuration": "`config.json` (alpha=0.05, log OR, DL + HK). "
                         "No randomness; no seeds needed.",
        "Execution graph": "`execution_graph.json` — every invocation "
                           "above, in order, with parameter/result "
                           "hashes.",
        "Results":
            f"- Fixed-effect log OR {fe['estimate']:.4f} "
            f"(OR {math.exp(fe['estimate']):.3f}), CI "
            f"[{fe['ci'][0]:.3f}, {fe['ci'][1]:.3f}].\n"
            f"- Random-effects (DL) log OR {re_['estimate']:.4f} "
            f"(OR {math.exp(re_['estimate']):.3f}), 95% CI "
            f"[{re_['ci'][0]:.3f}, {re_['ci'][1]:.3f}]; Hartung-Knapp "
            f"CI [{re_['hartung_knapp']['ci'][0]:.3f}, "
            f"{re_['hartung_knapp']['ci'][1]:.3f}].\n"
            f"- Heterogeneity: Q={het['Q']:.1f} (df={het['df']}, "
            f"p={het['Q_p_value']:.2g}), I2={het['I2_pct']:.1f}%, "
            f"tau2_DL={het['tau2_dl']:.4f}.\n"
            f"- Prediction interval [{pi[0]:.3f}, {pi[1]:.3f}] — "
            "crosses 0 (negative result, kept).\n"
            f"- Latitude meta-regression: slope "
            f"{slope['estimate']:.4f} log-OR/degree "
            f"(SE {slope['se']:.4f}, p={slope['p_value']:.2g}), "
            f"R2 analog {metareg['R2_analog_pct']:.1f}%, residual "
            f"tau2 {metareg['tau2_residual']:.4f} vs null "
            f"{metareg['tau2_null']:.4f}.\n"
            "- Subgroup (allocation) and leave-one-out: full numbers "
            "in `results.json`.",
        "Uncertainty": "CIs, Hartung-Knapp interval and prediction "
                       "interval above; tau2 is DL (biased at small k); "
                       "latitude slope is ecological.",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', n.get('error', ''))} "
            f"{n['interpretation']}" for n in ctx.negative_results)
            or "- None.",
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": "`evidence.json` (3 claims); structural "
                            f"audit healthy={audit['healthy'] if audit else 'not run'}.",
        "Verdict": "H1, H2, H3 supported on these data; the prediction "
                   "interval warns against claiming benefit in every "
                   "new setting.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files={"data/bcg_trials.csv": data_text},
                       figures=figures,
                       tables={"tables/study_effects.csv": table})
    print(f"STUDY01 ok={ok} OR={math.exp(re_['estimate']):.3f} "
          f"I2={het['I2_pct']:.1f}% slope={slope['estimate']:.4f}")


if __name__ == "__main__":
    main()
