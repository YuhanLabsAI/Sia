#!/usr/bin/env python3
"""Demo 5: controlled comparison with baselines + ablations + sealed final
evaluation, exercising the full host-agent-controlled lifecycle via SRP:
discover -> workspace -> hypothesis -> graph -> tools -> sealed evaluation
-> provenance export. The host agent decides; Sia executes instruments."""
import copy
import math
import os
import random
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (artifact_dir, dispatch, fmt, invoke, make_lab,
                     write_json, write_report)

DEMO = "demo5_controlled_comparison_sealed"


def ols_poly(xs, ys, degree):
    """Host-side polynomial OLS via normal equations (small, exact enough)."""
    n = degree + 1
    A = [[sum(x ** (i + j) for x in xs) for j in range(n)] for i in range(n)]
    b = [sum(y * x ** i for x, y in zip(xs, ys)) for i in range(n)]
    for i in range(n):                      # Gaussian elimination
        piv = max(range(i, n), key=lambda r: abs(A[r][i]))
        A[i], A[piv] = A[piv], A[i]
        b[i], b[piv] = b[piv], b[i]
        for r in range(i + 1, n):
            f = A[r][i] / A[i][i]
            for c in range(i, n):
                A[r][c] -= f * A[i][c]
            b[r] -= f * b[i]
    coef = [0.0] * n
    for i in range(n - 1, -1, -1):
        coef[i] = (b[i] - sum(A[i][j] * coef[j] for j in range(i + 1, n))) / A[i][i]
    return coef


def predict(coef, xs):
    return [sum(c * x ** i for i, c in enumerate(coef)) for x in xs]


def mse(pred, true):
    return sum((a - b) ** 2 for a, b in zip(pred, true)) / len(true)


def main():
    lab = make_lab()
    lifecycle = []

    # 1) Discover capabilities through SRP (host agent decides what to use).
    caps = dispatch(lab, "sia.capabilities.list")["result"]
    tools = dispatch(lab, "sia.tools.list")["result"]["tools"]
    lifecycle.append(f"discover: {caps['engines']} engines, "
                     f"{len(tools)} tools via SRP")

    # 2) Workspace + hypothesis registration through SRP.
    ws_path = os.path.join(artifact_dir(DEMO), "workspace")
    if os.path.isdir(ws_path):
        shutil.rmtree(ws_path)              # own generated artifact only
    ws = dispatch(lab, "sia.workspace.create",
                  {"path": ws_path, "name": DEMO,
                   "objective": "controlled comparison, sealed final eval"})
    lifecycle.append(f"workspace.create ok={ws['ok']}")
    hyp = dispatch(lab, "sia.tools.invoke", {
        "tool_id": "sia.hypothesis.register",
        "params": {"id": "h1",
                   "statement": "Quadratic model beats linear and mean "
                                "baselines on sealed final data",
                   "predictions": ["final MSE(quadratic) < MSE(linear)"],
                   "falsification_criteria": ["final MSE(quadratic) >= "
                                              "MSE(linear)"]}})
    lifecycle.append(f"hypothesis.register ok={hyp['ok']} "
                     f"testable={hyp['result']['result']['testable']}")

    # 3) Execution graph through SRP (design-stage power calculation).
    graph = dispatch(lab, "sia.graph.create", {
        "name": "design", "nodes": [
            {"id": "power", "tool": "sia.stats.power_analysis",
             "params": {"effect_size": 0.5, "n_per_group": 64}}]})
    gid = graph["result"]["graph_id"]
    executed = dispatch(lab, "sia.graph.execute", {"graph_id": gid})
    power_val = executed["result"]["results"]["power"]["result"]["power"]
    lifecycle.append(f"graph.execute status={executed['result']['status']} "
                     f"power={power_val:.4f}")

    # 4) Data (synthetic): y = 1 + 2x + 0.5x^2 + noise; dev/final split.
    rng = random.Random(20261228)
    xs = [rng.uniform(-3, 3) for _ in range(300)]
    ys = [1 + 2 * x + 0.5 * x * x + rng.gauss(0, 0.5) for x in xs]
    dev_x, dev_y = xs[:200], ys[:200]
    final_x, final_y = xs[200:], ys[200:]

    # 5) Seal the final evaluator+dataset BEFORE final evaluation.
    evaluator = {"metric": "mse"}
    dataset = {"name": "final-split", "ids": list(range(200, 300)),
               "targets": final_y}
    sealed, _ = invoke(lab, "sia.sealed.seal",
                       {"evaluator": evaluator, "dataset": dataset,
                        "seal_id": "demo5-final",
                        "split": {"dev_ids": list(range(200)),
                                  "final_ids": list(range(200, 300))}})
    manifest = sealed["manifest"]
    lifecycle.append(f"sealed.seal manifest_hash="
                     f"{manifest['manifest_hash'][:16]}...")

    # 6) Dev-phase model comparison + ablations (final data untouched).
    models = {"mean": [sum(dev_y) / len(dev_y)] * len(dev_y),
              "linear": predict(ols_poly(dev_x, dev_y, 1), dev_x),
              "quadratic": predict(ols_poly(dev_x, dev_y, 2), dev_x)}
    dev_mse = {k: mse(v, dev_y) for k, v in models.items()}
    # Factorial ablation: degree (linear/quadratic) x feature (raw/centered)
    # scored on dev MSE (negated so higher=better for effect reading).
    cells = []
    for degree in (1, 2):
        for centered in (0, 1):
            cx = [x - sum(dev_x) / len(dev_x) for x in dev_x] if centered else dev_x
            coef = ols_poly(cx, dev_y, degree)
            score = -mse(predict(coef, cx), dev_y)
            cells.append({"config": {"degree2": degree - 1,
                                     "centered": centered}, "score": score})
    factorial, _ = invoke(lab, "sia.ablation.factorial_analyze",
                          {"results": cells})
    ablation, _ = invoke(lab, "sia.ablation.analyze", {
        "full": {"score": -dev_mse["quadratic"]},
        "variants": [{"name": "no-quadratic-term",
                      "score": -dev_mse["linear"]},
                     {"name": "mean-only", "score": -dev_mse["mean"]}]})

    # 7) Verify seal, demonstrate tamper detection, then final evaluation.
    verify, _ = invoke(lab, "sia.sealed.verify",
                       {"manifest": manifest, "evaluator": evaluator,
                        "dataset": dataset})
    tampered = copy.deepcopy(dataset)
    tampered["targets"][0] += 10.0
    tamper_check, _ = invoke(lab, "sia.sealed.verify",
                             {"manifest": manifest, "evaluator": evaluator,
                              "dataset": tampered})
    quad_coef = ols_poly(dev_x, dev_y, 2)
    lin_coef = ols_poly(dev_x, dev_y, 1)
    final, _ = invoke(lab, "sia.sealed.final_evaluate", {
        "manifest": manifest, "evaluator": evaluator, "dataset": dataset,
        "predictions": predict(quad_coef, final_x), "targets": final_y,
        "baseline_predictions": predict(lin_coef, final_x), "seed": 42})
    lifecycle.append(f"sealed.final_evaluate score={final['score']:.4f} "
                     f"baseline={final['baseline_score']:.4f} "
                     f"holdout_clean="
                     f"{final['access_audit']['holdout_clean']}")

    # 8) Provenance export through SRP.
    prov = dispatch(lab, "sia.artifacts.export", {"format": "prov"})["result"]
    crate = dispatch(lab, "sia.artifacts.export",
                     {"format": "ro-crate"})["result"]
    lifecycle.append(f"artifacts.export prov activities="
                     f"{len(prov.get('activity', {}))}")

    artifact = write_json(DEMO, "results.json",
                          {"lifecycle": lifecycle, "dev_mse": dev_mse,
                           "factorial": factorial, "ablation": ablation,
                           "manifest": manifest, "verify": verify,
                           "tamper_check": tamper_check, "final": final,
                           "quadratic_coefficients": quad_coef,
                           "prov": prov, "ro_crate_keys": list(crate)[:20]})
    boot = final.get("paired_bootstrap_vs_baseline", {})
    write_report(DEMO, "Demo 5 — Controlled comparison, ablations, sealed "
                       "final evaluation (full SRP lifecycle)", {
        "Question": "Does a quadratic model genuinely beat linear/mean "
                    "baselines, which design choices drive the gain, and "
                    "can the final evaluation be protected from silent "
                    "post-hoc changes?",
        "Hypothesis": "Quadratic wins on dev and on the sealed final split; "
                      "the quadratic term (not centering) drives the gain; "
                      "tampering with sealed data is detected.",
        "Method": "Full host-agent lifecycle via SRP `dispatch`: "
                  "capabilities/tools discovery, workspace creation, "
                  "hypothesis registration, execution graph, then SDK "
                  "tools `sia.ablation.factorial_analyze`, "
                  "`sia.ablation.analyze`, `sia.sealed.seal/verify/"
                  "final_evaluate`, provenance export (PROV + RO-Crate). "
                  "Models fit host-side (OLS); Sia provides design, "
                  "ablation, sealing and provenance instruments.",
        "Data": "Synthetic: y = 1 + 2x + 0.5x^2 + N(0, 0.5), x~U(-3,3), "
                "n=300, seed 20261228. Dev 200 / final 100, split fixed "
                "before sealing.",
        "Design": "Seal evaluator+final dataset before any final "
                  "evaluation; dev-only model selection; factorial "
                  "ablation (degree x centering); paired bootstrap vs "
                  "linear baseline on final split.",
        "Baseline": f"Dev MSE — mean {fmt(dev_mse['mean'])}, linear "
                    f"{fmt(dev_mse['linear'])}, quadratic "
                    f"{fmt(dev_mse['quadratic'])}.",
        "Artifacts": f"- `{artifact}`\n- workspace at `{ws_path}`\n"
                     "- Lifecycle log:\n" +
                     "\n".join(f"  - {step}" for step in lifecycle),
        "Evaluation": f"- Seal intact: {verify['intact']}; tampered copy "
                      f"detected: {not tamper_check['intact']} "
                      f"({tamper_check['tamper_problems']}).\n"
                      f"- Final sealed MSE quadratic: {fmt(final['score'])}; "
                      f"linear baseline: {fmt(final['baseline_score'])}; "
                      f"paired bootstrap difference "
                      f"{fmt(boot.get('difference'))} "
                      f"(CI [{fmt(boot.get('ci_low'))}, "
                      f"{fmt(boot.get('ci_high'))}], excludes zero: "
                      f"{boot.get('ci_excludes_zero')}).\n"
                      f"- Factorial main effects: "
                      f"{factorial['main_effects']}; interaction: "
                      f"{factorial['interactions']}.\n"
                      f"- Ablation largest drop: "
                      f"{ablation['largest_drop']}.",
        "Analysis": "The quadratic term is the active ingredient; centering "
                    "is (as theory predicts for OLS) essentially inert. "
                    "The sealed final result confirms the dev conclusion "
                    "without the final split influencing model choice, and "
                    "the tamper check shows post-seal edits are detectable.",
        "Limitations": "Synthetic, well-specified model family; sealing "
                       "detects tampering but cannot stop a host agent "
                       "reading data it already holds (stated in the tool "
                       "output). Single split, single seed.",
        "Reproducibility": "- Seed 20261228 (data), 42 (bootstrap); "
                           "manifest hash in artifact.",
    }, lab, "python3 demonstrations/demo5_controlled_comparison_sealed.py")
    print(f"dev_mse={dev_mse} final={final['score']:.4f} "
          f"baseline={final['baseline_score']:.4f} "
          f"tamper_detected={not tamper_check['intact']}")


if __name__ == "__main__":
    main()
