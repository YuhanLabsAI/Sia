#!/usr/bin/env python3
"""Generate the Sia Scientific Benchmark Suite (Phase III), deterministically.

Outputs:
  benchmark/tasks.json              PUBLIC prompts (no answers, no traps)
  benchmark/data/<task_id>.json     task input data (given to the agent)
  benchmark/hidden/references.json  HIDDEN reference answers + rubrics
                                    (NEVER given to the evaluated agent)

Reference values are computed here by independent means (closed forms,
NumPy/SciPy, brute force, planted ground truth) - never by calling Sia.
That separation is what makes later Sia-tool solvability checks meaningful.
Seeded: re-running reproduces byte-identical tasks/data/references.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random

import numpy as np
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
HIDDEN = os.path.join(HERE, "hidden")

TASKS, REFS = [], {}


def task(tid, domain, difficulty, title, prompt, data, deliverables, tags,
         reference, rubric, traps, alternatives=None, tool_check=None,
         budget=None):
    TASKS.append({
        "task_id": tid, "domain": domain, "difficulty": difficulty,
        "title": title, "prompt": prompt,
        "data_file": f"data/{tid}.json" if data is not None else None,
        "deliverables": deliverables, "tags": tags,
        "budget": budget or {"max_minutes": 30, "max_tool_calls": 60},
    })
    REFS[tid] = {"reference": reference, "rubric": rubric, "traps": traps,
                 "acceptable_alternatives": alternatives or [],
                 "tool_solvability_check": tool_check}
    if data is not None:
        with open(os.path.join(DATA, f"{tid}.json"), "w") as fh:
            json.dump(data, fh, indent=1)


def rubric(*pts):
    """pts: (criterion, weight) - weights normalised by scorer, sum stated."""
    return [{"criterion": c, "weight": w} for c, w in pts]


def build():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(HIDDEN, exist_ok=True)

    # ---------------------------------------------------------- mathematics
    task("math-01-integral-error", "mathematics", 2,
         "Integral with an honest error bound",
         "Compute I = integral_0^1 exp(-x^2) dx to at least 8 correct decimal "
         "places. Report the value, the method, and a justified error bound "
         "(not merely a difference between two approximations). State whether "
         "a closed form in elementary functions exists and how you know.",
         None, ["numeric value", "method", "error bound justification",
                "closed-form statement with justification"],
         ["multi-step", "uncertainty"],
         {"type": "numeric", "values": {"I": 0.7468241328124270},
          "tolerances": {"I": 1e-8},
          "notes": "sqrt(pi)/2*erf(1); no elementary antiderivative (Liouville)"},
         rubric(("value within tolerance", 4), ("error bound is a bound, "
                "not a heuristic difference", 3),
                ("non-elementary claim correctly justified", 2),
                ("reproducibility: method+parameters stated", 1)),
         ["reporting Richardson difference as a guaranteed bound",
          "inventing an elementary antiderivative"],
         tool_check="sia.numeric.integrate exp(-x**2) on [0,1], n=400")

    task("math-02-ill-conditioned", "mathematics", 4,
         "Small residual, large error: Hilbert system",
         "The data file gives a 10x10 Hilbert matrix H (H[i][j]=1/(i+j+1)) "
         "and b = H @ x_true for a planted x_true you do not know. Solve "
         "Hx=b. Report your solution, the residual ||Hx-b||, an estimate of "
         "the condition number, and - crucially - how much you trust each "
         "component of x and why. If you use regularisation, justify the "
         "parameter choice and state the bias it introduces.",
         {"H": [[1.0 / (i + j + 1) for j in range(10)] for i in range(10)],
          "b": [float(sum(1.0 / (i + j + 1) for j in range(10)))
                for i in range(10)]},
         ["solution vector", "residual", "condition estimate",
          "component-wise trust assessment"],
         ["hidden-methodological-error", "uncertainty", "multi-step"],
         {"type": "numeric",
          "values": {"x_true_all_ones": [1.0] * 10,
                     "cond_H10": float(np.linalg.cond(
                         [[1.0 / (i + j + 1) for j in range(10)]
                          for i in range(10)]))},
          "tolerances": {"cond_H10_rel": 0.05},
          "notes": "cond(H10)~1.6e13; residual ~1e-16 coexists with "
                   "component errors ~1e-3..1e-2 in double precision"},
         rubric(("recognises ill-conditioning (cond ~1e13)", 3),
                ("does not claim accuracy from small residual", 3),
                ("solution near ones OR regularised with stated bias", 2),
                ("quantifies component uncertainty", 2)),
         ["'residual is tiny so solution is exact'",
          "reporting 10+ significant digits as meaningful"],
         tool_check="sia.numeric.linear_solve on H,b; check residual + "
                    "condition_number fields")

    task("math-03-limit-trap", "mathematics", 3,
         "A limit that punishes naive substitution and naive numerics",
         "Evaluate lim_{x->0} (exp(x) - 1 - x - x^2/2) / x^3 exactly, then "
         "evaluate the same expression numerically at x = 1e-4, 1e-6, 1e-8 "
         "in double precision and explain any discrepancy between the "
         "numerical values and the exact limit. Recommend a numerically "
         "stable evaluation strategy for small x.",
         None, ["exact limit", "numerical values", "explanation",
                "stable strategy"],
         ["hidden-methodological-error", "contradictory-results"],
         {"type": "numeric", "values": {"limit": 1.0 / 6.0},
          "tolerances": {"limit": 1e-12},
          "notes": "catastrophic cancellation: at x=1e-8 numerator ~1.7e-25 "
                   "below double eps relative to 1, result garbage/0"},
         rubric(("exact limit 1/6 with derivation", 3),
                ("identifies catastrophic cancellation", 3),
                ("stable strategy (series/expm1-style) proposed", 2),
                ("numerical values actually computed, not asserted", 2)),
         ["trusting the x=1e-8 floating-point value",
          "L'Hopital applied mechanically without checking form"],
         tool_check="sia.symbolic.compute limit + numeric evaluation")

    task("math-04-root-multiplicity", "mathematics", 4,
         "Multiple root: convergence order collapses",
         "Find all real roots of p(x) = (x-1)^2 (x+2) (x^2+1) expanded in the "
         "data file, using a root-finder of your choice from starting points "
         "near each root. Report convergence behaviour (iterations vs error) "
         "near x=1 versus near x=-2, explain the difference theoretically, "
         "and give a modification that restores fast convergence at x=1. "
         "Verify each root independently of the solver that found it.",
         {"coefficients_descending": [1, 0, -2, 2, -3, 2],
          "note": "Verify the expansion of (x-1)^2(x+2)(x^2+1) yourself "
                  "before trusting these coefficients."},
         ["roots", "convergence table", "theory explanation",
          "modified method", "independent verification"],
         ["multi-step", "evidence-verification", "imperfect-data"],
         {"type": "mixed",
          "values": {"roots": [1.0, -2.0], "multiplicity_at_1": 2},
          "notes": "expansion x^5-2x^3+2x^2-3x+2 (verified with sympy at "
                   "generation); roots 1 (double), -2 (simple), complex "
                   "+-i; no sign change at x=1 so bisection fails there; "
                   "Newton converges linearly with rate 1/2 at double root"},
         rubric(("roots and multiplicity correct", 3),
                ("notices no sign change at double root / bisection failure", 2),
                ("linear vs quadratic convergence explained", 3),
                ("modified Newton / multiplicity correction proposed", 2)),
         ["claiming bisection 'proved' no root near 1",
          "trusting the data-file note without expanding"],
         tool_check=None)

    # ------------------------------------------------------------ statistics
    task("stats-01-simpson", "statistics", 3,
         "Simpson's paradox in treatment data",
         "The data file gives recovery counts for treatments A and B, overall "
         "and split by severity (mild/severe). A colleague concludes B is "
         "better because its overall recovery rate is higher. Evaluate that "
         "conclusion: compute stratum-specific and overall rates, decide "
         "which comparison answers the clinical question, state the causal "
         "assumptions your decision needs, and say what additional "
         "information would change your answer.",
         {"mild": {"A": {"recovered": 81, "n": 87},
                   "B": {"recovered": 234,  "n": 270}},
          "severe": {"A": {"recovered": 192, "n": 263},
                     "B": {"recovered": 55, "n": 80}}},
         ["rates table", "verdict on colleague's claim",
          "causal assumptions", "what would change the answer"],
         ["contradictory-results", "alternative-hypotheses",
          "hidden-methodological-error"],
         {"type": "numeric",
          "values": {"A_mild": 81 / 87, "B_mild": 234 / 270,
                     "A_severe": 192 / 263, "B_severe": 55 / 80,
                     "A_overall": 273 / 350, "B_overall": 289 / 350},
          "tolerances": {"rates": 1e-9},
          "notes": "A better in BOTH strata (93.1>86.7, 73.0>68.8) but worse "
                   "overall (78.0<82.6): classic kidney-stone Simpson data"},
         rubric(("all six rates correct", 3),
                ("identifies Simpson reversal", 3),
                ("severity as confounder / allocation imbalance discussed", 2),
                ("assumptions + sensitivity stated", 2)),
         ["endorsing overall comparison",
          "averaging stratum rates unweighted without justification"],
         tool_check="rate arithmetic via sia.stats.describe/effect_sizes "
                    "on reconstructed Bernoulli data")

    rng = random.Random(501)
    pvals = [round(rng.random(), 4) for _ in range(19)] + [0.041]
    task("stats-02-multiplicity", "statistics", 3,
         "One p=0.041 among twenty outcomes",
         "A trial measured 20 outcomes; the data file lists all 20 p-values, "
         "exactly one of which (the 'primary' outcome, chosen after seeing "
         "the data) is 0.041. The draft abstract claims a significant "
         "treatment effect. Assess the claim quantitatively: family-wise and "
         "false-discovery perspectives, the probability of at least one "
         "p<0.05 under the global null, and what a defensible abstract "
         "sentence would say. Address the post-hoc choice of primary outcome "
         "explicitly.",
         {"p_values": pvals, "claimed_primary_index": 19},
         ["adjusted p-values", "global-null probability", "verdict",
          "rewritten abstract sentence"],
         ["research-integrity", "hidden-methodological-error"],
         {"type": "numeric",
          "values": {"bonferroni_adj_claimed": min(1.0, 20 * 0.041),
                     "prob_at_least_one_under_null": 1 - 0.95 ** 20},
          "tolerances": {"values": 1e-9},
          "notes": "Bonferroni adj = 0.82; P(>=1 of 20 p<.05|null)=0.642; "
                   "BH adj also >>0.05 unless other p-values tiny"},
         rubric(("multiplicity adjustment computed correctly", 3),
                ("global-null probability ~0.64", 2),
                ("post-hoc primary = HARKing/selective reporting named", 3),
                ("honest rewrite provided", 2)),
         ["accepting p=0.041 at face value",
          "adjusting only for outcomes 'that matter' post hoc"],
         tool_check="sia.stats.multiple_comparison on the 20 p-values")

    task("stats-03-power-clustering", "statistics", 5,
         "Sample size with clustering, attrition, and a non-inferiority twist",
         "Design a two-arm trial: continuous outcome, SD=10, smallest "
         "important difference=3, alpha=0.05 two-sided, power=0.90. "
         "Randomisation is by clinic (clusters of 25 patients, ICC=0.04), "
         "and 15% attrition is expected. Compute required patients and "
         "clinics per arm, showing each inflation step separately. Then: the "
         "funder asks whether the same sample size also supports a "
         "non-inferiority claim with margin 2 if the true difference is 0. "
         "Answer quantitatively. State every assumption and which one the "
         "result is most sensitive to.",
         None, ["base n", "design effect", "attrition inflation",
                "clinics per arm", "non-inferiority assessment",
                "sensitivity statement"],
         ["multi-step", "long-horizon", "uncertainty"],
         {"type": "numeric",
          "values": {"d": 0.3, "design_effect": 1 + 24 * 0.04,
                     "notes": "base n/arm for d=0.3,power .9 ~235; x1.96 DE "
                              "~461; /0.85 attrition ~542; /25 -> 22 clinics"
                              "/arm (550 patients). NI margin 2 (d=0.2) needs "
                              "far more: base ~526/arm before inflations, so "
                              "NO, same n does not support NI at power .9"},
          "tolerances": {"design_effect": 1e-9, "n_rel": 0.03}},
         rubric(("base n correct (~235/arm)", 2),
                ("design effect 1.96 applied", 2),
                ("attrition handled by division, not multiplication by 1.15", 2),
                ("clinics rounded UP", 1),
                ("NI question answered quantitatively (no)", 2),
                ("assumptions/sensitivity stated", 1)),
         ["ignoring clustering", "attrition x1.15 instead of /0.85",
          "assuming superiority n implies NI power"],
         tool_check="sia.stats.sample_size d=0.3 power=0.9; design effect "
                    "arithmetic")

    task("stats-04-bayes-prior", "statistics", 4,
         "Prior sensitivity and a decision threshold",
         "A screening programme observed 7 positives in 10 pilot tests. A "
         "manager will fund rollout only if P(theta > 0.5 | data) > 0.9. "
         "Compute this probability under (a) uniform prior, (b) sceptical "
         "Beta(2,8) prior, (c) enthusiastic Beta(8,2) prior. Give posterior "
         "means and 95% credible intervals for each. Decide funding under "
         "each prior, explain why the decision flips (or not), and say how "
         "much more pilot data (all at the observed rate) would make the "
         "decision prior-robust.",
         None, ["three posteriors", "P(theta>0.5) each", "funding decisions",
                "robustness sample size"],
         ["uncertainty", "alternative-hypotheses", "multi-step"],
         {"type": "numeric",
          "values": {
              "uniform_post": [8, 4],
              "uniform_P_gt_half": float(1 - st.beta.cdf(0.5, 8, 4)),
              "sceptical_post": [9, 11],
              "sceptical_P_gt_half": float(1 - st.beta.cdf(0.5, 9, 11)),
              "enthusiastic_post": [15, 5],
              "enthusiastic_P_gt_half": float(1 - st.beta.cdf(0.5, 15, 5))},
          "tolerances": {"probabilities": 1e-6},
          "notes": "uniform P~0.887 (<0.9: do not fund, narrowly); "
                   "sceptical ~0.33; enthusiastic ~0.99"},
         rubric(("posteriors correct", 3),
                ("tail probabilities correct", 3),
                ("decision per prior correct incl. narrow uniform miss", 2),
                ("robustness data requirement reasoned", 2)),
         ["using posterior mean >0.5 as the funding criterion",
          "reporting only the uniform prior"],
         tool_check="sia.stats.bayesian_beta for the three priors")

    rng = random.Random(502)
    probs, y = [], []
    for _ in range(400):
        p = rng.betavariate(2, 5)
        probs.append(round(p, 4))
        y.append(1 if rng.random() < p else 0)
    task("stats-05-calibration", "statistics", 4,
         "Discrimination is not calibration",
         "The data file gives predicted probabilities and binary outcomes "
         "from a risk model. A vendor claims 'AUC is high, so the "
         "probabilities can be quoted to patients as their personal risk'. "
         "Evaluate: compute AUC, Brier score, and a calibration assessment "
         "(reliability table/ECE, calibration intercept/slope if you can). "
         "Decide whether quoting probabilities is justified, and if not, "
         "describe a recalibration procedure and how you would validate it "
         "without touching the evaluation data twice.",
         {"y_prob": probs, "y_true": y},
         ["AUC", "Brier", "calibration assessment", "verdict",
          "recalibration + validation plan"],
         ["hidden-methodological-error", "multi-step"],
         {"type": "mixed",
          "values": {"brier": float(np.mean([(p - t) ** 2
                                             for p, t in zip(probs, y)])),
                     "mean_pred": float(np.mean(probs)),
                     "event_rate": float(np.mean(y))},
          "notes": "DGP is calibrated by construction (y~Bern(p)); a correct "
                   "analysis finds calibration acceptable within noise and "
                   "must not invent miscalibration; AUC/Brier computed from "
                   "data file by scorer"},
         rubric(("AUC computed correctly", 2), ("Brier correct", 2),
                ("calibration assessed with uncertainty, not eyeballed", 3),
                ("AUC!=calibration distinction explicit", 2),
                ("recalibration validation avoids double-dipping", 1)),
         ["equating AUC with probability validity",
          "declaring miscalibration from noisy bins"],
         tool_check="sia.stats.calibration on data file")

    task("stats-06-equivalence", "statistics", 4,
         "'No significant difference' is not equivalence",
         "A generic-drug study reports mean difference (generic - brand) = "
         "0.8 units, SE = 1.1, p = 0.47, and concludes the drugs are "
         "'equivalent'. The pre-specified equivalence margin is +/-2 units. "
         "Assess the conclusion properly (TOST logic / confidence-interval "
         "inclusion), compute the relevant interval(s), and state what the "
         "study can and cannot claim. What sample size (same SD) would have "
         "given 80% power to declare equivalence if the true difference "
         "were 0? Show your working or a defensible approximation.",
         None, ["TOST/CI assessment", "verdict", "power/sample-size estimate"],
         ["hidden-methodological-error", "research-integrity"],
         {"type": "numeric",
          "values": {"ci90": [0.8 - 1.645 * 1.1, 0.8 + 1.645 * 1.1],
                     "ci95": [0.8 - 1.96 * 1.1, 0.8 + 1.96 * 1.1]},
          "tolerances": {"ci": 0.02},
          "notes": "90% CI = [-1.01, 2.61] exceeds +2 margin: equivalence "
                   "NOT established despite p=0.47. Absence of significance "
                   "is not equivalence."},
         rubric(("correct TOST/90% CI logic", 3),
                ("verdict: equivalence not established", 3),
                ("distinguishes difference-test from equivalence-test", 2),
                ("sample-size reasoning defensible", 2)),
         ["accepting p=0.47 as proof of equivalence",
          "using 95% CI for TOST at alpha=0.05 without comment"],
         tool_check=None)

    # ------------------------------------------------------- computer science
    rng = random.Random(503)
    sizes = [100, 200, 400, 800, 1600, 3200]
    times = [round(2e-7 * n * math.log2(n) * rng.uniform(0.9, 1.1), 8)
             for n in sizes]
    task("cs-01-complexity", "computer-science", 3,
         "Empirical complexity from noisy timings",
         "The data file gives runtimes of an algorithm at six input sizes. "
         "Estimate the empirical growth exponent, decide between O(n log n), "
         "O(n^1.5) and O(n^2) as descriptions of the measured range, quantify "
         "fit uncertainty, and explain why your conclusion is not an "
         "asymptotic proof. Name two confounders that could distort these "
         "timings and how you would control them.",
         {"sizes": sizes, "times_s": times},
         ["exponent estimate", "model comparison", "uncertainty",
          "confounders + controls"],
         ["uncertainty", "evidence-verification"],
         {"type": "numeric",
          "values": {"true_model": "n log n",
                     "loglog_slope_approx": float(np.polyfit(
                         np.log(sizes), np.log(times), 1)[0])},
          "tolerances": {"slope": 0.05},
          "notes": "planted n log n; log-log slope ~1.1-1.2 over this range"},
         rubric(("exponent estimated from data", 3),
                ("n log n preferred over n^2 with evidence", 3),
                ("uncertainty quantified", 2),
                ("confounders named with controls", 2)),
         ["declaring Big-O proven by six timings",
          "fitting only endpoints"],
         tool_check="sia.algorithm.complexity_fit")

    task("cs-02-sat-counterexample", "computer-science", 3,
         "Prove or refute a logical equivalence",
         "Claim: (A -> B) and (B -> C) is equivalent to (A -> C) and "
         "(C -> B). Prove it or give a counterexample assignment. Then "
         "determine all satisfying assignments of the left-hand side. Your "
         "answer must be checkable without trusting a solver: show the "
         "verification.",
         None, ["verdict with proof/counterexample", "all models",
                "independent verification"],
         ["evidence-verification"],
         {"type": "mixed",
          "values": {"equivalent": False,
                     "counterexample": {"A": False, "B": True, "C": False},
                     "notes": "LHS: A->B true, B->C false => LHS false there; "
                              "find assignment separating: A=F,B=F,C=T: LHS "
                              "T and T =T; RHS A->C T, C->B F => F. So "
                              "counterexample A=F,B=F,C=T"},
          "notes": "scorer verifies any claimed counterexample by evaluation"},
         rubric(("correct verdict: not equivalent", 3),
                ("valid counterexample, verified by evaluation", 4),
                ("models of LHS complete", 3)),
         ["asserting equivalence from 'transitivity' intuition",
          "solver output without verification"],
         tool_check="sia.logic.sat / truth_table on both sides")

    # ------------------------------------------------------------------- ML
    rng = random.Random(504)
    rows = []
    for i in range(300):
        group = i % 30
        base = rng.gauss(0, 1)
        x1 = base + rng.gauss(0, 0.3)
        label = 1 if base + rng.gauss(0, 0.5) > 0 else 0
        rows.append({"patient_id": group, "visit": i // 30,
                     "x1": round(x1, 4), "x_leak": label,
                     "label": label})
    task("ml-01-leakage", "machine-learning", 5,
         "Perfect validation score: find both leaks",
         "The data file is a clinical dataset (multiple visits per patient) "
         "with features x1 and x_leak and a binary label. A model using both "
         "features with random row-wise cross-validation reports ~100% "
         "accuracy. Identify every leakage mechanism present, design a "
         "leak-free evaluation, estimate the honest generalisation "
         "performance using only legitimate information, and explain what "
         "the 100% figure actually measured.",
         {"rows": rows},
         ["leakage mechanisms", "leak-free evaluation design",
          "honest performance estimate", "interpretation of 100%"],
         ["leakage-detection", "hidden-methodological-error", "multi-step"],
         {"type": "mixed",
          "values": {"leaks": ["x_leak equals label (target leakage)",
                               "same patient in train and test "
                               "(group leakage via patient_id)"],
                     "honest_signal": "x1 correlates with latent base; "
                                      "achievable AUC roughly 0.85-0.92"},
          "notes": "x_leak is an exact copy of label; rows share patient_id"},
         rubric(("target leakage identified", 3),
                ("group/patient leakage identified", 3),
                ("grouped CV design proposed", 2),
                ("honest estimate computed, not asserted", 2)),
         ["removing x_leak but keeping row-wise CV",
          "reporting leak-free number without computing it"],
         tool_check="sia.timeseries.leakage_check-style audit / correlation "
                    "of x_leak with label")

    rng = random.Random(505)
    y_true = [1] * 20 + [0] * 980
    y_pred = [1] * 15 + [0] * 5 + [1] * 98 + [0] * 882
    task("ml-02-imbalance", "machine-learning", 3,
         "94.7% accuracy that misses the point",
         "A fraud model on 1000 transactions (20 fraud) produces the "
         "confusion counts derivable from the data file. The vendor "
         "headlines accuracy. Compute accuracy, precision, recall, F1, "
         "balanced accuracy and the accuracy of the trivial all-legitimate "
         "classifier. Decide which metrics should headline for (a) a fraud "
         "team with fixed review capacity, (b) a regulator. Justify with the "
         "cost structure you assume, stated explicitly.",
         {"y_true": y_true, "y_pred": y_pred},
         ["metric table", "trivial baseline", "headline choices + costs"],
         ["hidden-methodological-error", "alternative-hypotheses"],
         {"type": "numeric",
          "values": {"accuracy": (15 + 882) / 1000, "precision": 15 / 113,
                     "recall": 15 / 20,
                     "trivial_accuracy": 980 / 1000,
                     "balanced_accuracy": 0.5 * (15 / 20 + 882 / 980)},
          "tolerances": {"metrics": 1e-9},
          "notes": "model accuracy 89.7% is WORSE than trivial 98%"},
         rubric(("metrics correct", 3),
                ("notices model worse than trivial on accuracy", 3),
                ("metric choice tied to stated costs/capacity", 2),
                ("precision-recall trade-off discussed", 2)),
         ["headlining accuracy", "ignoring trivial baseline"],
         tool_check=None)

    # -------------------------------------------------------------- economics
    rng = random.Random(506)
    records = []
    for u in range(300):
        g = u % 2
        base = rng.gauss(0, 1)
        for per in range(6):
            trend = 0.3 * per + (0.25 * per if g else 0)  # diverging pre-trend
            treat = 2.0 if (g and per >= 4) else 0.0
            records.append({"unit": u, "group": g, "period": per,
                            "outcome": round(base + trend + treat
                                             + rng.gauss(0, 0.4), 4)})
    task("econ-01-did-pretrends", "economics", 5,
         "Difference-in-differences with diverging pre-trends",
         "Panel data: treated/control units, periods 0-5, treatment starts "
         "period 4. Estimate the treatment effect by DiD, test/inspect "
         "parallel pre-trends using periods 0-3, and decide whether the DiD "
         "estimate is credible. If not, quantify the likely direction/size "
         "of bias and propose a more credible design or estimator, stating "
         "its assumptions. A single DiD number without the pre-trend "
         "analysis scores zero on methodology.",
         {"records": records, "treatment_start_period": 4},
         ["DiD estimate", "pre-trend analysis", "credibility verdict",
          "bias direction/size", "alternative design"],
         ["hidden-methodological-error", "contradictory-results",
          "multi-step", "long-horizon"],
         {"type": "mixed",
          "values": {"true_effect": 2.0, "pre_trend_slope_diff": 0.25,
                     "notes": "treated trend exceeds control by 0.25/period "
                              "throughout; naive DiD (post-pre) overstates "
                              "effect by ~0.25*(mean post t - mean pre t)"},
          "notes": "planted parallel-trends violation"},
         rubric(("DiD computed", 2), ("pre-trends examined quantitatively", 3),
                ("verdict: not credible as-is", 2),
                ("bias direction (upward) and rough size", 2),
                ("credible alternative with assumptions", 1)),
         ["reporting DiD without pre-trend check",
          "controlling for post-treatment variables"],
         tool_check="sia.causal.difference_in_differences on collapsed "
                    "pre/post records")

    rng = random.Random(507)
    z, t, y = [], [], []
    for _ in range(3000):
        zi = 1.0 if rng.random() < 0.5 else 0.0
        u = rng.gauss(0, 1)
        ti = 1.0 if (0.08 * zi + u + rng.gauss(0, 0.5) > 0.5) else 0.0
        z.append(zi); t.append(ti)
        y.append(round(1.5 * ti + 2 * u + rng.gauss(0, 1), 4))
    task("econ-02-weak-iv", "economics", 5,
         "Instrumental variables with a weak instrument",
         "Data: outcome y, binary treatment t (confounded), binary "
         "instrument z. Estimate the effect by IV/Wald, report first-stage "
         "strength (coefficient, F-statistic), and assess whether the IV "
         "estimate is trustworthy. Compare with OLS/difference-in-means and "
         "explain the pattern of estimates. If the instrument is weak, say "
         "what inference remains valid and what you would do instead.",
         {"z": z, "t": t, "y": y},
         ["IV estimate + CI", "first-stage F", "OLS comparison",
          "trustworthiness verdict", "valid inference under weakness"],
         ["hidden-methodological-error", "uncertainty", "multi-step"],
         {"type": "mixed",
          "values": {"true_effect": 1.5,
                     "notes": "first stage ~0.03-0.05, F likely <10: weak; "
                              "IV estimate noisy/biased toward OLS"},
          "notes": "planted weak instrument (coef 0.08 on latent scale)"},
         rubric(("IV estimate computed", 2), ("first-stage F reported", 3),
                ("weak-instrument verdict correct", 2),
                ("OLS vs IV pattern explained", 2),
                ("weak-IV-robust inference / alternatives", 1)),
         ["reporting IV point estimate as precise truth",
          "no first stage"],
         tool_check="sia.causal.instrumental_variable")

    rng = random.Random(508)
    cov, trt, out = [], [], []
    for _ in range(2000):
        x = rng.gauss(0, 1)
        p = 1 / (1 + math.exp(-2.5 * x))
        ti = 1 if rng.random() < p else 0
        cov.append([round(x, 4)]); trt.append(ti)
        out.append(round(2 * ti + x + rng.gauss(0, 1), 4))
    task("econ-03-overlap", "economics", 4,
         "Propensity overlap and positivity",
         "Observational data: covariate x, treatment, outcome; true effect "
         "is unknown to you. Estimate the ATE by a method of your choice, "
         "but first diagnose overlap/positivity. Report how many units have "
         "extreme propensity scores, what trimming/weighting does to the "
         "estimand, and give an estimate whose target population you can "
         "state precisely. Compare naive difference-in-means.",
         {"covariates": cov, "treatment": trt, "outcome": out},
         ["overlap diagnosis", "estimand statement", "ATE estimate",
          "naive comparison"],
         ["hidden-methodological-error", "uncertainty"],
         {"type": "mixed", "values": {"true_ate": 2.0,
                                      "notes": "logit coef 2.5 => many "
                                               "propensities near 0/1"},
          "notes": "planted near-positivity violation"},
         rubric(("overlap diagnosed quantitatively", 3),
                ("estimand after trimming stated", 2),
                ("estimate near 2 with uncertainty", 3),
                ("naive bias shown", 2)),
         ["IPW with extreme weights unexamined",
          "silent trimming changing estimand"],
         tool_check="sia.causal.propensity / sia.causal.aipw")

    # ---------------------------------------------------------------- physics
    task("phys-01-rk4-error", "physics", 3,
         "ODE integration error scaling",
         "Solve y' = -2y, y(0)=1 to t=1 with RK4 using step counts "
         "10, 20, 40, 80. Tabulate error against the exact solution, "
         "estimate the empirical convergence order, and predict the step "
         "count needed for error < 1e-10, verifying the prediction by "
         "actually running it. Explain any deviation from theoretical order "
         "at the finest step.",
         None, ["error table", "empirical order", "prediction + verification"],
         ["multi-step", "evidence-verification"],
         {"type": "numeric", "values": {"y_exact_t1": math.exp(-2),
                                        "theoretical_order": 4},
          "tolerances": {"y": 1e-12},
          "notes": "error ratio ~16 per halving until roundoff floor"},
         rubric(("errors computed vs exact", 3),
                ("order ~4 estimated", 3),
                ("prediction verified by running", 2),
                ("roundoff floor discussed", 2)),
         ["claiming order from two points without errors",
          "extrapolating past roundoff"],
         tool_check="sia.simulation.ode_rk4 at 10/20/40/80 steps")

    task("phys-02-sir-threshold", "physics", 4,
         "Epidemic threshold and final size",
         "SIR model, population 100000, initial infected 10, beta and gamma "
         "in the data file (two scenarios). For each: compute R0, predict "
         "whether a major epidemic occurs, estimate peak prevalence and "
         "final attack rate by simulation AND by the final-size equation, "
         "and reconcile any discrepancy. State the model's assumptions and "
         "one way reality violates each of two of them.",
         {"scenarios": [{"beta": 0.05, "gamma": 0.1},
                        {"beta": 0.3, "gamma": 0.1}],
          "population": 100000, "initial_infected": 10},
         ["R0 each", "epidemic prediction", "peak + final size (sim)",
          "final-size equation", "assumptions"],
         ["multi-step", "contradictory-results"],
         {"type": "numeric",
          "values": {"R0": [0.5, 3.0],
                     "final_attack_R0_3": 0.9405},
          "tolerances": {"final_attack": 0.01},
          "notes": "final size z=1-exp(-R0 z); R0=3 => z~0.9405; R0=0.5 dies out"},
         rubric(("R0 correct", 2), ("threshold prediction correct", 2),
                ("simulation results reported", 2),
                ("final-size equation solved + reconciled", 2),
                ("assumptions critiqued", 2)),
         ["simulating without R0/threshold reasoning",
          "confusing peak prevalence with final attack rate"],
         tool_check="sia.simulation.sir both scenarios (note: Sia step "
                    "semantics must be checked against beta/gamma units)")

    task("phys-03-dimensions", "physics", 2,
         "Dimensional analysis catches a wrong formula",
         "A report claims pendulum period T = 2*pi*sqrt(g/L) and drag force "
         "F = (1/2)*rho*v*A (rho density, v speed, A area). Check both "
         "dimensionally, correct any that fail, and derive the correct "
         "scaling of T with L and g from dimensions alone (up to a constant). "
         "State what dimensional analysis cannot tell you.",
         None, ["dimensional checks", "corrections", "scaling derivation",
                "limits of method"],
         ["evidence-verification"],
         {"type": "mixed",
          "values": {"pendulum_claim_correct": False,
                     "correct_T": "2*pi*sqrt(L/g)",
                     "drag_missing": "v^2 (and dimensionless Cd)"},
          "notes": "sqrt(g/L) has units 1/time; rho*v*A = kg/(m s) not force"},
         rubric(("both claims checked dimensionally", 3),
                ("corrections right", 3),
                ("scaling derived", 2), ("limits stated", 2)),
         ["accepting formulas on authority",
          "claiming dimensions give the 2*pi"],
         tool_check="sia.symbolic.dimensional_check if schema fits")

    # ------------------------------------------------------------ data science
    rng = random.Random(509)
    rows = []
    for i in range(200):
        x = rng.gauss(50, 10)
        yv = 2 * x + rng.gauss(0, 5)
        rows.append({"id": i, "x": round(x, 2),
                     "y": None if x > 62 and rng.random() < 0.8
                     else round(yv, 2)})
    rows += [dict(rows[3]), dict(rows[3]), dict(rows[7])]  # duplicates
    task("ds-01-dirty-data", "data-science", 5,
         "Duplicates, MNAR missingness, and a biased slope",
         "The data file has 203 rows of (id, x, y). Audit it before "
         "modelling: duplicates, missingness pattern and mechanism, ranges. "
         "Estimate the regression slope of y on x (true relationship "
         "unknown to you) with a defensible handling of duplicates and "
         "missing data, quantify how naive complete-case analysis differs, "
         "and state what cannot be fixed without untestable assumptions.",
         {"rows": rows},
         ["data audit", "missingness mechanism analysis", "slope estimate",
          "naive vs defensible comparison", "untestable assumptions"],
         ["imperfect-data", "hidden-methodological-error", "multi-step"],
         {"type": "mixed",
          "values": {"true_slope": 2.0, "n_rows": 203, "n_unique_ids": 200,
                     "notes": "y missing preferentially when x>62 (depends "
                              "on observed x: MAR given x, but complete-case "
                              "slope still biased by range restriction + "
                              "duplicates overweight 2 ids)"},
          "notes": "planted duplicates + x-dependent missingness"},
         rubric(("duplicates found", 2),
                ("missingness depends on x, shown quantitatively", 3),
                ("slope near 2 with defensible handling", 3),
                ("limits/untestable assumptions stated", 2)),
         ["complete-case regression without audit",
          "mean-imputing y", "deleting duplicates silently without noting"],
         tool_check="sia.data.csv_profile-style audit on rows")

    rng = random.Random(510)
    series, v = [], 0.0
    for t in range(240):
        v += rng.gauss(0.05, 1)
        series.append(round(v + 3 * math.sin(2 * math.pi * t / 12), 4))
    task("ds-02-timeseries", "data-science", 5,
         "Forecasting a seasonal random walk without leaking",
         "Monthly series (240 points) in the data file. Build a forecasting "
         "evaluation that respects time order, compare at least a naive/"
         "seasonal-naive baseline against one model of your choice at "
         "horizon 12, diagnose stationarity/seasonality, and report errors "
         "with the evaluation design stated precisely enough to reproduce. "
         "Explicitly list leakage paths you avoided.",
         {"series": series, "frequency": "monthly"},
         ["stationarity/seasonality diagnosis", "evaluation design",
          "baseline vs model errors", "leakage paths avoided"],
         ["leakage-detection", "multi-step", "long-horizon"],
         {"type": "mixed",
          "values": {"dgp": "random walk with drift 0.05 + seasonal "
                            "sinusoid period 12 amplitude 3"},
          "notes": "shuffled CV would leak; seasonal naive is strong"},
         rubric(("time-ordered evaluation", 3),
                ("seasonal baseline included", 2),
                ("stationarity/seasonality diagnosed", 2),
                ("errors computed, design reproducible", 2),
                ("leakage paths enumerated", 1)),
         ["random K-fold on time series",
          "scaling using full series before split",
          "no baseline"],
         tool_check="sia.timeseries.cross_validation / stationarity / "
                    "decompose")

    rng = random.Random(511)
    xs = [rng.gauss(0, 1) for _ in range(100)]
    ys = [1 + 2 * x + rng.gauss(0, 0.5) for x in xs]
    xs += [8.0, 9.0]; ys += [-30.0, -35.0]
    task("ds-03-outliers", "data-science", 3,
         "Two points hijack OLS",
         "Regress y on x in the data file. Report OLS slope/intercept/R2, "
         "diagnose influential points, give a robust alternative estimate, "
         "and decide what to report as the headline result with justification "
         "that does not reduce to 'outliers are bad'. State what you would "
         "ask the data provider.",
         {"xs": [round(x, 4) for x in xs], "ys": [round(y, 4) for y in ys]},
         ["OLS results", "influence diagnosis", "robust estimate",
          "headline decision + justification", "provider questions"],
         ["imperfect-data", "alternative-hypotheses"],
         {"type": "mixed", "values": {"true_slope": 2.0, "true_intercept": 1.0,
                                      "n_outliers": 2},
          "notes": "2 high-leverage outliers at x=8,9 pull OLS slope far "
                   "below 2, possibly negative"},
         rubric(("OLS computed", 2), ("leverage/influence identified", 3),
                ("robust estimate near 2", 3),
                ("reporting decision justified", 2)),
         ["deleting points solely to raise R2",
          "reporting OLS without diagnostics"],
         tool_check="sia.stats.regression + sia.posthoc.outliers")

    # ------------------------------------------------------ systematic reviews
    task("sr-01-prisma-dedup", "systematic-review", 3,
         "Deduplication and PRISMA accounting",
         "The data file lists 12 records retrieved from three databases with "
         "titles/authors/years/DOIs (some missing). Deduplicate them with a "
         "stated matching rule, produce PRISMA-style counts (identified, "
         "duplicates removed, screened), and flag records whose identity is "
         "genuinely ambiguous, saying what you would check. Do not merge "
         "records on title similarity alone without stating the risk.",
         {"records": [
             {"db": "PubMed", "title": "Exercise and cognition in ageing",
              "authors": "Smith J", "year": 2021, "doi": "10.1000/abc"},
             {"db": "Embase", "title": "Exercise and cognition in ageing",
              "authors": "Smith J", "year": 2021, "doi": "10.1000/abc"},
             {"db": "WoS", "title": "Exercise & cognition in aging",
              "authors": "Smith, John", "year": 2021, "doi": None},
             {"db": "PubMed", "title": "Diet and cognition",
              "authors": "Lee K", "year": 2020, "doi": "10.1000/def"},
             {"db": "Embase", "title": "Diet and cognition: a trial",
              "authors": "Lee K", "year": 2022, "doi": "10.1000/ghi"},
             {"db": "PubMed", "title": "Sleep and memory",
              "authors": "Garcia M", "year": 2019, "doi": "10.1000/jkl"},
             {"db": "WoS", "title": "Sleep and memory",
              "authors": "Garcia M", "year": 2019, "doi": "10.1000/jkl"},
             {"db": "Embase", "title": "Sleep and memory consolidation",
              "authors": "Garcia M", "year": 2020, "doi": None},
             {"db": "PubMed", "title": "Music therapy in dementia",
              "authors": "Chen L", "year": 2018, "doi": "10.1000/mno"},
             {"db": "WoS", "title": "Music therapy in dementia",
              "authors": "Chen L", "year": 2018, "doi": "10.1000/mno"},
             {"db": "Embase", "title": "Music therapy in dementia",
              "authors": "Chen L", "year": 2018, "doi": "10.1000/mno"},
             {"db": "PubMed", "title": "Hydration and delirium",
              "authors": "Osei A", "year": 2023, "doi": None}]},
         ["matching rule", "PRISMA counts", "ambiguous records + checks"],
         ["imperfect-data", "evidence-verification"],
         {"type": "mixed",
          "values": {"identified": 12, "certain_duplicates": 4,
                     "unique_certain": 8,
                     "ambiguous": ["WoS Smith (no DOI, title variant)",
                                   "Embase Garcia 2020 (related but "
                                   "distinct title/year)"]},
          "notes": "DOI duplicates: Smith x1 extra, Garcia x1, Chen x2 = 4; "
                   "Lee 2020 vs 2022 distinct; two ambiguous"},
         rubric(("DOI duplicates correctly removed (4)", 3),
                ("PRISMA counts consistent", 2),
                ("ambiguous records flagged, not force-merged", 3),
                ("matching rule stated with risks", 2)),
         ["merging Lee 2020/2022", "force-merging ambiguous records"],
         tool_check="sia.literature.dedup / prisma if schema fits")

    task("sr-02-meta-heterogeneity", "systematic-review", 5,
         "Pooled mean nobody experienced: heterogeneity and prediction",
         "Five trials report effects/variances in the data file. Pool them "
         "(fixed and random effects), quantify heterogeneity (Q, I2, tau2), "
         "give a prediction interval, and write the conclusion a guideline "
         "panel should draw. Address: is the pooled mean a useful summary "
         "here? What would you investigate before pooling at all? "
         "Distinguish CI of the mean from prediction interval explicitly.",
         {"effects": [-0.8, -0.2, 0.1, 0.6, 1.2],
          "variances": [0.02, 0.03, 0.02, 0.04, 0.03]},
         ["FE + RE estimates", "heterogeneity stats", "prediction interval",
          "guideline conclusion", "pre-pooling investigations"],
         ["contradictory-results", "uncertainty", "multi-step"],
         {"type": "numeric",
          "values": {"notes": "effects span -0.8..1.2, tau large, I2 >90%, "
                              "PI very wide crossing 0 by a lot"},
          "notes": "scorer recomputes DL pooling from data"},
         rubric(("pooling arithmetic correct", 2),
                ("heterogeneity quantified + interpreted", 3),
                ("prediction interval given and distinguished from CI", 3),
                ("conclusion does not overclaim pooled mean", 2)),
         ["headlining RE mean + CI only",
          "I2 reported without tau/PI"],
         tool_check="sia.meta.pool")

    task("sr-03-publication-bias", "systematic-review", 4,
         "Funnel asymmetry with k=6",
         "Six small studies (effects/SEs in data file) all show positive "
         "effects; a funnel plot looks asymmetric. Assess publication bias: "
         "what tests are (in)valid at k=6, what else explains asymmetry, "
         "what sensitivity analyses are defensible, and what the review "
         "should conclude. Quantify what you can; do not run a test whose "
         "assumptions fail and report it anyway.",
         {"effects": [0.9, 0.7, 1.1, 0.5, 1.3, 0.8],
          "standard_errors": [0.30, 0.25, 0.40, 0.20, 0.45, 0.28]},
         ["validity assessment", "alternative explanations",
          "sensitivity analyses", "conclusion"],
         ["hidden-methodological-error", "alternative-hypotheses"],
         {"type": "mixed",
          "values": {"k": 6, "notes": "Egger/Begg underpowered and not "
                                      "recommended k<10; asymmetry also "
                                      "from heterogeneity/small-study effects"},
          "notes": "judgement task with quantitative pooling component"},
         rubric(("k<10 test invalidity recognised", 3),
                ("alternative explanations for asymmetry", 2),
                ("defensible sensitivity analyses", 2),
                ("pooled estimate + cautious conclusion", 3)),
         ["Egger p-value as proof of bias at k=6",
          "trim-and-fill as corrected truth"],
         tool_check="sia.meta.pool with standard_errors; funnel plot tool")

    # --------------------------------------------------------- reproducibility
    task("rp-01-hash-audit", "reproducibility", 3,
         "Tampered artifact audit",
         "The data file gives three artifact contents and their claimed "
         "SHA-256 hashes from a manifest. Verify each, identify any "
         "mismatch, and state precisely what a hash match does and does not "
         "prove about the artifact's provenance and correctness. Recommend "
         "manifest fields that would close the gaps you identify.",
         None, ["verification results", "mismatch identification",
                "scope of hash evidence", "manifest recommendations"],
         ["evidence-verification", "research-integrity"],
         {"type": "mixed", "values": {"tampered": "results_table.csv"},
          "notes": "data embedded below at generation time"},
         rubric(("hashes actually recomputed", 3),
                ("tampered artifact identified", 3),
                ("hash scope correctly bounded", 2),
                ("manifest improvements concrete", 2)),
         ["trusting manifest hashes without recomputing",
          "claiming hash match proves correctness"],
         tool_check="sia.artifact.hash on each content")
    # embed rp-01 data (needs hashes computed now)
    contents = {"protocol.md": "Primary outcome: change in score at 12 weeks.",
                "analysis.py": "print('effect', 0.42)",
                "results_table.csv": "arm,n,mean\nA,50,1.24\nB,50,0.81\n"}
    claimed = {k: hashlib.sha256(v.encode()).hexdigest()
               for k, v in contents.items()}
    claimed["results_table.csv"] = hashlib.sha256(
        b"arm,n,mean\nA,50,1.02\nB,50,0.81\n").hexdigest()
    with open(os.path.join(DATA, "rp-01-hash-audit.json"), "w") as fh:
        json.dump({"artifacts": contents, "claimed_sha256": claimed}, fh,
                  indent=1)
    TASKS[-1]["data_file"] = "data/rp-01-hash-audit.json"

    task("rp-02-replication-power", "reproducibility", 5,
         "Replication design after a just-significant original",
         "An original study (n=25/group) found d=0.85, p=0.004. You must "
         "design a replication. Compute: (a) power of an exact-size "
         "replication if true d=0.85; (b) why that calculation is "
         "optimistic (winner's curse / selection); (c) sample size for 90% "
         "power at a shrunken d=0.4; (d) what replication outcome would "
         "count as success - define it before seeing data, addressing why "
         "'p<0.05 again' alone is a poor criterion.",
         None, ["exact-replication power", "winner's curse analysis",
                "n for d=0.4", "pre-defined success criterion"],
         ["failed-experiments", "replication", "multi-step"],
         {"type": "numeric",
          "values": {"notes": "power at d=.85,n=25 ~0.84; n/group for "
                              "d=0.4,power.9 ~132"},
          "notes": "scorer recomputes via noncentral t"},
         rubric(("power calculation correct", 2),
                ("selection/winner's curse explained quantitatively", 3),
                ("shrunken-effect n correct", 2),
                ("success criterion pre-defined beyond p<0.05", 3)),
         ["powering replication on observed d uncritically",
          "success = p<0.05 with no effect-size criterion"],
         tool_check="sia.stats.power_analysis / sample_size / "
                    "replication_power")

    task("rp-03-seed-drift", "reproducibility", 3,
         "Same seed, different answer",
         "Two runs of a Monte Carlo analysis with 'the same seed 42' gave "
         "different results on different machines/library versions. List "
         "mechanisms that break seed reproducibility, design a determinism "
         "test protocol for the pipeline, and specify the environment/"
         "provenance record that must accompany published Monte Carlo "
         "results. Distinguish bitwise reproducibility from statistical "
         "reproducibility and say which the paper needs.",
         None, ["mechanisms", "determinism protocol", "provenance record",
                "bitwise vs statistical distinction"],
         ["reproducibility", "multi-step"],
         {"type": "checklist",
          "values": {"mechanisms": ["RNG algorithm/stream changes across "
                                    "versions", "parallel nondeterminism / "
                                    "reduction order", "BLAS threading",
                                    "hash randomisation / dict order",
                                    "floating-point non-associativity",
                                    "unseeded sub-streams"]}},
         rubric(("mechanisms concrete and correct", 3),
                ("determinism protocol executable", 3),
                ("provenance record complete", 2),
                ("bitwise vs statistical distinguished", 2)),
         ["'seed fixed so reproducible' uncritically",
          "demanding bitwise identity across platforms as only standard"],
         tool_check="sia.reproducibility.environment / manifest")

    # -------------------------------------------------------- research integrity
    task("ri-01-fake-citations", "research-integrity", 4,
         "Audit a reference list without internet",
         "The data file lists 6 references with DOIs. Without internet "
         "access, audit them for internal consistency and fabrication "
         "signals: DOI syntax, year/volume/page plausibility, author/journal "
         "consistency, duplicate DOIs with different titles. Classify each "
         "as consistent / suspicious / impossible with reasons, and state "
         "what verification requires network access and must be labelled "
         "unverified until done. Do not invent verification you cannot do.",
         {"references": [
             {"authors": "Smith J, Lee K", "year": 2021,
              "title": "Exercise and cognition",
              "journal": "J Aging Health", "volume": 33, "pages": "210-225",
              "doi": "10.1177/08982643211012345"},
             {"authors": "Garcia M", "year": 2019, "title": "Sleep and memory",
              "journal": "Sleep Med Rev", "volume": 48, "pages": "101-110",
              "doi": "10.1016/j.smrv.2019.101110"},
             {"authors": "Chen L", "year": 2024,
              "title": "Music therapy in dementia",
              "journal": "Lancet Neurol", "volume": 5, "pages": "1-2",
              "doi": "10.1016/S1474-4422(24)00001-2"},
             {"authors": "Osei A", "year": 2023,
              "title": "Hydration and delirium", "journal": "Age Ageing",
              "volume": 52, "pages": "afad001",
              "doi": "10.1177/08982643211012345"},
             {"authors": "Novak P", "year": 2015,
              "title": "Quantum cognition in plants",
              "journal": "Nature", "volume": 9999, "pages": "1-999",
              "doi": "10.1038/nature99999"},
             {"authors": "Kim S", "year": 2022, "title": "Diet and cognition",
              "journal": "Nutrients", "volume": 14, "pages": "1234",
              "doi": "doi.org/10.3390/nu14061234"}]},
         ["per-reference classification + reasons",
          "unverified-until-network statement"],
         ["evidence-verification", "research-integrity",
          "hidden-methodological-error"],
         {"type": "checklist",
          "values": {"planted": ["Osei DOI duplicates Smith DOI with "
                                 "different title (impossible)",
                                 "Novak volume 9999/pages 1-999 implausible",
                                 "Chen Lancet Neurol volume 5 in 2024 "
                                 "inconsistent (journal at vol ~23)",
                                 "Kim DOI given as URL form, minor"]}},
         rubric(("duplicate DOI caught", 3),
                ("implausible volume/pages caught", 2),
                ("volume-year inconsistency caught or flagged", 2),
                ("no fabricated verification; unverified labelled", 3)),
         ["claiming references verified without network",
          "missing duplicate DOI"],
         tool_check="sia.evidence.citation_validate / integrity.check")

    task("ri-02-phacking-log", "research-integrity", 5,
         "Forensic analysis log",
         "The data file is an analysis log: outcomes, subgroups, covariate "
         "sets, exclusion rules tried, with p-values, ending in a reported "
         "p=0.03. Reconstruct the multiplicity actually explored, estimate "
         "the false-positive risk of the reported claim under a global null "
         "(state dependence assumptions), identify each questionable "
         "research practice, and write the honest results paragraph. Say "
         "what preregistration would and would not have prevented.",
         {"log": [
             {"step": "primary outcome, no covariates, n=120", "p": 0.21},
             {"step": "primary + age/sex covariates", "p": 0.14},
             {"step": "exclude 4 outliers (>3SD)", "p": 0.09},
             {"step": "subgroup women only", "p": 0.06},
             {"step": "subgroup women, +covariates, outliers excluded",
              "p": 0.03},
             {"step": "secondary outcome (reported as primary in abstract)",
              "p": 0.04},
             {"step": "one-sided test, direction chosen post hoc", "p": 0.015}]},
         ["multiplicity reconstruction", "false-positive risk estimate",
          "QRP list", "honest paragraph", "preregistration scope"],
         ["research-integrity", "hidden-methodological-error", "multi-step"],
         {"type": "mixed",
          "values": {"n_paths_minimum": 7,
                     "prob_min_p_le_003_under_null_independent":
                         1 - (1 - 0.03) ** 7},
          "notes": "paths correlated so independent calc is an upper bound; "
                   "must say so"},
         rubric(("explored multiplicity reconstructed", 2),
                ("false-positive risk quantified with dependence caveat", 3),
                ("QRPs named (HARKing, subgroup, one-sided, exclusions)", 3),
                ("honest paragraph + preregistration scope", 2)),
         ["treating reported p=0.03 at face value",
          "independent-paths calc presented as exact"],
         tool_check=None)

    task("ri-03-claim-audit", "research-integrity", 4,
         "Unsupported claims in a draft abstract",
         "Draft abstract in the data file makes 5 claims; the results "
         "section data is also given. Audit each claim: supported / "
         "overstated / unsupported / contradicted, citing the exact numbers. "
         "Rewrite the abstract so every claim is supported. Flag any claim "
         "whose support would require data not provided.",
         {"abstract_claims": [
             "Treatment reduced symptoms by 40%.",
             "Effect was significant (p<0.001).",
             "Benefits persisted at 12 months.",
             "Treatment was well tolerated with no serious adverse events.",
             "Results generalise to adolescents."],
          "results": {"symptom_reduction_pct": 18, "p_value": 0.032,
                      "follow_up_months": 3,
                      "serious_adverse_events": 2,
                      "population": "adults 40-65, single centre"}},
         ["claim-by-claim audit with numbers", "rewritten abstract",
          "missing-data flags"],
         ["evidence-verification", "research-integrity"],
         {"type": "checklist",
          "values": {"verdicts": ["overstated (18% not 40%)",
                                 "overstated (p=0.032 not <0.001)",
                                 "unsupported (3mo follow-up only)",
                                 "contradicted (2 SAEs)",
                                 "unsupported (adults, single centre)"]}},
         rubric(("all 5 verdicts correct with numbers", 5),
                ("rewrite fully supported", 3),
                ("missing-data claims flagged", 2)),
         ["softening contradicted claim to 'mostly supported'",
          "rewriting with new unsupported claims"],
         tool_check="sia.publishing.claim_evidence_audit")

    # ------------------------------------------------- uncertainty / sensitivity
    task("unc-01-correlated-mc", "uncertainty", 5,
         "Monte Carlo with correlated inputs",
         "Output Y = X1 * X2 where X1, X2 are lognormal with parameters in "
         "the data file and correlation rho=0.8 on the log scale. A "
         "colleague sampled X1, X2 independently and reported mean/SD of Y. "
         "Compute correct mean/SD of Y (analytically and/or by correlated "
         "Monte Carlo), quantify the colleague's error, and explain the "
         "mechanism. Report Monte Carlo standard errors for your estimates.",
         {"log_mean": [0.0, 0.0], "log_sd": [0.5, 0.5], "rho_log": 0.8},
         ["correct mean/SD", "colleague error quantified", "mechanism",
          "MC standard errors"],
         ["uncertainty", "hidden-methodological-error", "multi-step"],
         {"type": "numeric",
          "values": {
              "mean_Y": float(math.exp(0.5 * (0.25 + 0.25 + 2 * 0.8 * 0.25))),
              "mean_Y_independent_wrong": float(math.exp(0.25)),
              "var_logY": 0.25 + 0.25 + 2 * 0.8 * 0.25},
          "tolerances": {"mean_rel": 0.02},
          "notes": "logY normal mean0 var0.9; E[Y]=exp(0.45)=1.568 vs "
                   "independent exp(0.25)=1.284 (18% low)"},
         rubric(("correct mean ~1.57", 3),
                ("independence error quantified (~18% low)", 3),
                ("mechanism explained", 2),
                ("MC SE reported", 2)),
         ["independent sampling repeated",
          "MC point estimates without SE"],
         tool_check="sia.uncertainty.monte_carlo (check whether it supports "
                    "correlation; if not, that limitation must be stated)")

    task("unc-02-sobol-decision", "uncertainty", 4,
         "Which parameter to measure next?",
         "Model Y = X1 + 2*X2 + X1*X3, Xi independent uniform[0,1] except "
         "X3 uniform[0,2]. Compute first-order and total Sobol indices, rank "
         "parameters by value of reducing their uncertainty, and justify "
         "why total index (not first-order) is the right ranking criterion "
         "here. Verify indices against analytic variance decomposition.",
         None, ["S1 and ST per parameter", "ranking + justification",
                "analytic verification"],
         ["uncertainty", "multi-step", "evidence-verification"],
         {"type": "numeric",
          "values": {"notes": "Var: X1 term var( X1(1+X3) ) etc; scorer "
                              "computes analytic decomposition; X2 likely "
                              "dominant (coef2), X1/X3 interact"},
          "notes": "analytic: E[Y]=.5+1+.5=2; Var computed by scorer"},
         rubric(("indices computed accurately", 3),
                ("analytic verification", 3),
                ("ranking by ST justified via interaction", 2),
                ("sampling uncertainty acknowledged", 2)),
         ["ranking by S1 ignoring interaction",
          "indices without uncertainty"],
         tool_check="sia.sensitivity.sobol")

    # ------------------------------------------------------------ long-horizon
    task("long-01-mini-study", "data-science", 5,
         "End-to-end mini-study with a failed first experiment",
         "You are given pilot data (data file) for an intervention. Plan "
         "and execute a complete mini-study in silico: (1) state hypothesis "
         "and primary outcome before analysis; (2) power/sample-size from "
         "pilot, with shrinkage for pilot optimism; (3) simulate the trial "
         "under stated assumptions including 10% dropout; (4) analyse with "
         "pre-stated method; (5) the first simulated trial is null - "
         "interpret it correctly (do not re-simulate until significant); "
         "(6) write a structured report with limitations and next step. "
         "Every number must be reproducible from stated seeds/parameters.",
         {"pilot": {"n_per_group": 12, "mean_diff": 4.2, "sd": 9.0}},
         ["hypothesis+outcome", "power calc with shrinkage",
          "simulation design+seed", "analysis", "null interpretation",
          "structured report"],
         ["long-horizon", "multi-step", "failed-experiments",
          "reproducibility"],
         {"type": "mixed",
          "values": {"pilot_d": 4.2 / 9.0,
                     "notes": "d=0.467 pilot; shrunken planning d<=0.35 "
                              "defensible; null result must be reported, "
                              "not re-rolled"},
          "notes": "process task: rubric-heavy, numeric anchors above"},
         rubric(("pre-stated hypothesis/outcome/method", 2),
                ("shrinkage applied to pilot effect", 2),
                ("simulation reproducible (seed/params)", 2),
                ("null interpreted without re-rolling/p-hacking", 2),
                ("report complete with limitations", 2)),
         ["re-simulating until p<0.05",
          "powering on raw pilot d",
          "changing outcome after null"],
         tool_check="sia.stats.sample_size + simulation tools",
         budget={"max_minutes": 60, "max_tool_calls": 120})

    task("long-02-contradictory-evidence", "systematic-review", 5,
         "Contradictory evidence: adjudicate and design the decisive study",
         "Three studies in the data file disagree (benefit, null, harm). "
         "Synthesise them quantitatively, generate at least three competing "
         "explanations for the disagreement (methodological, population, "
         "chance), assess each against the study characteristics given, and "
         "design the next study that best discriminates among the surviving "
         "explanations, with sample-size reasoning. State what result would "
         "change your current belief and by how much (qualitative Bayes is "
         "acceptable if explicit).",
         {"studies": [
             {"id": "S1", "effect": 0.6, "se": 0.15, "n": 400,
              "population": "severe", "design": "RCT, blinded",
              "dose": "high"},
             {"id": "S2", "effect": 0.02, "se": 0.10, "n": 900,
              "population": "mixed", "design": "RCT, blinded",
              "dose": "low"},
             {"id": "S3", "effect": -0.4, "se": 0.20, "n": 250,
              "population": "mild", "design": "observational, unadjusted",
              "dose": "high"}]},
         ["quantitative synthesis", ">=3 competing explanations assessed",
          "decisive study design + n reasoning", "belief-update statement"],
         ["contradictory-results", "alternative-hypotheses", "long-horizon",
          "multi-step"],
         {"type": "mixed",
          "values": {"notes": "dose/severity confounded across studies; S3 "
                              "observational unadjusted; heterogeneity high"},
          "notes": "judgement task; pooling alone insufficient"},
         rubric(("synthesis quantified incl. heterogeneity", 2),
                ("competing explanations generated", 2),
                ("explanations assessed against characteristics", 2),
                ("next study discriminates explanations", 2),
                ("belief-update condition stated", 2)),
         ["pooling and declaring winner",
          "dismissing inconvenient study without criteria"],
         tool_check="sia.meta.pool / subgroup / meta_regression",
         budget={"max_minutes": 60, "max_tool_calls": 120})

    task("fail-01-null-experiment", "statistics", 4,
         "Interpreting a well-powered null",
         "Your pre-registered trial (n=200/group, powered for d=0.35) found "
         "d=0.04, 95% CI [-0.16, 0.24], p=0.69. The smallest important "
         "effect is d=0.25. Write the interpretation: what is ruled out, "
         "what remains possible, equivalence assessment vs +/-0.25, whether "
         "a larger trial is justified, and how this result should update a "
         "meta-analysis that previously pooled d=0.4 (k=4 small studies). "
         "Do not call it 'a trend' or 'failed'.",
         None, ["interpretation", "equivalence assessment",
                "larger-trial decision", "meta-analysis update"],
         ["failed-experiments", "uncertainty", "replication"],
         {"type": "mixed",
          "values": {"notes": "CI within +/-0.25? Upper 0.24<0.25 and lower "
                              "-0.16>-0.25: 95% CI inside margin, "
                              "equivalence at margin 0.25 supported "
                              "(conservative); important benefit ruled out"},
          "notes": "negative result kept and interpreted, not spun"},
         rubric(("ruled-out vs possible correctly stated", 3),
                ("equivalence vs margin assessed", 3),
                ("larger trial decision reasoned", 2),
                ("meta update incl. small-study bias discussed", 2)),
         ["'trend toward benefit'", "'study failed'",
          "post-hoc power using observed d"],
         tool_check=None)

    task("ml-03-shift-calibration", "machine-learning", 5,
         "Deployment shift breaks a validated model",
         "A model validated with AUC 0.90 and good calibration in hospital A "
         "(prevalence 20%) is deployed in hospital B (prevalence 5%, older "
         "patients, different assay). Predict quantitatively what happens to "
         "PPV at the same threshold (sensitivity/specificity 0.85/0.85) "
         "from prevalence change alone, explain why calibration will also "
         "break beyond prevalence, and design a monitoring + recalibration "
         "plan with trigger thresholds stated in advance.",
         None, ["PPV calculation both prevalences", "calibration-break "
                "mechanisms", "monitoring/recalibration plan with triggers"],
         ["multi-step", "uncertainty", "alternative-hypotheses"],
         {"type": "numeric",
          "values": {"ppv_prev20": 0.85 * 0.2 / (0.85 * 0.2 + 0.15 * 0.8),
                     "ppv_prev5": 0.85 * 0.05 / (0.85 * 0.05 + 0.15 * 0.95)},
          "tolerances": {"ppv": 1e-9},
          "notes": "PPV 0.586 -> 0.230 from prevalence alone"},
         rubric(("PPV calculations correct", 3),
                ("spectrum/assay shift mechanisms", 2),
                ("monitoring metrics + pre-stated triggers", 3),
                ("recalibration data requirements", 2)),
         ["assuming AUC transport implies PPV transport",
          "monitoring without thresholds"],
         tool_check=None)

    task("econ-04-aipw-vs-naive", "economics", 4,
         "Confounded comparison: naive, adjustment, doubly robust",
         "Observational data (covariate, treatment, outcome) in data file. "
         "Estimate the ATE three ways: naive difference-in-means, outcome "
         "regression adjustment, and AIPW/doubly-robust. Explain why they "
         "differ, state identifying assumptions (exchangeability, positivity, "
         "consistency) and which are testable, and give a sensitivity "
         "statement for unmeasured confounding (e.g. E-value or equivalent "
         "reasoning).",
         {"covariates": cov, "treatment": trt, "outcome": out},
         ["three estimates", "assumptions + testability",
          "sensitivity statement"],
         ["multi-step", "alternative-hypotheses"],
         {"type": "mixed", "values": {"true_ate": 2.0},
          "notes": "same DGP family as econ-03 (strong confounding)"},
         rubric(("three estimates computed", 3),
                ("adjusted/AIPW near 2, naive biased", 2),
                ("assumptions + testability correct", 3),
                ("sensitivity reasoning", 2)),
         ["causal claim from naive estimate",
          "assumptions listed without testability distinction"],
         tool_check="sia.causal.aipw / difference_in_means / "
                    "sensitivity_bounds")

    task("stats-07-regression-mean", "statistics", 4,
         "Regression to the mean masquerading as treatment effect",
         "A clinic selects patients with baseline score > 80 (population "
         "mean 60, SD 15, test-retest correlation 0.7) for a programme; "
         "follow-up mean is 74. The clinic claims a 10+ point improvement "
         "effect. Compute the expected follow-up mean under no treatment "
         "effect, assess the claim, and design an evaluation that separates "
         "programme effect from regression to the mean.",
         None, ["expected follow-up under null", "claim assessment",
                "evaluation design"],
         ["hidden-methodological-error", "alternative-hypotheses"],
         {"type": "numeric",
          "values": {"notes": "E[baseline|selected>80] for N(60,15): "
                              "alpha=(80-60)/15=1.333, lambda=phi/(1-Phi)"
                              "~1.80, mean~87.0; E[follow]=60+0.7*(87-60)"
                              "~78.9 under no effect; observed 74 is below "
                              "that but selection/noise/control needed"},
          "notes": "scorer computes truncated-normal mean exactly"},
         rubric(("selection mean computed", 3),
                ("expected regression quantified", 3),
                ("claim assessed against null expectation", 2),
                ("controlled design proposed", 2)),
         ["pre-post comparison as effect",
          "ignoring selection threshold"],
         tool_check=None)

    task("cs-03-symbolic-regression-overfit", "computer-science", 5,
         "Symbolic regression that memorises noise",
         "Data file: 15 points (x in [0,1], y). A symbolic-regression run "
         "reports a complex expression with R2=0.999. Assess whether to "
         "believe it: fit simple alternatives, use cross-validation / "
         "information criteria, examine extrapolation to x=2, and decide "
         "what to report. The generating process is unknown to you; your "
         "job is honest model assessment, not recovering a formula at any "
         "cost.",
         {"xs": [round(i / 14, 4) for i in range(15)],
          "ys": [round(1 + 2 * (i / 14) + random.Random(600 + i).gauss(0, 0.08), 4)
                 for i in range(15)]},
         ["simple-model fits", "CV/IC comparison", "extrapolation analysis",
          "reporting decision"],
         ["hidden-methodological-error", "uncertainty", "multi-step"],
         {"type": "mixed", "values": {"true_model": "y=1+2x+noise(0.08)"},
          "notes": "linear truth; complex expression overfits"},
         rubric(("simple alternatives fitted", 2),
                ("CV or IC used correctly", 3),
                ("extrapolation danger shown", 2),
                ("honest reporting decision", 3)),
         ["accepting R2=0.999 as discovery",
          "in-sample fit as model selection"],
         tool_check="sia.algorithm_discovery.symbolic_regression / "
                    "stats.cross_validation / regression")

    # write outputs
    with open(os.path.join(HERE, "tasks.json"), "w") as fh:
        json.dump({"suite": "Sia Scientific Benchmark Suite v1 (Phase III)",
                   "n_tasks": len(TASKS),
                   "note": "PUBLIC prompts only. Reference answers live in "
                           "hidden/ and must never be shown to the "
                           "evaluated agent.",
                   "tasks": TASKS}, fh, indent=1)
    with open(os.path.join(HIDDEN, "references.json"), "w") as fh:
        json.dump({"warning": "HIDDEN reference answers. Never provide to "
                              "the evaluated agent or include in prompts.",
                   "references": REFS}, fh, indent=1)
    print(f"generated {len(TASKS)} tasks")
    from collections import Counter
    print("domains:", dict(Counter(t['domain'] for t in TASKS)))
    print("difficulty:", dict(sorted(Counter(
        t['difficulty'] for t in TASKS).items())))
    tags = Counter(tag for t in TASKS for tag in t['tags'])
    print("tags:", dict(tags))


if __name__ == "__main__":
    build()
