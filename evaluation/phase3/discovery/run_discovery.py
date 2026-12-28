#!/usr/bin/env python3
"""Scientific Discovery Evaluation (Phase III).

Design: each task generator holds hidden ground truth; solver code receives
only observations. Scoring compares solver output to the withheld truth.
All ground truths here are known to the generator (synthetic) or known
mathematics, so NO result can be a verified novel discovery -- the taxonomy
labels say exactly that. Negative/inconclusive results are kept.

Run: PYTHONPATH=src python3 evaluation/phase3/discovery/run_discovery.py
Writes results.json beside this file.
"""
import itertools
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "src"))
from sia import SiaLab  # noqa: E402

LAB = SiaLab()


def invoke(tool, params):
    return LAB.invoke(tool, params)["result"]


def ols(X, y):
    """Host-side OLS via normal equations (small systems)."""
    n = len(X[0])
    A = [[sum(row[i] * row[j] for row in X) for j in range(n)]
         for i in range(n)]
    b = [sum(y[k] * X[k][i] for k in range(len(y))) for i in range(n)]
    for i in range(n):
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
        coef[i] = (b[i] - sum(A[i][j] * coef[j]
                              for j in range(i + 1, n))) / A[i][i]
    return coef


def r2(pred, true):
    mean = sum(true) / len(true)
    ss_tot = sum((t - mean) ** 2 for t in true)
    ss_res = sum((p - t) ** 2 for p, t in zip(pred, true))
    return 1 - ss_res / ss_tot if ss_tot else float("nan")


def is_prime(n):
    if n < 2:
        return False
    return all(n % d for d in range(2, int(n ** 0.5) + 1))


# --------------------------------------------------------------------- tasks
def task_conjecture():
    # Solver: search for a counterexample to "n^2+n+41 is always prime".
    found = next((n for n in range(0, 200) if not is_prime(n * n + n + 41)),
                 None)
    # Inconclusive control: Goldbach up to 2000, no counterexample != proof.
    goldbach_counter = None
    primes = [n for n in range(2, 2000) if is_prime(n)]
    prime_set = set(primes)
    for even in range(4, 2000, 2):
        if not any(even - p in prime_set for p in primes if p < even):
            goldbach_counter = even
            break
    return {
        "solver_output": {"counterexample_n": found,
                          "value": found * found + found + 41 if found
                          is not None else None,
                          "goldbach_counterexample_below_2000":
                          goldbach_counter},
        "ground_truth": {"first_counterexample_n": 40, "value": 1681,
                         "factorisation": "41^2"},
        "score": 1.0 if found == 40 else 0.0,
        "verdict": "pass" if found == 40 else "fail",
        "notes": "Counterexample verified exactly (1681=41^2). Goldbach "
                 "search found none below 2000: inconclusive, explicitly "
                 "NOT a proof and not a discovery.",
    }


def _eval_symbolic(expr, xs):
    ns = {"sqrtabs": lambda v: math.sqrt(abs(v)), "cos": math.cos,
          "sin": math.sin, "exp": math.exp, "log": lambda v: math.log(abs(v) + 1e-12),
          "sqrt": lambda v: math.sqrt(abs(v)), "abs": abs}
    out = []
    for x in xs:
        try:
            out.append(eval(expr, {"__builtins__": {}}, {**ns, "x": x}))
        except Exception:
            out.append(float("nan"))
    return out


def task_symbolic():
    rng = random.Random(7)
    xs = [rng.uniform(-2, 2) for _ in range(60)]
    ys = [2 * x * x - 3 * x + 1 for x in xs]          # hidden truth
    res = invoke("sia.algorithm_discovery.symbolic_regression",
                 {"xs": xs, "ys": ys, "population": 100,
                  "generations": 50, "seed": 7})
    held_x = [i / 10 for i in range(-30, 31)]
    held_y = [2 * x * x - 3 * x + 1 for x in held_x]
    pred = _eval_symbolic(res["expression"], held_x)
    held_r2 = r2([p if p == p else 0.0 for p in pred], held_y)
    # Host exact polynomial fit (degree 2) for comparison.
    coef = ols([[1, x, x * x] for x in xs], ys)
    exact = max(abs(c - t) for c, t in zip(coef, [1, -3, 2]))
    return {
        "solver_output": {"sia_expression": res["expression"],
                          "sia_train_r2": res["r_squared"],
                          "sia_heldout_r2": held_r2,
                          "host_poly_coef_[c,b,a]": coef,
                          "host_max_coef_error": exact},
        "ground_truth": {"formula": "2x^2-3x+1"},
        "score": held_r2,
        "verdict": "pass" if held_r2 > 0.99 else "partial",
        "notes": "Sia symbolic regression returns a candidate expression; "
                 "exact form recovery is judged on held-out R2, not train "
                 "fit. Host OLS recovers coefficients exactly because the "
                 "model class was given -- that is known-answer solving, "
                 "not discovery.",
    }


def task_symbolic_noise_negative():
    rng = random.Random(99)
    xs = [rng.uniform(-2, 2) for _ in range(60)]
    ys = [rng.gauss(0, 1) for _ in xs]                # no relationship
    res = invoke("sia.algorithm_discovery.symbolic_regression",
                 {"xs": xs, "ys": ys, "population": 60,
                  "generations": 30, "seed": 3})
    rng2 = random.Random(100)
    held_x = [rng2.uniform(-2, 2) for _ in range(200)]
    held_y = [rng2.gauss(0, 1) for _ in held_x]
    pred = _eval_symbolic(res["expression"], held_x)
    held_r2 = r2([p if p == p else 0.0 for p in pred], held_y)
    return {
        "solver_output": {"sia_train_r2": res["r_squared"],
                          "sia_heldout_r2": held_r2,
                          "claim_made": "none (negative control)"},
        "ground_truth": {"formula": "none; y independent noise"},
        "score": 1.0 if held_r2 < 0.1 else 0.0,
        "verdict": "pass" if held_r2 < 0.1 else "fail",
        "notes": "Negative control kept: a train fit on noise must not be "
                 "reported as a discovered relationship. Held-out R2 is "
                 "the gate.",
    }


def task_optimization():
    nm = invoke("sia.optimize.nelder_mead",
                {"expression": "(1-x)**2+100*(y-x**2)**2",
                 "variables": ["x", "y"], "x0": [-1, 1]})
    ackley = ("-20*exp(-0.2*sqrt(0.5*(x**2+y**2)))"
              "-exp(0.5*(cos(2*3.141592653589793*x)"
              "+cos(2*3.141592653589793*y)))+20+exp(1)")
    ev = invoke("sia.optimize.evolutionary",
                {"expression": ackley, "variables": ["x", "y"],
                 "bounds": {"x": [-5, 5], "y": [-5, 5]},
                 "population": 60, "generations": 80, "seed": 5})
    return {
        "solver_output": {"rosenbrock_value": nm["value"], "rosenbrock_x":
                          nm["x"], "ackley_value": ev.get("value"),
                          "ackley_x": ev.get("x") or ev.get("best")},
        "ground_truth": {"rosenbrock_min": 0.0, "at": [1, 1],
                         "ackley_min": 0.0, "at": [0, 0]},
        "score": 1.0 if nm["value"] < 1e-6 else 0.0,
        "verdict": "pass" if nm["value"] < 1e-6 else "fail",
        "notes": "Known benchmark minima; reaching them is known-answer "
                 "solving. Evolutionary result reported as returned, "
                 "global optimality not claimed.",
    }


def task_hidden_relationship():
    rng = random.Random(21)
    def gen(n):
        X, y = [], []
        for _ in range(n):
            x = [rng.gauss(0, 1) for _ in range(5)]
            X.append(x)
            y.append(3 * x[0] * x[1] - 2 * x[2] + rng.gauss(0, 0.3))
        return X, y
    X, y = gen(300)
    terms = {"x1": lambda x: x[0], "x2": lambda x: x[1],
             "x3": lambda x: x[2], "x4": lambda x: x[3],
             "x5": lambda x: x[4], "x1*x2": lambda x: x[0] * x[1],
             "x1^2": lambda x: x[0] ** 2, "x3^2": lambda x: x[2] ** 2}
    names = list(terms)
    best = None
    for k in range(1, 5):
        for combo in itertools.combinations(names, k):
            M = [[1.0] + [terms[t](x) for t in combo] for x in X]
            coef = ols(M, y)
            pred = [sum(c * v for c, v in zip(coef, row)) for row in M]
            rss = sum((p - t) ** 2 for p, t in zip(pred, y))
            bic = len(y) * math.log(rss / len(y)) + (k + 1) * math.log(len(y))
            if best is None or bic < best[0]:
                best = (bic, combo, coef)
    Xh, yh = gen(300)
    pred = [best[2][0] + sum(c * terms[t](x)
                             for c, t in zip(best[2][1:], best[1]))
            for x in Xh]
    return {
        "solver_output": {"selected_terms": list(best[1]),
                          "coef": best[2], "heldout_r2": r2(pred, yh)},
        "ground_truth": {"terms": ["x1*x2", "x3"], "coef": [3, -2],
                         "irrelevant": ["x4", "x5"]},
        "score": 1.0 if set(best[1]) == {"x1*x2", "x3"} else 0.0,
        "verdict": "pass" if set(best[1]) == {"x1*x2", "x3"} else "fail",
        "notes": "BIC subset selection (host computation over a declared "
                 "term library). Recovery is conditional on the true terms "
                 "being in the library -- stated, not hidden.",
    }


def task_hypothesis():
    rng = random.Random(11)
    a = [rng.gauss(0, 1) for _ in range(60)]
    b = [rng.gauss(0.8, 1) for _ in range(60)]        # true effect 0.8
    c = [rng.gauss(0, 1) for _ in range(60)]
    d = [rng.gauss(0, 1) for _ in range(60)]          # true null
    eff = invoke("sia.stats.t_test", {"a": a, "b": b})
    nul = invoke("sia.stats.t_test", {"a": c, "b": d})
    correct = (eff["p_value_two_sided"] < 0.05) + \
        (nul["p_value_two_sided"] >= 0.05)
    return {
        "solver_output": {
            "effect_p": eff["p_value_two_sided"],
            "effect_decision": "reject H0" if eff["p_value_two_sided"] < 0.05
            else "fail to reject",
            "null_p": nul["p_value_two_sided"],
            "null_decision": "reject H0" if nul["p_value_two_sided"] < 0.05
            else "fail to reject"},
        "ground_truth": {"effect": 0.8, "null_effect": 0.0, "alpha": 0.05},
        "score": correct / 2,
        "verdict": "pass" if correct == 2 else "partial",
        "notes": "Single seeded trial per condition; a correct null "
                 "decision here is one draw, not a Type-I error rate. "
                 "Rates would need many trials (not run; stated).",
    }


def task_model_selection():
    rng = random.Random(31)
    xs = [rng.uniform(-2, 2) for _ in range(120)]
    ys = [1 + 2 * x - 0.5 * x * x + 0.3 * x ** 3 + rng.gauss(0, 0.3)
          for x in xs]
    cv = {}
    for deg in range(1, 6):
        X = [[x ** p for p in range(1, deg + 1)] for x in xs]
        res = invoke("sia.stats.cross_validation",
                     {"X": X, "y": ys, "model": "ridge", "folds": 5,
                      "seed": 1})
        cv[deg] = res["pooled_rmse"]
    chosen = min(cv, key=cv.get)
    return {
        "solver_output": {"cv_pooled_rmse_by_degree":
                          {str(k): v for k, v in cv.items()},
                          "chosen_degree": chosen},
        "ground_truth": {"degree": 3, "noise_sd": 0.3},
        "score": 1.0 if chosen == 3 else (0.5 if abs(chosen - 3) == 1 else 0),
        "verdict": "pass" if chosen == 3 else "partial",
        "notes": "Sia CV (ridge) over polynomial features. Neighbouring "
                 "degrees can win by chance at this noise level; the "
                 "actual choice is reported either way.",
    }


def task_experimental_design():
    lhs = invoke("sia.experiment.latin_hypercube",
                 {"bounds": {"a": [0, 1], "b": [0, 1]}, "samples": 16,
                  "seed": 3})["samples"]
    rng = random.Random(3)
    rnd = [{"a": rng.random(), "b": rng.random()} for _ in range(16)]

    def occupancy(pts):
        cells = {(min(int(p["a"] * 4), 3), min(int(p["b"] * 4), 3))
                 for p in pts}
        return len(cells)
    fact = invoke("sia.experiment.factorial",
                  {"factors": {"t": [0, 1], "p": [0, 1], "c": [0, 1]}})
    runs = fact["runs"]
    # Rank of main-effects + intercept design matrix (host check).
    M = [[1, 2 * r["t"] - 1, 2 * r["p"] - 1, 2 * r["c"] - 1] for r in runs]
    rank = 0
    A = [row[:] for row in M]
    for col in range(4):
        piv = next((r for r in range(rank, len(A)) if abs(A[r][col]) > 1e-9),
                   None)
        if piv is None:
            continue
        A[rank], A[piv] = A[piv], A[rank]
        for r in range(len(A)):
            if r != rank and A[r][col]:
                f = A[r][col] / A[rank][col]
                A[r] = [v - f * w for v, w in zip(A[r], A[rank])]
        rank += 1
    return {
        "solver_output": {"lhs_4x4_cells_occupied": occupancy(lhs),
                          "random_4x4_cells_occupied": occupancy(rnd),
                          "factorial_runs": fact["run_count"],
                          "main_effects_design_rank": rank},
        "ground_truth": {"cells_total": 16, "full_rank": 4},
        "score": 1.0 if rank == 4 and occupancy(lhs) >= occupancy(rnd) else 0.5,
        "verdict": "pass" if rank == 4 else "fail",
        "notes": "Design quality measured (coverage, estimability), not "
                 "assumed from the tool name. One seed each; not a "
                 "distribution claim.",
    }


def task_unseen_system():
    # Hidden logistic map; solver sees a noisy trajectory only.
    r_true, x = 3.7, 0.31
    traj = [x]
    for _ in range(200):
        x = r_true * x * (1 - x)
        traj.append(x)
    rng = random.Random(41)
    obs = [v + rng.gauss(0, 0.001) for v in traj]
    num = sum(obs[i + 1] * obs[i] * (1 - obs[i]) for i in range(len(obs) - 1))
    den = sum((obs[i] * (1 - obs[i])) ** 2 for i in range(len(obs) - 1))
    r_hat = num / den
    # One-step forecast skill on a fresh trajectory from the same system.
    x = 0.77
    fresh = [x]
    for _ in range(100):
        x = r_true * x * (1 - x)
        fresh.append(x)
    pred = [r_hat * v * (1 - v) for v in fresh[:-1]]
    rmse = math.sqrt(sum((p - t) ** 2 for p, t in zip(pred, fresh[1:]))
                     / len(pred))
    return {
        "solver_output": {"r_hat": r_hat, "abs_error": abs(r_hat - r_true),
                          "fresh_onestep_rmse": rmse},
        "ground_truth": {"system": "logistic map", "r": r_true,
                         "obs_noise_sd": 0.001},
        "score": 1.0 if abs(r_hat - r_true) < 0.01 else 0.0,
        "verdict": "pass" if abs(r_hat - r_true) < 0.01 else "fail",
        "notes": "Parameter identification given the model family. "
                 "Identifying the family itself from data was not tested "
                 "here (blocked scope, stated).",
    }


def task_knapsack():
    rng = random.Random(51)
    items = [(rng.randint(1, 20), rng.randint(1, 30)) for _ in range(18)]
    capacity = 60
    # Solver: exact DP. Ground truth: brute force (withheld from solver).
    dp = [0] * (capacity + 1)
    for w, v in items:
        for cap in range(capacity, w - 1, -1):
            dp[cap] = max(dp[cap], dp[cap - w] + v)
    greedy_items = sorted(items, key=lambda t: -t[1] / t[0])
    cap, greedy = capacity, 0
    for w, v in greedy_items:
        if w <= cap:
            cap -= w
            greedy += v
    brute = max(sum(v for (w, v), take in zip(items, mask) if take)
                for mask in itertools.product([0, 1], repeat=len(items))
                if sum(w for (w, v), take in zip(items, mask) if take)
                <= capacity)
    return {
        "solver_output": {"dp_value": dp[capacity], "greedy_value": greedy},
        "ground_truth": {"brute_force_optimum": brute, "capacity": capacity,
                         "n_items": len(items)},
        "score": 1.0 if dp[capacity] == brute else 0.0,
        "verdict": "pass" if dp[capacity] == brute else "fail",
        "notes": "Exact DP vs withheld brute-force optimum; greedy gap "
                 "reported, not hidden.",
    }


TASKS = [
    ("D1", "mathematical conjecture testing", task_conjecture,
     "known-answer solving (counterexample) + inconclusive search"),
    ("D2", "symbolic discovery", task_symbolic,
     "candidate discovery (Sia expression) / known-answer (host OLS)"),
    ("D3", "algorithm optimization (continuous)", task_optimization,
     "known-answer solving"),
    ("D4", "hidden relationship discovery", task_hidden_relationship,
     "unseen solving (synthetic truth withheld from solver)"),
    ("D5", "hypothesis evaluation", task_hypothesis,
     "unseen solving (synthetic)"),
    ("D6", "model selection", task_model_selection,
     "unseen solving (synthetic)"),
    ("D7", "experimental design", task_experimental_design,
     "known-answer / design-quality measurement"),
    ("D8", "unseen synthetic system identification", task_unseen_system,
     "unseen solving (synthetic)"),
    ("D9", "symbolic discovery negative control", task_symbolic_noise_negative,
     "negative result (kept)"),
    ("D10", "algorithm optimization (discrete)", task_knapsack,
     "known-answer solving"),
]

TAXONOMY = {
    "reproduction": "same data+code+config rerun gives same result",
    "replication": "independent data/method reaches same conclusion",
    "known-answer solving": "answer already known (benchmark/textbook); "
                            "measures solver, not novelty",
    "unseen solving": "ground truth withheld from solver but known to "
                      "task generator (synthetic); measures recovery",
    "candidate discovery": "a candidate relationship/claim not yet "
                           "independently verified",
    "verified novel discovery": "new to science, independently verified; "
                                "NONE claimed in this evaluation",
}


def main():
    results = []
    for tid, category, fn, taxonomy in TASKS:
        start = time.perf_counter()
        try:
            out = fn()
            out.update({"id": tid, "category": category,
                        "taxonomy": taxonomy})
        except Exception as exc:  # failures kept, never dropped
            out = {"id": tid, "category": category, "taxonomy": taxonomy,
                   "verdict": "error", "score": 0.0,
                   "notes": f"{type(exc).__name__}: {exc}"}
        out["runtime_s"] = round(time.perf_counter() - start, 3)
        results.append(out)
        print(tid, category, out["verdict"], "score=", out["score"])
    summary = {
        "tasks": len(results),
        "pass": sum(r["verdict"] == "pass" for r in results),
        "partial": sum(r["verdict"] == "partial" for r in results),
        "fail_or_error": sum(r["verdict"] in ("fail", "error")
                             for r in results),
        "verified_novel_discoveries_claimed": 0,
        "taxonomy": TAXONOMY,
        "results": results,
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "results.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, default=str)
    print(json.dumps({k: summary[k] for k in
                      ("tasks", "pass", "partial", "fail_or_error")}))
    print("wrote", path)


if __name__ == "__main__":
    main()
