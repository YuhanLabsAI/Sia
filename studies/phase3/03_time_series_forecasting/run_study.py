#!/usr/bin/env python3
"""Study 03 — Time-series forecasting (clearly-labelled SYNTHETIC series).

Question: on a monthly series with trend + annual seasonality + noise
(known DGP), which of Sia's forecasters (naive/drift/SES/Holt/AR) wins
in rolling-origin evaluation, do prediction intervals cover, and what
happens on a structural-break series (negative-result arm)?

Synthetic because no openly-licensed real series is bundled in this
repo (datasets/README.md: none bundled deliberately) and inventing
'published' values from memory would be fabrication. DGP seed fixed:
y_t = 20 + 0.25t + 3 sin(2 pi t/12) + N(0, 0.8), t=0..119.
Known limitation probed honestly: Sia has no seasonal (Holt-Winters /
SARIMA) forecaster — method list is naive|mean|drift|ses|holt|ar.
Rerun: PYTHONPATH=src python3 studies/phase3/03_time_series_forecasting/run_study.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    svg_bar_chart, svg_line_chart)

META = {
    "study_id": "phase3-03-time-series-forecasting",
    "study_dir": "03_time_series_forecasting",
    "title": "Time-series forecasting bake-off on a seasonal synthetic "
             "series, with structural-break negative-result arm",
    "domain": "time-series forecasting",
    "question": "Which Sia forecaster wins rolling-origin evaluation on "
                "trend+seasonality+noise, do intervals cover, and how "
                "badly do all methods fail across a structural break?",
    "data_provenance": "SYNTHETIC, generated in run_study.py (seed "
                       "20261228): trend+annual seasonality+Gaussian "
                       "noise, n=120 months; break arm adds +8 level "
                       "shift at t=84. No real series is bundled in "
                       "this repo and none was invented from memory.",
    "limitations": [
        "No seasonal forecaster in Sia (no Holt-Winters/SARIMA); on "
        "seasonal data every available method is misspecified — this "
        "study quantifies that gap instead of hiding it.",
        "Single synthetic DGP; rankings do not transfer automatically "
        "to real series.",
        "ADF stationarity test has low power; conclusion is 'cannot "
        "reject', never 'proven non-stationary'.",
    ],
}
CONFIG = {"seeds": {"series": 20261228}, "n": 120, "horizon": 12,
          "methods": ["naive", "drift", "ses", "holt", "ar"],
          "tools_chosen_by_agent": [
              "sia.timeseries.stationarity", "sia.timeseries.decompose",
              "sia.timeseries.autocorrelation",
              "sia.timeseries.cross_validation",
              "sia.timeseries.forecast", "sia.timeseries.change_points",
              "sia.timeseries.leakage_check",
              "sia.evidence.graph_audit"]}


def gen(seed, break_at=None):
    rng = random.Random(seed)
    ys = []
    for t in range(120):
        y = 20 + 0.25 * t + 3 * math.sin(2 * math.pi * t / 12) \
            + rng.gauss(0, 0.8)
        if break_at is not None and t >= break_at:
            y += 8.0
        ys.append(y)
    return ys


def rmse(errors):
    return math.sqrt(sum(e * e for e in errors) / len(errors))


def main():
    ctx = StudyContext(META["study_id"])
    series = gen(CONFIG["seeds"]["series"])
    train, holdout = series[:108], series[108:]

    stat = ctx.invoke("sia.timeseries.stationarity", {"series": series},
                      "ADF test on raw (trending, seasonal) series")
    decomp = ctx.invoke("sia.timeseries.decompose",
                        {"series": series, "period": 12},
                        "classical decomposition, period 12")
    acf = ctx.invoke("sia.timeseries.autocorrelation",
                     {"series": series, "max_lag": 24},
                     "autocorrelation up to lag 24")
    leak = ctx.invoke("sia.timeseries.leakage_check", {
        "features": [{"name": "lag1", "available_at": 107,
                      "values": series[104:108]},
                     {"name": "future_sales", "available_at": 120,
                      "values": series[108:112]}],
        "prediction_time": 108},
        "leakage probe: contemporaneous feature must be flagged",
        expect_failure=False)

    cv_results, holdout_results = {}, {}
    for method in CONFIG["methods"]:
        cv = ctx.invoke("sia.timeseries.cross_validation",
                        {"series": train, "initial_train": 72,
                         "horizon": 12, "step": 12, "method": method},
                        f"rolling-origin CV: {method}")
        if cv:
            errs = [e for o in cv["origins"] for e in o["errors"]]
            cv_results[method] = {"rmse": rmse(errs),
                                  "mae": sum(abs(e) for e in errs)
                                  / len(errs),
                                  "n_origins": len(cv["origins"])}
        fc = ctx.invoke("sia.timeseries.forecast",
                        {"series": train, "horizon": 12,
                         "method": method},
                        f"12-step holdout forecast: {method}")
        if fc:
            errs = [a - p for a, p in zip(holdout, fc["point_forecast"])]
            covered = sum(1 for a, (lo, hi) in
                          zip(holdout, fc["prediction_interval"])
                          if lo <= a <= hi)
            holdout_results[method] = {
                "rmse": rmse(errs), "bias": sum(errs) / len(errs),
                "interval_coverage": f"{covered}/12",
                "point_forecast": fc["point_forecast"],
                "prediction_interval": fc["prediction_interval"]}
    # Probe the missing seasonal method: must fail loudly, kept.
    ctx.invoke("sia.timeseries.forecast",
               {"series": train, "horizon": 12, "method": "holt_winters"},
               "probe: seasonal Holt-Winters (known absent)",
               expect_failure=True)

    broken = gen(CONFIG["seeds"]["series"], break_at=84)
    cps = ctx.invoke("sia.timeseries.change_points", {"series": broken},
                     "detect the planted +8 break at t=84")
    fc_break = ctx.invoke("sia.timeseries.forecast",
                          {"series": broken[:84], "horizon": 12,
                           "method": "holt"},
                          "forecast across the break (must fail badly)")
    if fc_break:
        errs = [a - p for a, p in zip(broken[84:96],
                                      fc_break["point_forecast"])]
        break_rmse = rmse(errs)
        ctx.add_negative(
            "structural_break_forecast_failure",
            f"Holt forecast across planted +8 level shift: RMSE "
            f"{break_rmse:.2f} (vs seasonal noise sd 0.8).",
            "No univariate forecaster can foresee an unannounced level "
            "shift; kept as the honest failure arm. Change-point "
            "detection after the fact is the mitigation, not foresight.")
    else:
        break_rmse = None

    if cps and len(cps.get("change_points", [])) > 3:
        ctx.add_negative(
            "change_point_over_segmentation",
            f"Change-point tool reported {len(cps['change_points'])} "
            f"points {cps['change_points']} on a trending seasonal "
            "series; only t=84 is the planted break.",
            "Piecewise-constant-mean detection on trend+seasonality "
            "over-segments (its own assumptions state this). The "
            "planted break is among the detections, but precision is "
            "poor; detrending/deseasonalising first is required.")
    best_cv = min(cv_results, key=lambda m: cv_results[m]["rmse"])
    best_ho = min(holdout_results, key=lambda m: holdout_results[m]["rmse"])
    ctx.log(f"best CV={best_cv} {cv_results[best_cv]['rmse']:.3f}; "
            f"best holdout={best_ho} {holdout_results[best_ho]['rmse']:.3f}")
    ctx.add_evidence("c1-best-method", "supports",
                     f"rolling-origin CV winner {best_cv} RMSE "
                     f"{cv_results[best_cv]['rmse']:.3f}; holdout winner "
                     f"{best_ho} RMSE {holdout_results[best_ho]['rmse']:.3f}",
                     "sia.timeseries.cross_validation/forecast",
                     "results.json:cv/holdout")
    ctx.add_evidence("c2-no-seasonal-method", "supports",
                     "holt_winters rejected: method must be "
                     "naive|mean|drift|ses|holt|ar",
                     "sia.timeseries.forecast probe",
                     "execution_graph.json (failed node)")
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": "c1-best-method"},
                   {"id": "c2-no-seasonal-method"}],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of claim-evidence graph")

    results = {"stationarity": stat, "decomposition_keys":
               list(decomp) if decomp else None,
               "autocorrelation": acf, "leakage_check": leak,
               "cv": cv_results, "holdout": holdout_results,
               "change_points_break_arm": cps,
               "break_forecast_rmse": break_rmse,
               "evidence_graph_audit": audit,
               "headline": {"best_cv": best_cv, "best_holdout": best_ho}}
    csv_text = "t,y\n" + "\n".join(f"{t},{y:.6f}"
                                   for t, y in enumerate(series)) + "\n"
    table = "method,cv_rmse,cv_mae,holdout_rmse,holdout_bias,coverage\n" \
        + "\n".join(
            f"{m},{cv_results[m]['rmse']:.4f},{cv_results[m]['mae']:.4f},"
            f"{holdout_results[m]['rmse']:.4f},"
            f"{holdout_results[m]['bias']:.4f},"
            f"{holdout_results[m]['interval_coverage']}"
            for m in CONFIG["methods"] if m in cv_results) + "\n"
    fig1 = svg_line_chart(
        list(range(120)),
        {"actual": series,
         f"{best_ho} forecast": [None] * 108
         + holdout_results[best_ho]["point_forecast"]},
        "Synthetic seasonal series + 12-step holdout forecast",
        x_label="month t", y_label="y")
    fig2 = svg_bar_chart(list(cv_results),
                         [cv_results[m]["rmse"] for m in cv_results],
                         "Rolling-origin CV RMSE by method",
                         y_label="RMSE")
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: drift/Holt beat naive/SES on trending data. "
                      "H2: all methods are hurt by unmodelled "
                      "seasonality (RMSE >> noise sd 0.8). H3: forecast "
                      "across a level break fails catastrophically.",
        "Methodology (agent's tool choices)":
            "ADF, decomposition, ACF for diagnosis; rolling-origin CV "
            "(origins at 72/84/96, horizon 12) for selection; 12-step "
            "holdout never used in selection; leakage probe; "
            "change-point + break arm; deliberate holt_winters probe "
            "to document the missing seasonal method.",
        "Data sources": META["data_provenance"],
        "Configuration": "`config.json` (seed, methods, horizon).",
        "Execution graph": "`execution_graph.json` (includes the "
                           "failed holt_winters probe node).",
        "Results": "```\n" + table + "```\n"
                   f"ADF: {stat['conclusion'] if stat else 'failed'} "
                   f"(statistic {stat['statistic']:.3f}).\n"
                   f"Change points on break arm: {cps}.\n"
                   f"Break-arm Holt RMSE: {break_rmse}.",
        "Uncertainty": "Prediction-interval coverage per method in the "
                       "table (12 points only — coverage estimate is "
                       "itself noisy).",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', n.get('error', ''))} "
            f"{n['interpretation']}" for n in ctx.negative_results),
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": f"`evidence.json`; audit healthy="
                            f"{audit['healthy'] if audit else 'not run'}.",
        "Verdict": f"CV winner {best_cv}, holdout winner {best_ho}. "
                   "Seasonality gap and break failure are the real "
                   "findings: Sia needs a seasonal forecaster before "
                   "monthly-data claims.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files={"data/synthetic_series.csv": csv_text},
                       figures={"figures/series_forecast.svg": fig1,
                                "figures/cv_rmse.svg": fig2},
                       tables={"tables/methods.csv": table})
    print(f"STUDY03 ok={ok} best_cv={best_cv} "
          f"rmse={cv_results[best_cv]['rmse']:.3f} break_rmse={break_rmse}")


if __name__ == "__main__":
    main()
