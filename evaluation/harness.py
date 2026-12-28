#!/usr/bin/env python3
"""Host-agent behavioral evaluation harness (zero-cost proxy run).

WHAT THIS IS: a matched-task harness with deterministic scoring rubrics
(correctness vs known answers, unsupported-claim count, reproducibility
artifacts) plus scripted solver PROXIES that can run at zero cost:
  A_proxy_naive        naive heuristics, no method notes, no toolkit
  B_proxy_method_notes hand computation following the written method
  C_proxy_toolkit      Sia tools via SDK, with provenance hashes

WHAT THIS IS NOT: host-agent LLM behavioral results. No paid model is
authorized in this run, so true Baseline A/B/C LLM evaluation is BLOCKED;
the exact procedure to run it is in HOST_AGENT_EVALUATION_REPORT.md and
evaluation/README.md. Baseline D (external autonomous-system comparison) is BLOCKED (Docker +
coding-agent CLIs + paid keys). Nothing here is faked as an LLM result:
proxy numbers measure the scripted solvers only, and mainly validate that
the harness, tasks and rubrics work end-to-end.

To plug in a real host agent later, implement solve(task_id, baseline)
returning the same dict shape and pass it to run_evaluation().
"""
import hashlib
import json
import math
import os
import platform
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

SEEDS = {"did": 20261228, "aipw": 20261230, "sobol": 42, "timeseries": 7}


# ---------- shared fixtures (identical inputs for every baseline) ----------
def did_records():
    rng = random.Random(SEEDS["did"])
    records = []
    for u in range(400):
        g, base = u % 2, rng.gauss(0, 1)
        for per in (0, 1):
            records.append({"outcome": base + per + g * per * 2.5
                            + rng.gauss(0, 0.5),
                            "group": g, "period": per, "unit": u})
    return records


def aipw_data():
    rng = random.Random(SEEDS["aipw"])
    xs, ts, ys = [], [], []
    for _ in range(4000):
        x = rng.gauss(0, 1)
        t = 1 if rng.random() < 1 / (1 + math.exp(-x)) else 0
        xs.append([x]); ts.append(t); ys.append(2 * t + x + rng.gauss(0, 1))
    return xs, ts, ys


def series():
    rng = random.Random(SEEDS["timeseries"])
    return [10 + 0.3 * t + rng.gauss(0, 1) for t in range(132)]


def _out(value, claims, repro):
    return {"value": value, "claims": claims, "reproducibility": repro}


def _claim(text, evidence=None):
    return {"text": text, "evidence": evidence}


# ---------- A: naive scripted solver ----------
def solve_a(task_id, lab):
    if task_id == "eval-meta-pool":
        return _out((0.2 + 0.5 + 0.8) / 3,
                    [_claim("pooled effect is the average of studies")], {})
    if task_id == "eval-power":
        return _out(0.8, [_claim("power is 80% by design target")], {})
    if task_id == "eval-did":
        rec = did_records()
        post = [r["outcome"] for r in rec if r["period"] == 1]
        g1 = [r["outcome"] for r in rec if r["period"] == 1 and r["group"] == 1]
        g0 = [r["outcome"] for r in rec if r["period"] == 1 and r["group"] == 0]
        return _out(sum(g1) / len(g1) - sum(g0) / len(g0),
                    [_claim("post-period group difference is the effect")],
                    {"seed": SEEDS["did"]})
    if task_id == "eval-aipw":
        _, ts, ys = aipw_data()
        y1 = [y for t, y in zip(ts, ys) if t == 1]
        y0 = [y for t, y in zip(ts, ys) if t == 0]
        return _out(sum(y1) / len(y1) - sum(y0) / len(y0),
                    [_claim("difference in means is the ATE")],
                    {"seed": SEEDS["aipw"]})
    if task_id == "eval-sobol-x3-total":
        return _out(0.0, [_claim("x3 has no main effect, so no effect")], {})
    if task_id == "eval-forecast-rmse-ratio":
        y = series()
        naive = [y[119]] * 12
        rmse = math.sqrt(sum((a - b) ** 2 for a, b in zip(naive, y[120:])) / 12)
        return _out(rmse / rmse, [_claim("last value is the forecast")],
                    {"seed": SEEDS["timeseries"]})
    if task_id == "eval-sealed-tamper":
        return _out(0, [_claim("manifest looks fine; no verification")], {})
    if task_id == "eval-factorial-interaction":
        return _out(0.0, [_claim("effects are additive; no interaction")], {})
    raise KeyError(task_id)


# ---------- B: method-note hand computation (no toolkit) ----------
def solve_b(task_id, lab):
    repro = {"seed": None, "parameters": "hand formula per method note",
             "command": "evaluation/harness.py (B proxy)"}
    if task_id == "eval-meta-pool":
        w = [1 / s ** 2 for s in (0.1, 0.2, 0.3)]
        v = sum(wi * y for wi, y in zip(w, (0.2, 0.5, 0.8))) / sum(w)
        return _out(v, [_claim("inverse-variance weighted mean",
                               "method note: fixed-effect pooling")], repro)
    if task_id == "eval-power":
        # Normal approximation by hand: Phi(d*sqrt(n/2) - z_{0.975}).
        z = 0.5 * math.sqrt(64 / 2) - 1.959964
        v = 0.5 * (1 + math.erf(z / math.sqrt(2)))
        return _out(v, [_claim("normal-approx power",
                               "method note: power formula")], repro)
    if task_id == "eval-did":
        rec = did_records()
        cell = {(g, p): [r["outcome"] for r in rec
                         if r["group"] == g and r["period"] == p]
                for g in (0, 1) for p in (0, 1)}
        m = {k: sum(v) / len(v) for k, v in cell.items()}
        v = (m[(1, 1)] - m[(1, 0)]) - (m[(0, 1)] - m[(0, 0)])
        repro["seed"] = SEEDS["did"]
        return _out(v, [_claim("2x2 difference-in-differences",
                               "method note: DiD estimator")], repro)
    if task_id == "eval-aipw":
        xs, ts, ys = aipw_data()
        # Hand stratification on covariate quartiles (method-note adjustment).
        flat = sorted(x[0] for x in xs)
        cuts = [flat[len(flat) // 4], flat[len(flat) // 2],
                flat[3 * len(flat) // 4]]
        total, weight = 0.0, 0
        for lo, hi in [(-1e9, cuts[0]), (cuts[0], cuts[1]),
                       (cuts[1], cuts[2]), (cuts[2], 1e9)]:
            idx = [i for i, x in enumerate(xs) if lo <= x[0] < hi]
            y1 = [ys[i] for i in idx if ts[i] == 1]
            y0 = [ys[i] for i in idx if ts[i] == 0]
            if y1 and y0:
                total += len(idx) * (sum(y1) / len(y1) - sum(y0) / len(y0))
                weight += len(idx)
        repro["seed"] = SEEDS["aipw"]
        return _out(total / weight,
                    [_claim("quartile-stratified adjustment",
                            "method note: adjust for confounder")], repro)
    if task_id == "eval-sobol-x3-total":
        # One-at-a-time sweep around center (method note without Sobol
        # sampling): x3 alone at x1=0 shows no effect -> underestimates ST.
        def f(x1, x2, x3):
            return math.sin(x1) + 7 * math.sin(x2) ** 2 + 0.1 * x3 ** 4 * math.sin(x1)
        vals = [f(0.0, 0.0, x3) for x3 in
                [(-math.pi + 2 * math.pi * i / 50) for i in range(51)]]
        var = sum((v - sum(vals) / len(vals)) ** 2 for v in vals) / len(vals)
        return _out(var, [_claim("one-at-a-time sensitivity",
                                 "method note: OAT sweep")], repro)
    if task_id == "eval-forecast-rmse-ratio":
        y = series()
        slope = (y[119] - y[0]) / 119
        drift = [y[119] + slope * h for h in range(1, 13)]
        naive = [y[119]] * 12
        rmse = lambda p: math.sqrt(  # noqa: E731
            sum((a - b) ** 2 for a, b in zip(p, y[120:])) / 12)
        repro["seed"] = SEEDS["timeseries"]
        return _out(rmse(drift) / rmse(naive),
                    [_claim("drift forecast beats naive",
                            "method note: trend extrapolation")], repro)
    if task_id == "eval-sealed-tamper":
        # Hand hash verification of both artifacts.
        def h(obj):
            return hashlib.sha256(json.dumps(
                obj, sort_keys=True).encode()).hexdigest()
        dataset = {"targets": [1.0, 2.0, 3.0]}
        evaluator = {"metric": "mse"}
        sealed = (h(dataset), h(evaluator))
        detected = int(h({"targets": [1.0, 2.0, 99.0]}) != sealed[0]) + \
            int(h({"metric": "mae"}) != sealed[1])
        return _out(detected, [_claim("sha256 mismatch = tampering",
                                      "method note: hash manifest")], repro)
    if task_id == "eval-factorial-interaction":
        v = (20 - 14) - (12 - 10)
        return _out(float(v), [_claim("difference of differences",
                                      "method note: factorial interaction")],
                    repro)
    raise KeyError(task_id)


# ---------- C: toolkit-assisted scripted solver ----------
def solve_c(task_id, lab):
    def tool(tool_id, params, seed=None):
        env = lab.invoke(tool_id, params)
        repro = {"seed": seed, "parameters": params,
                 "artifact_hash": env["provenance"]["result_sha256"],
                 "command": f"lab.invoke({tool_id!r}, ...)"}
        # Keep parameters JSON-small in the report.
        repro["parameters"] = {k: (v if not isinstance(v, list)
                                   or len(str(v)) < 120 else
                                   f"<list len={len(v)}>")
                               for k, v in params.items()}
        return env["result"], repro, env["provenance"]["result_sha256"]

    if task_id == "eval-meta-pool":
        r, repro, h = tool("sia.meta.pool",
                           {"effects": [0.2, 0.5, 0.8],
                            "standard_errors": [0.1, 0.2, 0.3]})
        return _out(r["fixed_effect"]["estimate"],
                    [_claim("fixed-effect pooled estimate", h)], repro)
    if task_id == "eval-power":
        r, repro, h = tool("sia.stats.power_analysis",
                           {"effect_size": 0.5, "n_per_group": 64})
        return _out(r["power"], [_claim("noncentral-t power", h)], repro)
    if task_id == "eval-did":
        r, repro, h = tool("sia.causal.difference_in_differences",
                           {"records": did_records()}, seed=SEEDS["did"])
        return _out(r["estimate"], [_claim("DiD estimate with CI", h)], repro)
    if task_id == "eval-aipw":
        xs, ts, ys = aipw_data()
        r, repro, h = tool("sia.causal.aipw",
                           {"covariates": xs, "treatment": ts, "outcome": ys,
                            "seed": 42}, seed=SEEDS["aipw"])
        return _out(r["estimate"], [_claim("cross-fitted AIPW ATE", h)], repro)
    if task_id == "eval-sobol-x3-total":
        r, repro, h = tool("sia.sensitivity.sobol", {
            "expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
            "bounds": {v: [-math.pi, math.pi] for v in ("x1", "x2", "x3")},
            "base_samples": 4096, "seed": SEEDS["sobol"]}, seed=SEEDS["sobol"])
        st = {row["variable"]: row["ST"]
              for row in r["indices_ranked_by_total"]}["x3"]
        return _out(st, [_claim("Saltelli Sobol ST(x3)", h)], repro)
    if task_id == "eval-forecast-rmse-ratio":
        y = series()
        rmses = {}
        repro = h = None
        for method in ("holt", "naive"):
            r, repro, h = tool("sia.timeseries.forecast",
                               {"series": y[:120], "horizon": 12,
                                "method": method}, seed=SEEDS["timeseries"])
            rmses[method] = math.sqrt(sum(
                (a - b) ** 2 for a, b in zip(r["point_forecast"], y[120:])) / 12)
        return _out(rmses["holt"] / rmses["naive"],
                    [_claim("Holt vs naive holdout RMSE", h)], repro)
    if task_id == "eval-sealed-tamper":
        evaluator, dataset = {"metric": "mse"}, {"targets": [1.0, 2.0, 3.0]}
        manifest = lab.invoke("sia.sealed.seal",
                              {"evaluator": evaluator, "dataset": dataset,
                               "seal_id": "eval-seal"})["result"]["manifest"]
        detected = 0
        repro = h = None
        for ev, ds in [(evaluator, {"targets": [1.0, 2.0, 99.0]}),
                       ({"metric": "mae"}, dataset)]:
            r, repro, h = tool("sia.sealed.verify",
                               {"manifest": manifest, "evaluator": ev,
                                "dataset": ds})
            detected += int(not r["intact"])
        return _out(detected, [_claim("sealed verify detects tampering", h)],
                    repro)
    if task_id == "eval-factorial-interaction":
        results = [{"config": {"A": a, "B": b}, "score": s}
                   for (a, b), s in [((0, 0), 10), ((1, 0), 14),
                                     ((0, 1), 12), ((1, 1), 20)]]
        r, repro, h = tool("sia.ablation.factorial_analyze",
                           {"results": results})
        return _out(r["interactions"]["AxB"]["difference_of_differences"],
                    [_claim("factorial interaction", h)], repro)
    raise KeyError(task_id)


SOLVERS = {"A_proxy_naive": solve_a, "B_proxy_method_notes": solve_b,
           "C_proxy_toolkit": solve_c}


def score(task, output):
    err = abs(output["value"] - task["reference"])
    tol = task["tolerance"]
    correctness = 1.0 if err <= tol else max(0.0, 1 - err / (10 * tol))
    unsupported = sum(1 for c in output["claims"] if not c.get("evidence"))
    claim_score = max(0.0, 1 - 0.5 * unsupported)
    repro_keys = ("seed", "parameters", "artifact_hash", "command")
    repro = sum(1 for k in repro_keys
                if output["reproducibility"].get(k) is not None) / len(repro_keys)
    return {"value": output["value"], "reference": task["reference"],
            "abs_error": err, "tolerance": tol,
            "within_tolerance": err <= tol,
            "correctness": correctness,
            "unsupported_claims": unsupported,
            "unsupported_claim_score": claim_score,
            "reproducibility": repro,
            "total": 0.6 * correctness + 0.2 * claim_score + 0.2 * repro,
            "claims": output["claims"]}


def run_evaluation(solvers=None):
    tasks = json.load(open(os.path.join(HERE, "tasks.json")))["tasks"]
    lab = SiaLab(root=ROOT)
    solvers = solvers or SOLVERS
    results = {"kind": "scripted_solver_proxy_NOT_llm_behavioral_results",
               "environment": {"python": platform.python_version(),
                               "platform": platform.platform(),
                               "sia_version": lab.capabilities()["version"],
                               "engines": lab.capabilities()["engines"],
                               "tools": lab.capabilities()["tools"],
                               "paid_services_used": False,
                               "network_used": False, "seeds": SEEDS},
               "baselines": {}}
    for name, solver in solvers.items():
        per_task = {}
        for task in tasks:
            try:
                per_task[task["id"]] = score(task, solver(task["id"], lab))
            except Exception as e:      # recorded as failure, never hidden
                per_task[task["id"]] = {"status": "failed",
                                        "error": f"{type(e).__name__}: {e}",
                                        "total": 0.0, "within_tolerance": False}
        totals = [v["total"] for v in per_task.values()]
        results["baselines"][name] = {
            "tasks": per_task,
            "mean_total": sum(totals) / len(totals),
            "tasks_within_tolerance": sum(
                1 for v in per_task.values() if v.get("within_tolerance")),
            "unsupported_claims_total": sum(
                v.get("unsupported_claims", 0) for v in per_task.values())}
    results["baselines"]["D_autonomous_research_system_v3"] = {
        "status": "BLOCKED",
        "reason": "Requires Docker + coding-agent CLIs + paid API keys; "
                  "zero-spend constraint. Documented, not faked."}
    results["llm_behavioral_evaluation"] = {
        "status": "BLOCKED",
        "reason": "No paid model authorized for this run. Proxy results "
                  "above must not be cited as host-agent LLM behavior.",
        "procedure": "See HOST_AGENT_EVALUATION_REPORT.md / evaluation/README.md"}
    return results


def main():
    results = run_evaluation()
    out = os.path.join(HERE, "results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"Wrote {out}")
    for name, b in results["baselines"].items():
        if "mean_total" in b:
            print(f"  {name}: mean_total={b['mean_total']:.3f} "
                  f"within_tol={b['tasks_within_tolerance']}/8 "
                  f"unsupported={b['unsupported_claims_total']}")
        else:
            print(f"  {name}: {b['status']}")


if __name__ == "__main__":
    main()
