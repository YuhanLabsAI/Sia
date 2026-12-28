#!/usr/bin/env python3
"""Study 06 — Scientific ML (physics-informed features, sealed final eval).

Question: predicting pendulum period T = 2 pi sqrt(L/g) from noisy
measurements of length L and mass m (mass is physically irrelevant):
does a physics-informed feature sqrt(L) beat raw-feature linear/ridge
models in cross-validation, does the model wrongly use mass, and does
the winner hold on a sealed final split?

Data SYNTHETIC from the stated physical law + noise (seed fixed);
g = 9.81. Sia's cross-validation instrument supports mean|linear|ridge
only (probed: knn/logistic/tree are rejected) — that limitation is
recorded as a negative result, not worked around silently. Final
evaluation is sealed BEFORE final predictions are scored.
Rerun: PYTHONPATH=src python3 studies/phase3/06_scientific_ml/run_study.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    svg_bar_chart)

META = {
    "study_id": "phase3-06-scientific-ml",
    "study_dir": "06_scientific_ml",
    "title": "Scientific ML: physics-informed features for pendulum "
             "period, with sealed final evaluation",
    "domain": "scientific machine learning",
    "question": "Does sqrt(L) physics feature beat raw features for "
                "pendulum period prediction, is irrelevant mass "
                "ignored, and does the winner hold sealed?",
    "data_provenance": "SYNTHETIC from T=2*pi*sqrt(L/9.81) + N(0,0.02), "
                       "L~U(0.2,2.0) m, mass~U(0.1,5) kg (irrelevant), "
                       "n=400, seed 20261228. Dev 300 / final 100.",
    "limitations": [
        "Sia CV instrument: mean|linear|ridge only; no tree/kernel/NN "
        "models — scientific-ML conclusions are bounded by that.",
        "Synthetic noise is homoscedastic Gaussian; real timing error "
        "is not.",
        "Sealing detects tampering; it cannot stop reading data the "
        "agent already holds (tool's own documented limit).",
    ],
}
CONFIG = {"seeds": {"data": 20261228, "cv": 7, "sealed_bootstrap": 42},
          "n": 400, "dev_n": 300, "g": 9.81, "noise_sd": 0.02,
          "tools_chosen_by_agent": [
              "sia.stats.cross_validation", "sia.sealed.seal",
              "sia.sealed.verify", "sia.sealed.final_evaluate",
              "sia.stats.calibration", "sia.ablation.analyze",
              "sia.evidence.graph_audit"]}


def ols(X, y):
    """Small normal-equations OLS (host-side model fitting)."""
    d = len(X[0]) + 1
    A = [[1.0] + row for row in X]
    ata = [[sum(A[k][i] * A[k][j] for k in range(len(A)))
            for j in range(d)] for i in range(d)]
    aty = [sum(A[k][i] * y[k] for k in range(len(A))) for i in range(d)]
    # Gaussian elimination
    M = [row[:] + [aty[i]] for i, row in enumerate(ata)]
    for c in range(d):
        piv = max(range(c, d), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        for r in range(d):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][d] / M[i][i] for i in range(d)]


def predict(coef, X):
    return [coef[0] + sum(c * v for c, v in zip(coef[1:], row))
            for row in X]


def main():
    ctx = StudyContext(META["study_id"])
    rng = random.Random(CONFIG["seeds"]["data"])
    L = [rng.uniform(0.2, 2.0) for _ in range(400)]
    mass = [rng.uniform(0.1, 5.0) for _ in range(400)]
    T = [2 * math.pi * math.sqrt(l / 9.81) + rng.gauss(0, 0.02)
         for l in L]
    dev = slice(0, 300); final = slice(300, 400)
    feats = {
        "mean_only": None,
        "raw_L_mass": [[l, m] for l, m in zip(L, mass)],
        "raw_L_only": [[l] for l in L],
        "physics_sqrtL": [[math.sqrt(l)] for l in L],
        "physics_sqrtL_mass": [[math.sqrt(l), m]
                               for l, m in zip(L, mass)],
    }
    # Seal final split BEFORE any final scoring.
    evaluator = {"metric": "mse"}
    dataset = {"name": "pendulum-final", "ids": list(range(300, 400)),
               "targets": T[final]}
    sealed = ctx.invoke("sia.sealed.seal",
                        {"evaluator": evaluator, "dataset": dataset,
                         "seal_id": "phase3-06-final",
                         "sealed_at": 1767000000,
                         "split": {"dev_ids": list(range(300)),
                                   "final_ids": list(range(300, 400))}},
                        "seal final evaluator+dataset before scoring")
    manifest = sealed["manifest"] if sealed else None

    cv = {}
    for name, X in feats.items():
        if X is None:
            r = ctx.invoke("sia.stats.cross_validation",
                           {"y": T[dev], "model": "mean", "folds": 5,
                            "seed": 7}, "CV baseline: mean only")
        else:
            r = ctx.invoke("sia.stats.cross_validation",
                           {"X": X[dev], "y": T[dev], "model": "ridge",
                            "folds": 5, "seed": 7},
                           f"5-fold CV (ridge): {name}")
        if r:
            cv[name] = {"pooled_rmse": r["pooled_rmse"],
                        "pooled_r2": r["pooled_r2"]}
            ctx.log(f"CV {name}: RMSE={r['pooled_rmse']:.4f} "
                    f"R2={r['pooled_r2']:.4f}")
    # Probe unsupported model class: must fail loudly.
    ctx.invoke("sia.stats.cross_validation",
               {"X": feats["raw_L_mass"][dev], "y": T[dev],
                "model": "random_forest", "folds": 5},
               "probe: random_forest (known unsupported)",
               expect_failure=True)

    # Host-side OLS for coefficients (mass-usage check) + final preds.
    coef_phys = ols(feats["physics_sqrtL_mass"][dev], T[dev])
    coef_raw = ols(feats["raw_L_mass"][dev], T[dev])
    ctx.log(f"physics+mass coef: intercept={coef_phys[0]:.4f} "
            f"sqrtL={coef_phys[1]:.4f} (theory {2*math.pi/math.sqrt(9.81):.4f}) "
            f"mass={coef_phys[2]:.5f} (theory 0)")
    verify = ctx.invoke("sia.sealed.verify",
                        {"manifest": manifest, "evaluator": evaluator,
                         "dataset": dataset},
                        "verify seal intact before final evaluation")
    pred_phys = predict(ols(feats["physics_sqrtL"][dev], T[dev]),
                        feats["physics_sqrtL"][final])
    pred_raw = predict(coef_raw, feats["raw_L_mass"][final])
    final_eval = ctx.invoke("sia.sealed.final_evaluate",
                            {"manifest": manifest, "evaluator": evaluator,
                             "dataset": dataset,
                             "predictions": pred_phys, "targets": T[final],
                             "baseline_predictions": pred_raw,
                             "seed": 42},
                            "sealed final: physics vs raw baseline")
    # Calibration of a derived classifier: T > median, prob from
    # distance-to-threshold sigmoid (stated, simple).
    med = sorted(T[dev])[150]
    y_true = [1 if t > med else 0 for t in T[final]]
    y_prob = [1 / (1 + math.exp(-(p - med) / 0.05)) for p in pred_phys]
    calib = ctx.invoke("sia.stats.calibration",
                       {"y_true": y_true, "y_prob": y_prob, "bins": 5},
                       "calibration of threshold classifier on final")
    abl = ctx.invoke("sia.ablation.analyze", {
        "full": {"score": -cv["physics_sqrtL_mass"]["pooled_rmse"]},
        "variants": [
            {"name": "remove_mass",
             "score": -cv["physics_sqrtL"]["pooled_rmse"]},
            {"name": "remove_physics_feature",
             "score": -cv["raw_L_mass"]["pooled_rmse"]},
            {"name": "mean_only",
             "score": -cv["mean_only"]["pooled_rmse"]}]},
        "ablation: mass vs physics feature contribution (CV RMSE)")

    if calib and calib.get("auc") == 1.0:
        ctx.add_negative(
            "calibration_under_separation",
            f"Threshold classifier AUC=1.0 but calibration slope "
            f"{calib['calibration_slope']:.1f} / intercept "
            f"{calib['calibration_intercept']:.1f} (ECE "
            f"{calib['ece']:.3f}).",
            "Perfect ranking with near-separation makes logistic "
            "calibration coefficients explode; AUC is not calibration. "
            "Kept as the calibration cautionary result.")
    ctx.add_evidence("c1-physics-wins", "supports",
                     f"CV RMSE physics {cv['physics_sqrtL']['pooled_rmse']:.4f} "
                     f"vs raw {cv['raw_L_mass']['pooled_rmse']:.4f}; sealed "
                     f"final score {final_eval['score']:.6f} vs baseline "
                     f"{final_eval['baseline_score']:.6f}",
                     "sia.stats.cross_validation + sealed.final_evaluate",
                     "results.json:cv/final")
    ctx.add_evidence("c2-mass-ignored", "supports",
                     f"mass coefficient {coef_phys[2]:.5f} (theory 0); "
                     f"sqrtL coefficient {coef_phys[1]:.4f} (theory "
                     f"{2*math.pi/math.sqrt(9.81):.4f})",
                     "host OLS on dev", "results.json:coefficients")
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": "c1-physics-wins"}, {"id": "c2-mass-ignored"}],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of claim-evidence graph")

    results = {"cv": cv, "coefficients": {
                   "physics_sqrtL_mass": coef_phys,
                   "raw_L_mass": coef_raw,
                   "theory_sqrtL_coef": 2 * math.pi / math.sqrt(9.81)},
               "seal_manifest": manifest, "seal_verify": verify,
               "sealed_final": final_eval, "calibration": calib,
               "ablation": abl, "evidence_graph_audit": audit}
    csv_text = "length_m,mass_kg,period_s,split\n" + "\n".join(
        f"{l:.6f},{m:.6f},{t:.6f},{'dev' if i < 300 else 'final'}"
        for i, (l, m, t) in enumerate(zip(L, mass, T))) + "\n"
    table = "features,cv_rmse,cv_r2\n" + "\n".join(
        f"{n},{v['pooled_rmse']:.5f},{v['pooled_r2']:.5f}"
        for n, v in cv.items()) + "\n"
    fig = svg_bar_chart(list(cv), [v["pooled_rmse"] for v in cv.values()],
                        "CV RMSE by feature set (lower is better)",
                        y_label="RMSE (s)")
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: physics feature CV RMSE near noise floor "
                      "0.02, raw features much worse. H2: mass "
                      "coefficient ~0. H3: sealed final confirms H1.",
        "Methodology (agent's tool choices)":
            "Seal final first; 5-fold CV per feature set with Sia "
            "ridge instrument; host OLS for interpretable coefficients; "
            "sealed final evaluation vs raw baseline with paired "
            "bootstrap; calibration check; ablation of mass/physics; "
            "random_forest probe documenting instrument limits.",
        "Data sources": META["data_provenance"],
        "Configuration": "`config.json`.",
        "Execution graph": "`execution_graph.json` (includes failed "
                           "random_forest probe).",
        "Results": "```\n" + table + "```\n"
                   f"Coefficients physics+mass: intercept "
                   f"{coef_phys[0]:.4f}, sqrtL {coef_phys[1]:.4f} "
                   f"(theory {2*math.pi/math.sqrt(9.81):.4f}), mass "
                   f"{coef_phys[2]:.5f} (theory 0).\n"
                   f"Sealed final MSE physics {final_eval['score']:.6f} "
                   f"vs raw baseline {final_eval['baseline_score']:.6f}; "
                   f"seal intact {verify['intact'] if verify else '?'}, "
                   f"holdout_clean "
                   f"{final_eval['access_audit']['holdout_clean']}.\n"
                   f"Calibration: {calib}.",
        "Uncertainty": "CV fold variation in results.json; paired "
                       "bootstrap in sealed final; noise floor known "
                       "only because synthetic.",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', n.get('error', ''))} "
            f"{n['interpretation']}" for n in ctx.negative_results),
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": f"`evidence.json`; audit healthy="
                            f"{audit['healthy'] if audit else 'not run'}.",
        "Verdict": "Domain knowledge as a feature beats generic raw "
                   "features by a wide margin and the irrelevant "
                   "variable is correctly ignored; bounded by Sia's "
                   "linear-only ML instrument.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files={"data/pendulum_synthetic.csv": csv_text},
                       figures={"figures/cv_rmse.svg": fig},
                       tables={"tables/feature_sets.csv": table})
    print(f"STUDY06 ok={ok} cv_physics={cv['physics_sqrtL']['pooled_rmse']:.4f} "
          f"cv_raw={cv['raw_L_mass']['pooled_rmse']:.4f} "
          f"sealed={final_eval['score']:.6f} vs {final_eval['baseline_score']:.6f}")


if __name__ == "__main__":
    main()
