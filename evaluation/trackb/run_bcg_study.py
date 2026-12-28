#!/usr/bin/env python3
"""Track B real-agent end-to-end study: BCG vaccine meta-analysis.

Host agent = free Muse agent (scientist). Sia = laboratory (instruments only).
Zero spend: no paid model/API/service. Data are real published trial counts.

Source (accessed 2026-12-28): Colditz et al. (1994) JAMA 271:698-702,
13 trials as tabulated in the metafor project replication of
van Houwelingen et al. (2002), https://www.metafor-project.org/doku.php/analyses:vanhouwelingen2002
(dataset dat.colditz1994 / dat.bcg; log odds ratios yi/vi printed there are
used ONLY as an external transcription check, not as analysis inputs).

Interfaces exercised: Python SDK (primary), CLI (cross-check of pooling),
MCP stdio (cross-check of power + tools/list count).
Canonical results JSON excludes wall-clock timestamps so reruns hash-identical.
"""
import csv
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

# trial, author, year, tpos, tneg, cpos, cneg, ablat, alloc
# Transcribed 2026-12-28 from the metafor page above (Table I of
# van Houwelingen et al. 2002, data of Colditz et al. 1994).
TRIALS = [
    (1, "Aronson", 1948, 4, 119, 11, 128, 44, "random"),
    (2, "Ferguson & Simes", 1949, 6, 300, 29, 274, 55, "random"),
    (3, "Rosenthal et al", 1960, 3, 228, 11, 209, 42, "random"),
    (4, "Hart & Sutherland", 1977, 62, 13536, 248, 12619, 52, "random"),
    (5, "Frimodt-Moller et al", 1973, 33, 5036, 47, 5761, 13, "alternate"),
    (6, "Stein & Aronson", 1953, 180, 1361, 372, 1079, 44, "alternate"),
    (7, "Vandiviere et al", 1973, 8, 2537, 10, 619, 19, "random"),
    (8, "TPT Madras", 1980, 505, 87886, 499, 87892, 13, "random"),
    (9, "Coetzee & Berjak", 1968, 29, 7470, 45, 7232, 27, "random"),
    (10, "Rosenthal et al", 1961, 17, 1699, 65, 1600, 42, "systematic"),
    (11, "Comstock et al", 1974, 186, 50448, 141, 27197, 18, "systematic"),
    (12, "Comstock & Webster", 1969, 5, 2493, 3, 2338, 33, "systematic"),
    (13, "Comstock et al", 1976, 27, 16886, 29, 17825, 33, "systematic"),
]
# yi/vi as printed on the source page (4 dp) -- transcription check only.
PUBLISHED_YI = [-0.9387, -1.6662, -1.3863, -1.4564, -0.2191, -0.9581,
                -1.6338, 0.0120, -0.4717, -1.4012, -0.3408, 0.4466, -0.0173]
PUBLISHED_VI = [0.3571, 0.2081, 0.4334, 0.0203, 0.0520, 0.0099,
                0.2270, 0.0040, 0.0570, 0.0754, 0.0125, 0.5342, 0.0716]
# Published model references from the same page (metafor, log OR scale).
REF = {
    "equal_effects": {"estimate": -0.4361, "se": 0.0423, "Q": 163.1649,
                      "df": 12, "I2_pct": 92.65, "or": 0.647},
    "random_effects_ML": {"estimate": -0.7420, "se": 0.1780,
                          "tau2": 0.3025, "I2_pct": 91.23, "or": 0.476,
                          "note": "ML estimator; Sia uses DL, difference expected"},
    "meta_regression_ablat_ML": {"intercept": 0.3710, "slope_per_degree": -0.0327,
                                 "slope_se": 0.0034, "tau2_residual": 0.0040,
                                 "R2_pct": 98.67, "QE": 25.0954, "df": 11,
                                 "note": "ML estimator; Sia uses DL-type moment estimator"},
}
SEALED_AT_FIXED = 1767000000  # fixed so canonical rerun hashes are identical


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def hand_pool(yi, vi):
    """Independent (non-Sia) FE + DerSimonian-Laird computation."""
    w = [1 / v for v in vi]
    sw = sum(w)
    mu_fe = sum(a * b for a, b in zip(w, yi)) / sw
    Q = sum(a * (y - mu_fe) ** 2 for a, y in zip(w, yi))
    df = len(yi) - 1
    C = sw - sum(a * a for a in w) / sw
    tau2 = max(0.0, (Q - df) / C)
    wr = [1 / (v + tau2) for v in vi]
    mu_re = sum(a * b for a, b in zip(wr, yi)) / sum(wr)
    return {"mu_fe": mu_fe, "se_fe": math.sqrt(1 / sw), "Q": Q, "df": df,
            "tau2_dl": tau2, "mu_re_dl": mu_re,
            "se_re_dl": math.sqrt(1 / sum(wr)),
            "I2_pct": max(0.0, (Q - df) / Q) * 100}


def main():
    t0 = time.perf_counter()
    lab = SiaLab(root=ROOT)
    caps = lab.capabilities()

    labels = [f"{a} {y}" for _, a, y, *_ in TRIALS]
    yi, vi = [], []
    for (_, _, _, tp, tn, cp, cn, _, _) in TRIALS:
        yi.append(math.log((tp / tn) / (cp / cn)))          # log odds ratio
        vi.append(1 / tp + 1 / tn + 1 / cp + 1 / cn)
    ablat = [t[7] for t in TRIALS]
    alloc = [t[8] for t in TRIALS]
    transcription_max_err = {
        "yi": max(abs(a - b) for a, b in zip(yi, PUBLISHED_YI)),
        "vi": max(abs(a - b) for a, b in zip(vi, PUBLISHED_VI)),
    }

    # ---- sealed holdout design, registered BEFORE fitting holdout model ----
    # Dev = trials 1-9, final = trials 10-13 (chronological-ish split by trial
    # id as listed; pre-specified here, not chosen from results).
    dev_idx, final_idx = list(range(9)), list(range(9, 13))
    dataset = {"id": "colditz1994-bcg-13-trials",
               "records": [{"trial": t[0], "author": t[1], "year": t[2],
                            "tpos": t[3], "tneg": t[4], "cpos": t[5],
                            "cneg": t[6], "ablat": t[7], "alloc": t[8],
                            "yi_log_or": yi[i], "vi": vi[i]}
                           for i, t in enumerate(TRIALS)],
               "targets": [yi[i] for i in final_idx]}
    evaluator = {"id": "bcg-holdout-mse", "metric": "mse", "direction": "lower",
                 "description": "MSE of dev-fitted latitude meta-regression "
                                "predictions vs observed log OR, trials 10-13",
                 "version": "1"}
    seal = lab.invoke("sia.sealed.seal", {
        "evaluator": evaluator, "dataset": dataset, "seal_id": "bcg-trackb",
        "sealed_at": SEALED_AT_FIXED,
        "split": {"dev_ids": [i + 1 for i in dev_idx],
                  "final_ids": [i + 1 for i in final_idx]}})["result"]
    manifest = seal["manifest"]
    verify_intact = lab.invoke("sia.sealed.verify", {
        "manifest": manifest, "evaluator": evaluator,
        "dataset": dataset})["result"]

    # ---- primary analysis via SDK ----
    pool_env = lab.invoke("sia.meta.pool", {"effects": yi, "variances": vi,
                                            "labels": labels})
    pool = pool_env["result"]
    subgroup = lab.invoke("sia.meta.subgroup", {
        "effects": yi, "variances": vi, "labels": labels,
        "groups": alloc})["result"]
    metareg = lab.invoke("sia.meta.meta_regression", {
        "effects": yi, "variances": vi, "labels": labels,
        "moderator": ablat, "moderator_name": "ablat_degrees"})["result"]
    loo = lab.invoke("sia.meta.leave_one_out", {
        "effects": yi, "variances": vi, "labels": labels})["result"]
    forest = lab.invoke("sia.meta.forest_plot", {
        "effects": yi, "variances": vi, "labels": labels,
        "title": "BCG vaccine vs TB: log odds ratio by trial (Colditz 1994)"})["result"]
    funnel = lab.invoke("sia.meta.funnel_plot", {
        "effects": yi, "variances": vi, "labels": labels,
        "title": "BCG funnel plot (log OR)"})["result"]

    # ---- holdout: fit latitude model on dev only, predict final, sealed eval
    dev_reg = lab.invoke("sia.meta.meta_regression", {
        "effects": [yi[i] for i in dev_idx],
        "variances": [vi[i] for i in dev_idx],
        "labels": [labels[i] for i in dev_idx],
        "moderator": [ablat[i] for i in dev_idx],
        "moderator_name": "ablat_degrees"})["result"]
    coef = {c["term"]: c["estimate"] for c in dev_reg["coefficients"]}
    # coefficient naming: intercept + moderator name (fall back to order)
    names = [c["term"] for c in dev_reg["coefficients"]]
    b0 = dev_reg["coefficients"][0]["estimate"]
    b1 = dev_reg["coefficients"][1]["estimate"]
    preds = [b0 + b1 * ablat[i] for i in final_idx]
    dev_pool = lab.invoke("sia.meta.pool", {
        "effects": [yi[i] for i in dev_idx],
        "variances": [vi[i] for i in dev_idx],
        "labels": [labels[i] for i in dev_idx]})["result"]
    baseline = [dev_pool["random_effects_dl"]["estimate"]] * len(final_idx)
    final_eval = lab.invoke("sia.sealed.final_evaluate", {
        "manifest": manifest, "evaluator": evaluator, "dataset": dataset,
        "predictions": preds, "baseline_predictions": baseline,
        "seed": 20261228, "n_boot": 2000})["result"]
    # tamper control: one count changed must be detected
    tampered = json.loads(json.dumps(dataset))
    tampered["records"][7]["tpos"] += 1
    verify_tampered = lab.invoke("sia.sealed.verify", {
        "manifest": manifest, "evaluator": evaluator,
        "dataset": tampered})["result"]

    # ---- design of a hypothetical future trial (power/sample size) ----
    # Effect on log-OR scale converted to approx Cohen d via d = logOR*sqrt(3)/pi
    d_approx = abs(pool["random_effects_dl"]["estimate"]) * math.sqrt(3) / math.pi
    sample = lab.invoke("sia.stats.sample_size", {
        "effect_size": d_approx, "power": 0.8, "alpha": 0.05})["result"]

    hand = hand_pool(yi, vi)

    # ---- CLI cross-check (second interface) ----
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    cli = subprocess.run(
        [sys.executable, "-m", "sia.cli", "invoke", "sia.meta.pool",
         "--params", json.dumps({"effects": yi, "variances": vi,
                                 "labels": labels})],
        capture_output=True, text=True, env=env, cwd=ROOT, timeout=120)
    cli_env = json.loads(cli.stdout)
    cli_check = {
        "returncode": cli.returncode,
        "result_sha256_cli": cli_env["provenance"]["result_sha256"],
        "result_sha256_sdk": pool_env["provenance"]["result_sha256"],
        "identical_result_hash": (cli_env["provenance"]["result_sha256"]
                                  == pool_env["provenance"]["result_sha256"]),
        "fe_estimate_cli": cli_env["result"]["fixed_effect"]["estimate"],
    }

    # ---- MCP cross-check (third interface) ----
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "sia.meta.pool",
                    "arguments": {"effects": yi, "variances": vi,
                                  "labels": labels}}},
    ]
    mcp = subprocess.run([sys.executable, "-m", "sia.cli", "mcp"],
                         input="\n".join(json.dumps(m) for m in msgs) + "\n",
                         capture_output=True, text=True, env=env, cwd=ROOT,
                         timeout=120)
    replies = [json.loads(l) for l in mcp.stdout.strip().splitlines()]
    by_id = {r.get("id"): r for r in replies}
    mcp_env = by_id[3]["result"]["structuredContent"]
    mcp_check = {
        "returncode": mcp.returncode,
        "server": by_id[1]["result"]["serverInfo"],
        "tools_listed": len(by_id[2]["result"]["tools"]),
        "result_sha256_mcp": mcp_env["provenance"]["result_sha256"],
        "identical_result_hash": (mcp_env["provenance"]["result_sha256"]
                                  == pool_env["provenance"]["result_sha256"]),
    }

    results = {
        "study": "BCG vaccine efficacy meta-analysis (real published data)",
        "host_agent": "free Muse agent (scientist); Sia 0.2.0 laboratory",
        "cost_usd": 0, "paid_services_used": False, "network_used_in_analysis": False,
        "data_source": {
            "primary": "Colditz et al. (1994) JAMA 271:698-702",
            "table_accessed": "metafor project replication of van Houwelingen "
                              "et al. (2002), dat.colditz1994",
            "url": "https://www.metafor-project.org/doku.php/analyses:vanhouwelingen2002",
            "access_date": "2026-12-28", "k_trials": 13,
            "total_participants": sum(t[3] + t[4] + t[5] + t[6] for t in TRIALS),
            "transcription_max_abs_err_vs_published_yi_vi_4dp": transcription_max_err},
        "environment": {"python": platform.python_version(),
                        "platform": platform.platform(),
                        "sia_version": caps["version"], "engines": caps["engines"],
                        "tools": caps["tools"],
                        "optional_backends": caps["optional_backends"]},
        "effect_measure": "log odds ratio, yi=log((tpos/tneg)/(cpos/cneg)), "
                          "vi=1/tpos+1/tneg+1/cpos+1/cneg",
        "yi": yi, "vi": vi, "labels": labels, "ablat": ablat, "alloc": alloc,
        "pool": pool, "subgroup_by_alloc": subgroup,
        "meta_regression_ablat": metareg, "leave_one_out": loo,
        "hand_independent_pool": hand,
        "published_references": REF,
        "accuracy_vs_reference": {
            "fe_estimate_sia_minus_published_EE":
                pool["fixed_effect"]["estimate"] - REF["equal_effects"]["estimate"],
            "fe_se_sia_minus_published":
                pool["fixed_effect"]["se"] - REF["equal_effects"]["se"],
            "Q_sia_minus_published":
                pool["heterogeneity"]["Q"] - REF["equal_effects"]["Q"],
            "I2_sia_minus_published_pp":
                pool["heterogeneity"]["I2_pct"] - REF["equal_effects"]["I2_pct"],
            "re_dl_estimate_sia_minus_published_ML":
                pool["random_effects_dl"]["estimate"]
                - REF["random_effects_ML"]["estimate"],
            "tau2_dl_sia_minus_published_ML":
                pool["heterogeneity"]["tau2_dl"] - REF["random_effects_ML"]["tau2"],
            "metareg_slope_sia_minus_published_ML":
                metareg["coefficients"][1]["estimate"]
                - REF["meta_regression_ablat_ML"]["slope_per_degree"],
            "sia_minus_hand": {
                "mu_fe": pool["fixed_effect"]["estimate"] - hand["mu_fe"],
                "Q": pool["heterogeneity"]["Q"] - hand["Q"],
                "tau2_dl": pool["heterogeneity"]["tau2_dl"] - hand["tau2_dl"],
                "mu_re_dl": pool["random_effects_dl"]["estimate"] - hand["mu_re_dl"]},
        },
        "sealed_holdout": {
            "manifest": manifest, "verify_intact": verify_intact,
            "verify_tampered_one_count": verify_tampered,
            "dev_trials": [i + 1 for i in dev_idx],
            "final_trials": [i + 1 for i in final_idx],
            "dev_meta_regression_coefficients": dev_reg["coefficients"],
            "coefficient_names": names,
            "predictions_final": preds,
            "targets_final": [yi[i] for i in final_idx],
            "baseline_dev_pooled_re": baseline,
            "final_evaluate": final_eval},
        "future_trial_sample_size": {
            "d_approx_from_dl_log_or": d_approx,
            "conversion": "d = |logOR|*sqrt(3)/pi (logistic approximation)",
            "sia_sample_size_result": sample},
        "interface_crosschecks": {"cli": cli_check, "mcp": mcp_check},
        "plot_artifacts": {"forest_keys": sorted(forest.keys()),
                           "funnel_keys": sorted(funnel.keys())},
    }
    wall = time.perf_counter() - t0

    with open(os.path.join(HERE, "bcg_data.csv"), "w", newline="") as f:
        wtr = csv.writer(f)
        wtr.writerow(["trial", "author", "year", "tpos", "tneg", "cpos",
                      "cneg", "ablat", "alloc", "yi_log_or", "vi"])
        for i, t in enumerate(TRIALS):
            wtr.writerow(list(t) + [yi[i], vi[i]])
    for name, plot in (("bcg_forest_plot.svg", forest),
                       ("bcg_funnel_plot.svg", funnel)):
        svg = plot.get("svg") or plot.get("svg_content") or ""
        with open(os.path.join(HERE, name), "w") as f:
            f.write(svg)
    canon = json.dumps(results, sort_keys=True, indent=2, default=str)
    with open(os.path.join(HERE, "bcg_study_results.json"), "w") as f:
        f.write(canon + "\n")
    run_log = {"wall_clock_s_this_run": wall,
               "canonical_results_sha256": hashlib.sha256(
                   (canon + "\n").encode()).hexdigest(),
               "cost_usd": 0}
    print(json.dumps(run_log, indent=2))
    print("FE", pool["fixed_effect"]["estimate"], pool["fixed_effect"]["se"],
          "RE_DL", pool["random_effects_dl"]["estimate"],
          "tau2", pool["heterogeneity"]["tau2_dl"],
          "Q", pool["heterogeneity"]["Q"], "I2", pool["heterogeneity"]["I2_pct"])
    print("metareg", [(c["term"], c["estimate"], c.get("se"))
                      for c in metareg["coefficients"]],
          "tau2_res", metareg["tau2_residual"], "R2", metareg["R2_analog_pct"])
    print("holdout MSE", final_eval["score"], "baseline",
          final_eval.get("baseline_score"))
    print("cli identical", cli_check["identical_result_hash"],
          "mcp identical", mcp_check["identical_result_hash"],
          "mcp tools", mcp_check["tools_listed"])


if __name__ == "__main__":
    main()
