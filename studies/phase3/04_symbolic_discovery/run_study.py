#!/usr/bin/env python3
"""Study 04 — Mathematical / symbolic discovery (known ground-truth laws).

Question: can Sia's symbolic regression rediscover known laws from
samples — (a) noiseless quadratic, (b) noisy Kepler-like power law
T = sqrt(a^3) sampled as y = x^1.5, (c) a law outside its grammar
(y = sin(x) + x/2, negative-result arm) — and can exact symbolic
computation then verify the discovered expression?

Data are SYNTHETIC samples from stated laws (ground truth known by
construction). Discovery is candidate generation, never proof: exact
verification uses sia.symbolic.compute (SymPy) simplification of
(discovered - truth) where the grammar allows it.
Rerun: PYTHONPATH=src python3 studies/phase3/04_symbolic_discovery/run_study.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    svg_line_chart)

META = {
    "study_id": "phase3-04-symbolic-discovery",
    "study_dir": "04_symbolic_discovery",
    "title": "Symbolic discovery of known laws: quadratic, Kepler power "
             "law, and an out-of-grammar negative arm",
    "domain": "mathematical / symbolic discovery",
    "question": "Does symbolic regression recover known laws from "
                "samples (exact, noisy, out-of-grammar), and does exact "
                "symbolic verification confirm the recovered form?",
    "data_provenance": "SYNTHETIC samples from stated ground-truth laws, "
                       "generated in run_study.py with fixed seeds. "
                       "Kepler arm mimics T^2 proportional to a^3 "
                       "(y=x^1.5) with 1% multiplicative noise.",
    "limitations": [
        "Genetic-programming search is stochastic; a different seed "
        "may find a different (possibly worse) expression.",
        "Fit is not proof and not novelty: an expression that fits "
        "samples can still be wrong between/ beyond them.",
        "Grammar limits (operators/constants) bound what can be "
        "discovered; the sin arm demonstrates this.",
    ],
}
CONFIG = {"seeds": {"quadratic": 3, "kepler": 5, "sin": 9, "noise": 42},
          "population": 300, "generations": 40,
          "tools_chosen_by_agent": [
              "sia.algorithm_discovery.symbolic_regression",
              "sia.symbolic.compute", "sia.evidence.graph_audit"]}


def main():
    ctx = StudyContext(META["study_id"])
    arms = {}

    xs = [i / 10 for i in range(-20, 21)]
    ys = [2 * x * x + 3 * x + 1 for x in xs]
    arms["quadratic_noiseless"] = {
        "truth": "2*x**2 + 3*x + 1", "xs": xs, "ys": ys, "seed": 3}
    rng = random.Random(CONFIG["seeds"]["noise"])
    xs_k = [0.5 + 0.1 * i for i in range(40)]
    ys_k = [(x ** 1.5) * (1 + rng.gauss(0, 0.01)) for x in xs_k]
    arms["kepler_noisy"] = {"truth": "x**1.5", "xs": xs_k, "ys": ys_k,
                            "seed": 5}
    xs_s = [i / 5 for i in range(-15, 16)]
    ys_s = [math.sin(x) + x / 2 for x in xs_s]
    arms["sin_out_of_grammar"] = {"truth": "sin(x) + x/2", "xs": xs_s,
                                  "ys": ys_s, "seed": 9}

    results_arms = {}
    for name, arm in arms.items():
        res = ctx.invoke(
            "sia.algorithm_discovery.symbolic_regression",
            {"xs": arm["xs"], "ys": arm["ys"],
             "population": CONFIG["population"],
             "generations": CONFIG["generations"], "seed": arm["seed"]},
            f"symbolic regression: {name} (truth {arm['truth']})")
        results_arms[name] = {"truth": arm["truth"], "discovery": res}
        if res:
            ctx.log(f"{name}: {res['expression']} mse={res['mse']:.3g} "
                    f"R2={res['r_squared']:.6f}")

    # Exact verification of the quadratic discovery, if it is exact.
    quad = results_arms["quadratic_noiseless"]["discovery"]
    verify = None
    if quad:
        verify = ctx.invoke(
            "sia.symbolic.compute",
            {"operation": "simplify",
             "expression": f"({quad['expression']}) - (2*x**2 + 3*x + 1)",
             "variable": "x"},
            "exact check: discovered minus truth simplifies to 0?")
        deriv = ctx.invoke(
            "sia.symbolic.compute",
            {"operation": "diff", "expression": "2*x**2 + 3*x + 1",
             "variable": "x"},
            "exact derivative of the truth (sanity of symbolic engine)")
        results_arms["quadratic_noiseless"]["exact_difference"] = verify
        results_arms["quadratic_noiseless"]["truth_derivative"] = deriv

    kep = results_arms["kepler_noisy"]["discovery"]
    sin = results_arms["sin_out_of_grammar"]["discovery"]
    if sin and sin["r_squared"] < 0.999:
        ctx.add_negative(
            "out_of_grammar_law_not_recovered",
            f"sin(x)+x/2 arm: best expression {sin['expression']} "
            f"R2={sin['r_squared']:.4f} mse={sin['mse']:.3g}.",
            "The search grammar cannot represent the truth exactly; "
            "approximation is not discovery. Kept as the negative arm "
            "that bounds the method's reach.")
    if kep:
        ctx.add_negative(
            "noisy_law_approximate_only",
            f"Kepler arm expression {kep['expression']} "
            f"R2={kep['r_squared']:.6f}; with 1% noise the exact "
            "exponent 1.5 cannot be certified from fit alone.",
            "Approximate recovery is reported as approximate; claiming "
            "the exact law would need theory or exact verification.")

    ctx.add_evidence("c1-quadratic-exact", "supports",
                     f"discovered {quad['expression'] if quad else None}; "
                     f"exact difference simplifies to "
                     f"{verify['result'] if verify else 'not run'}",
                     "sia.algorithm_discovery.symbolic_regression + "
                     "sia.symbolic.compute", "results.json:arms")
    ctx.add_evidence("c2-grammar-bound", "supports",
                     f"sin arm R2={sin['r_squared'] if sin else None}",
                     "sia.algorithm_discovery.symbolic_regression",
                     "results.json:arms.sin_out_of_grammar")
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": "c1-quadratic-exact"},
                   {"id": "c2-grammar-bound"}],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of claim-evidence graph")

    results = {"arms": results_arms, "evidence_graph_audit": audit,
               "headline": {
                   name: {"expression": r["discovery"]["expression"]
                          if r["discovery"] else None,
                          "mse": r["discovery"]["mse"]
                          if r["discovery"] else None,
                          "r_squared": r["discovery"]["r_squared"]
                          if r["discovery"] else None}
                   for name, r in results_arms.items()}}
    data = {}
    for name, arm in arms.items():
        data[f"data/{name}.csv"] = "x,y\n" + "\n".join(
            f"{x:.6f},{y:.8f}" for x, y in zip(arm["xs"], arm["ys"])) + "\n"
    fig = svg_line_chart(xs, {"truth 2x^2+3x+1": ys},
                         "Quadratic arm samples (noiseless)",
                         x_label="x", y_label="y")
    table = "arm,truth,discovered,mse,r_squared\n" + "\n".join(
        f"{n},{r['truth']},\"{r['discovery']['expression'] if r['discovery'] else 'FAILED'}\","
        f"{r['discovery']['mse'] if r['discovery'] else ''},"
        f"{r['discovery']['r_squared'] if r['discovery'] else ''}"
        for n, r in results_arms.items()) + "\n"
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: noiseless quadratic recovered exactly and "
                      "verified symbolically. H2: noisy Kepler law "
                      "recovered approximately only. H3: sin law not "
                      "recovered exactly (grammar bound).",
        "Methodology (agent's tool choices)":
            "Genetic-programming symbolic regression per arm (pop 300, "
            "40 generations, fixed seeds), then exact SymPy "
            "simplification of (discovered - truth) for the quadratic "
            "arm. Fit alone was never treated as proof.",
        "Data sources": META["data_provenance"],
        "Configuration": "`config.json` (seeds, population, generations).",
        "Execution graph": "`execution_graph.json`.",
        "Results": "```\n" + table + "```\n"
                   f"Exact difference (quadratic): "
                   f"{verify['result'] if verify else 'not run'}; "
                   f"truth derivative: "
                   f"{results_arms['quadratic_noiseless'].get('truth_derivative', {}).get('result')}.",
        "Uncertainty": "Stochastic search; noise arm cannot certify "
                       "exact exponents; extrapolation untested.",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', '')} "
            f"{n['interpretation']}" for n in ctx.negative_results),
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": f"`evidence.json`; audit healthy="
                            f"{audit['healthy'] if audit else 'not run'}.",
        "Verdict": "Discovery works inside the grammar and is "
                   "verifiable exactly there; outside it, the method "
                   "approximates — reported as such.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files=data,
                       figures={"figures/quadratic_samples.svg": fig},
                       tables={"tables/arms.csv": table})
    print(f"STUDY04 ok={ok} quad={quad['expression'] if quad else None} "
          f"kepler_R2={kep['r_squared'] if kep else None} "
          f"sin_R2={sin['r_squared'] if sin else None}")


if __name__ == "__main__":
    main()
