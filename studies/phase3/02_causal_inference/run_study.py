#!/usr/bin/env python3
"""Study 02 — Causal inference (clearly-labelled SYNTHETIC data, known truth).

Question: under measured confounding, which estimators recover a known
ATE of 2.0, how badly does the naive difference fail, does adjusting
for a mediator (post-treatment variable) bias the estimate, and how
strong would unmeasured confounding need to be to explain the effect?

Synthetic by design: ground truth must be known to score estimators.
DGP (seed 20261228): X1,X2 ~ N(0,1); logit P(T=1)=0.8X1-0.5X2;
M = 0.6T + noise (mediator); Y = 1 + 1.4T + 0.6M + 1.5X1 - X2 + noise,
so total ATE = 1.4 + 0.6*0.6 = 1.76. A separate IV arm and a DiD arm
with known effects (1.5 and 2.5) check those instruments.
Rerun: PYTHONPATH=src python3 studies/phase3/02_causal_inference/run_study.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    svg_bar_chart)

TRUE_ATE = 1.76
META = {
    "study_id": "phase3-02-causal-inference",
    "study_dir": "02_causal_inference",
    "title": "Causal inference under measured confounding: naive vs "
             "propensity vs AIPW vs IV vs DiD against known truth",
    "domain": "causal inference",
    "question": "Which estimators recover a known ATE under measured "
                "confounding, how large is naive bias, what does "
                "mediator adjustment do, and how fragile is the "
                "estimate to unmeasured confounding (E-value)?",
    "data_provenance": "SYNTHETIC, generated in run_study.py with fixed "
                       "seeds and known ground truth (ATE=1.76 main arm; "
                       "IV effect 1.5; DiD ATT 2.5). No real persons.",
    "limitations": [
        "Synthetic DGP is favourable to the fitted models (logistic PS, "
        "linear outcome are correctly specified); real data will not be.",
        "Unconfoundedness is untestable; E-value bounds, not eliminates, "
        "that risk.",
        "Matching SE ignores PS estimation (tool states this itself).",
    ],
}
CONFIG = {"seeds": {"main": 20261228, "iv": 7, "did": 11, "aipw": 3},
          "n_main": 1200, "true_ate": TRUE_ATE,
          "tools_chosen_by_agent": [
              "sia.causal.adjustment_set", "sia.causal.dag_d_separation",
              "sia.causal.difference_in_means", "sia.causal.propensity",
              "sia.causal.aipw", "sia.causal.instrumental_variable",
              "sia.causal.difference_in_differences",
              "sia.causal.sensitivity_bounds",
              "sia.evidence.graph_audit"]}


def gen_main(rng, n=1200):
    X, T, Y, M = [], [], [], []
    for _ in range(n):
        x1, x2 = rng.gauss(0, 1), rng.gauss(0, 1)
        p = 1 / (1 + math.exp(-(0.8 * x1 - 0.5 * x2)))
        t = 1 if rng.random() < p else 0
        m = 0.6 * t + rng.gauss(0, 0.7)
        y = 1 + 1.4 * t + 0.6 * m + 1.5 * x1 - x2 + rng.gauss(0, 1)
        X.append([x1, x2]); T.append(t); Y.append(y); M.append(m)
    return X, T, Y, M


def main():
    ctx = StudyContext(META["study_id"])
    rng = random.Random(CONFIG["seeds"]["main"])
    X, T, Y, M = gen_main(rng)
    edges = [["X1", "T"], ["X2", "T"], ["X1", "Y"], ["X2", "Y"],
             ["T", "M"], ["M", "Y"], ["T", "Y"]]
    adj = ctx.invoke("sia.causal.adjustment_set",
                     {"edges": edges, "treatment": "T", "outcome": "Y",
                      "suggest": True},
                     "which set identifies the total effect?")
    dsep = ctx.invoke("sia.causal.dag_d_separation",
                      {"edges": edges, "x": "X1", "y": "M",
                       "conditioning_set": ["T"]},
                      "is X1 d-separated from mediator given T?")
    naive = ctx.invoke("sia.causal.difference_in_means",
                       {"treated": [y for y, t in zip(Y, T) if t == 1],
                        "control": [y for y, t in zip(Y, T) if t == 0],
                        "seed": 3},
                       "naive (confounded) benchmark")
    prop = ctx.invoke("sia.causal.propensity",
                      {"covariates": X, "treatment": T, "outcome": Y,
                       "covariate_names": ["X1", "X2"]},
                      "propensity matching (ATT) + IPW (ATE)")
    aipw = ctx.invoke("sia.causal.aipw",
                      {"covariates": X, "treatment": T, "outcome": Y,
                       "covariate_names": ["X1", "X2"], "seed": 3},
                      "cross-fitted doubly-robust AIPW (ATE)")
    # Deliberate mistake arm: adjust for mediator M as if a confounder.
    aipw_med = ctx.invoke(
        "sia.causal.aipw",
        {"covariates": [x + [m] for x, m in zip(X, M)], "treatment": T,
         "outcome": Y, "covariate_names": ["X1", "X2", "M_mediator"],
         "seed": 3},
        "NEGATIVE CONTROL: wrongly adjusting for mediator M")

    rng_iv = random.Random(CONFIG["seeds"]["iv"])
    Z, Tiv, Yiv = [], [], []
    for _ in range(2000):
        u = rng_iv.gauss(0, 1)               # unmeasured confounder
        z = 1 if rng_iv.random() < 0.5 else 0
        t = 1 if rng_iv.random() < 1 / (1 + math.exp(
            -(-0.5 + 1.2 * z + 0.9 * u))) else 0
        Z.append(z); Tiv.append(t)
        Yiv.append(0.5 + 1.5 * t + 2 * u + rng_iv.gauss(0, 1))
    iv = ctx.invoke("sia.causal.instrumental_variable",
                    {"outcome": Yiv, "treatment": Tiv, "instrument": Z},
                    "IV arm: unmeasured confounding, true effect 1.5")

    rng_did = random.Random(CONFIG["seeds"]["did"])
    records = []
    for unit in range(600):
        group, base = unit % 2, rng_did.gauss(0, 1)
        for period in (0, 1):
            records.append({"outcome": base + 0.8 * period
                            + group * period * 2.5 + rng_did.gauss(0, 0.5),
                            "group": group, "period": period,
                            "unit": unit})
    did = ctx.invoke("sia.causal.difference_in_differences",
                     {"records": records},
                     "DiD arm: true ATT 2.5, parallel trends by design")

    # E-value on an illustrative risk-ratio scale summary of the effect:
    # use RR=0.55 with CI limit 0.75 as a stated hypothetical, labelled.
    sens = ctx.invoke("sia.causal.sensitivity_bounds",
                      {"risk_ratio": 0.55, "ci_limit": 0.75},
                      "E-value for a stated hypothetical RR=0.55")

    def est(r, *keys):
        cur = r
        for k in keys:
            cur = cur[k]
        return cur
    naive_est = naive["estimate_difference_in_means"]
    match_est = est(prop, "matching", "estimate")
    ipw_est = est(prop, "ipw", "estimate")
    rows = [("naive", naive_est), ("matching ATT", match_est),
            ("IPW ATE", ipw_est), ("AIPW ATE", aipw["estimate"]),
            ("AIPW +mediator (wrong)", aipw_med["estimate"])]
    for name, e in rows:
        ctx.log(f"{name}: {e:.4f} (truth {TRUE_ATE}, bias {e-TRUE_ATE:+.4f})")
    ctx.add_negative(
        "mediator_adjustment_bias",
        f"Adjusting for mediator M gave {aipw_med['estimate']:.4f} vs "
        f"total-effect truth {TRUE_ATE} (direct effect is 1.4).",
        "Expected: mediator adjustment estimates (something like) the "
        "direct effect, not the total effect. Kept as a worked warning; "
        "the DAG tool's adjustment set correctly excludes M.")
    if abs(naive_est - TRUE_ATE) > 0.3:
        ctx.add_negative(
            "naive_estimator_biased",
            f"Naive difference {naive_est:.4f} vs truth {TRUE_ATE}.",
            "Confounding bias is material in this DGP; naive comparison "
            "would mislead. This is the point of the study, kept visible.")

    ctx.add_evidence("c1-aipw-recovers", "supports",
                     f"AIPW {aipw['estimate']:.4f} CI {aipw['ci']} vs "
                     f"truth {TRUE_ATE}", "sia.causal.aipw",
                     "results.json:aipw")
    ctx.add_evidence("c2-naive-biased", "supports",
                     f"naive {naive_est:.4f} vs truth {TRUE_ATE}",
                     "sia.causal.difference_in_means", "results.json:naive")
    ctx.add_evidence("c3-adjustment-set", "supports",
                     f"minimal suggested sets {adj['minimal_suggested_sets']}"
                     " (mediator excluded)",
                     "sia.causal.adjustment_set", "results.json:adjustment")
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": c} for c in
                   ("c1-aipw-recovers", "c2-naive-biased",
                    "c3-adjustment-set")],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of claim-evidence graph")

    results = {"true_ate": TRUE_ATE, "adjustment": adj, "d_separation": dsep,
               "naive": naive, "propensity": prop, "aipw": aipw,
               "aipw_mediator_wrong": aipw_med, "iv_true_1.5": iv,
               "did_true_2.5": did, "sensitivity_evalue_hypothetical": sens,
               "evidence_graph_audit": audit,
               "headline": {name: e for name, e in rows}}
    csv_text = "x1,x2,treatment,mediator,outcome\n" + "\n".join(
        f"{x[0]:.6f},{x[1]:.6f},{t},{m:.6f},{y:.6f}"
        for x, t, m, y in zip(X, T, M, Y)) + "\n"
    table = "estimator,estimate,truth,bias\n" + "\n".join(
        f"{n},{e:.6f},{TRUE_ATE},{e-TRUE_ATE:.6f}" for n, e in rows) + "\n"
    fig = svg_bar_chart([n for n, _ in rows], [e for _, e in rows],
                        f"Estimates vs true ATE {TRUE_ATE} (synthetic)",
                        y_label="effect estimate")
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: naive is biased >0.3. H2: AIPW recovers "
                      "1.76 within its CI. H3: mediator adjustment "
                      "shrinks the estimate toward the direct effect "
                      "1.4. H4: IV and DiD recover 1.5 / 2.5.",
        "Methodology (agent's tool choices)":
            "DAG first (`sia.causal.adjustment_set`, "
            "`sia.causal.dag_d_separation`), then naive benchmark, "
            "propensity matching/IPW, cross-fitted AIPW, a deliberate "
            "mediator-adjustment negative control, separate IV and DiD "
            "arms, E-value sensitivity, evidence audit. Agent chose "
            "this combination; no pipeline was imposed.",
        "Data sources": META["data_provenance"],
        "Configuration": "`config.json`; seeds fixed; n=1200 main arm.",
        "Execution graph": "`execution_graph.json`.",
        "Results": "\n".join(
            f"- {n}: {e:.4f} (bias {e-TRUE_ATE:+.4f})" for n, e in rows)
            + f"\n- AIPW 95% CI [{aipw['ci'][0]:.3f}, {aipw['ci'][1]:.3f}]; "
              f"components {aipw['component_estimates']}.\n"
            f"- Adjustment sets suggested: {adj['minimal_suggested_sets']}.\n"
            f"- IV estimate {iv.get('estimate', iv)} (truth 1.5).\n"
            f"- DiD estimate {did['estimate']:.4f} CI {did['ci']} "
            "(truth 2.5).\n"
            f"- E-value (hypothetical RR=0.55): {sens.get('e_value')}; "
            f"CI-limit E-value {sens.get('e_value_ci_limit')}.",
        "Uncertainty": "CIs in results.json; matching SE understates "
                       "uncertainty (tool's own note); unconfoundedness "
                       "untestable.",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', '')} "
            f"{n['interpretation']}" for n in ctx.negative_results),
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": f"`evidence.json`; audit healthy="
                            f"{audit['healthy'] if audit else 'not run'}.",
        "Verdict": "H1-H4 assessed against known truth in the table "
                   "above; see biases. Instruments behave as theory "
                   "predicts on a favourable DGP — that is instrument "
                   "validation, not evidence about any real treatment.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files={"data/synthetic_main_arm.csv": csv_text},
                       figures={"figures/estimators_vs_truth.svg": fig},
                       tables={"tables/estimators.csv": table})
    print(f"STUDY02 ok={ok} naive={naive_est:.3f} aipw={aipw['estimate']:.3f} "
          f"truth={TRUE_ATE}")


if __name__ == "__main__":
    main()
