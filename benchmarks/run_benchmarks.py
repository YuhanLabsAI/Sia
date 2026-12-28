#!/usr/bin/env python3
"""Sia benchmark runner — measures, never fabricates.

Baselines:
  A  Native/simple in-script implementations (always measurable locally).
  B  Host agent + Sia skills/prompts: qualitative only. This script records
     that B is not numerically scored here; it invents no number for B.
  C  Complete Sia toolkit via SiaLab.invoke. If the core or a tool is
     unavailable, the entry records status="unavailable" with the error.

Writes BENCHMARK_RESULTS.json (repo root by default; --output to override)
containing only measured values: wall time, numeric error vs analytical
reference, success/failure. Repeated trials where timing is reported.

Usage: python3 benchmarks/run_benchmarks.py [--output PATH] [--repeats N]
"""
import argparse, hashlib, json, math, os, platform, statistics, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def timed(fn, repeats):
    times, result, error = [], None, None
    for _ in range(repeats):
        t0 = time.perf_counter()
        try:
            result = fn()
        except Exception as e:  # recorded, not hidden
            error = f"{type(e).__name__}: {e}"
            break
        times.append(time.perf_counter() - t0)
    out = {"status": "failed" if error else "ok", "repeats_completed": len(times)}
    if times:
        out["time_s_median"] = statistics.median(times)
        out["time_s_min"] = min(times)
        out["time_s_max"] = max(times)
    if error:
        out["error"] = error
    return out, result


# ---- Baseline A: simple native implementations ---------------------------
def a_integrate():
    # Simpson, integral_0^1 x^2 dx = 1/3
    n, a, b = 1000, 0.0, 1.0
    h = (b - a) / n
    s = a * a + b * b
    for i in range(1, n):
        x = a + i * h
        s += (4 if i % 2 else 2) * x * x
    return s * h / 3


def a_ode_logistic():
    # RK4 logistic r=0.4 K=100 y0=2 t=30; analytical reference below.
    r, K, y, t, dt = 0.4, 100.0, 2.0, 0.0, 0.01
    f = lambda y: r * y * (1 - y / K)
    while t < 30.0 - 1e-12:
        k1 = f(y)
        k2 = f(y + dt / 2 * k1)
        k3 = f(y + dt / 2 * k2)
        k4 = f(y + dt * k3)
        y += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        t += dt
    return y


def logistic_exact(t=30.0, r=0.4, K=100.0, y0=2.0):
    return K / (1 + ((K - y0) / y0) * math.exp(-r * t))


RECORDS = [
    {"id": "a1", "title": "Symbolic regression for discovery", "doi": "10.0000/ex.1"},
    {"id": "a2", "title": "Symbolic Regression for Discovery", "doi": "10.0000/ex.1"},
    {"id": "b1", "title": "Bayesian simulation", "doi": "10.0000/ex.2"},
    {"id": "c1", "title": "Uncertainty models", "doi": "10.0000/ex.3"},
    {"id": "c2", "title": "Uncertainty Models", "doi": "10.0000/ex.3"},
]  # 5 records, 3 unique DOIs


def a_dedup():
    seen, kept = set(), []
    for r in RECORDS:
        if r["doi"] not in seen:
            seen.add(r["doi"]); kept.append(r)
    return len(kept)


def a_stats():
    # Two-sample mean difference + pooled SD on fixed data (hand-checkable).
    x = [2.1, 2.4, 1.9, 2.8, 2.2]
    y = [3.0, 3.4, 2.9, 3.8, 3.1]
    mx, my = statistics.mean(x), statistics.mean(y)
    vx, vy = statistics.variance(x), statistics.variance(y)
    pooled = math.sqrt(((len(x) - 1) * vx + (len(y) - 1) * vy) / (len(x) + len(y) - 2))
    return {"mean_diff": my - mx, "cohens_d": (my - mx) / pooled}


def a_graph():
    # BFS shortest path on a fixed graph: a-b-d, a-c-d-e => a..e length 3 edges via c.
    g = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": ["e"], "e": []}
    from collections import deque
    q, dist = deque([("a", 0)]), {"a": 0}
    while q:
        node, d = q.popleft()
        if node == "e":
            return d
        for nb in g[node]:
            if nb not in dist:
                dist[nb] = d + 1; q.append((nb, d + 1))
    return None


def a_symbolic_regression():
    # Exhaustive small search: y = x^2+2x+1 over forms a*x^2+b*x+c, a,b,c in -2..3.
    xs = [float(i) for i in range(9)]
    ys = [x * x + 2 * x + 1 for x in xs]
    best = None
    for a in range(-2, 4):
        for b in range(-2, 4):
            for c in range(-2, 4):
                err = sum((a * x * x + b * x + c - y) ** 2 for x, y in zip(xs, ys))
                if best is None or err < best[0]:
                    best = (err, (a, b, c))
    return {"sse": best[0], "coeffs": best[1]}


def a_checkpoint():
    state = {"step": 17, "value": 3.25, "seed": 42}
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "checkpoint.json")
        with open(p, "w") as f:
            json.dump(state, f)
        digest = hashlib.sha256(open(p, "rb").read()).hexdigest()
        loaded = json.load(open(p))
        return {"restored_equal": loaded == state, "sha256": digest}


TASKS_A = [
    ("mathematical-solving-verification", a_integrate, lambda v: abs(v - 1 / 3)),
    ("numerical-simulation-accuracy", a_ode_logistic, lambda v: abs(v - logistic_exact())),
    ("multi-source-literature-review", a_dedup, lambda v: abs(v - 3)),
    ("statistical-hypothesis-testing", a_stats, None),
    ("evidence-knowledge-graph", a_graph, lambda v: abs(v - 3)),
    ("algorithm-improvement-exploration", a_symbolic_regression, lambda v: v["sse"]),
    ("interrupted-research-recovery", a_checkpoint, lambda v: 0 if v["restored_equal"] else 1),
]

# Baseline C: complete Sia toolkit. Each entry is
# (task_id, tool_label, callable(lab) -> numeric value, reference, error_fn)
# The callable returns the measured numeric quantity compared to the
# analytical reference; error_fn(value, reference) defaults to abs difference.
def _c_integrate(lab):
    return lab.invoke("sia.numeric.integrate",
                      {"expression": "x**2", "a": 0, "b": 1})["result"]["value"]


def _c_ode(lab):
    return lab.invoke("sia.simulation.ode_rk4",
                      {"expression": "0.4*y*(1-y/100)", "y0": 2.0, "x0": 0.0,
                       "x_end": 30.0, "steps": 3000})["result"]["y_final"]


def _c_dedup(lab):
    return lab.invoke("sia.literature.dedup",
                      {"sources": RECORDS})["result"]["kept_count"]


def _c_stats(lab):
    r = lab.invoke("sia.stats.t_test",
                   {"a": [2.1, 2.4, 1.9, 2.8, 2.2],
                    "b": [3.0, 3.4, 2.9, 3.8, 3.1]})["result"]
    return r["difference"]  # mean_a - mean_b


def _c_graph(lab):
    from sia import SiaLab
    fresh = SiaLab()  # isolated store per trial
    for node in ("a", "b", "c", "d", "e"):
        fresh.invoke("sia.knowledge.add_node",
                     {"id": node, "kind": "concept", "label": node})
    for src, dst in (("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("d", "e")):
        fresh.invoke("sia.knowledge.add_edge",
                     {"from": src, "to": dst, "relation": "links"})
    path = fresh.invoke("sia.knowledge.query",
                        {"path_from": "a", "path_to": "e"})["result"]["path"]
    return len(path) - 1  # edges in shortest path


def _c_symbolic_regression(lab):
    r = lab.invoke("sia.algorithm_discovery.symbolic_regression",
                   {"xs": [float(i) for i in range(9)],
                    "ys": [float(i * i + 2 * i + 1) for i in range(9)],
                    "seed": 42})["result"]
    return r["mse"]


def _c_checkpoint(lab):
    # Execution-graph checkpoint -> resume -> execute, in a temp dir.
    graph = lab.create_graph("bench-checkpoint", [
        {"id": "integrate", "tool": "sia.numeric.integrate",
         "params": {"expression": "x**2", "a": 0, "b": 1}}])
    graph.execute(lab)
    with tempfile.TemporaryDirectory() as d:
        ckpt = os.path.join(d, "checkpoint.json")
        graph.checkpoint(ckpt)
        from sia.orchestrator import ExecutionGraph
        resumed = ExecutionGraph.resume(ckpt)
        report = resumed.execute(lab)
    value = report["results"]["integrate"]["result"]["value"]
    return abs(value - 1 / 3)  # error quantity itself; reference 0


TASKS_C = [
    ("mathematical-solving-verification", "sia.numeric.integrate", _c_integrate, 1 / 3),
    ("numerical-simulation-accuracy", "sia.simulation.ode_rk4", _c_ode, logistic_exact()),
    ("multi-source-literature-review", "sia.literature.dedup", _c_dedup, 3),
    ("statistical-hypothesis-testing", "sia.stats.t_test", _c_stats,
     statistics.mean([2.1, 2.4, 1.9, 2.8, 2.2]) - statistics.mean([3.0, 3.4, 2.9, 3.8, 3.1])),
    ("evidence-knowledge-graph", "sia.knowledge.query", _c_graph, 3),
    ("algorithm-improvement-exploration",
     "sia.algorithm_discovery.symbolic_regression", _c_symbolic_regression, 0),
    ("interrupted-research-recovery", "execution-graph checkpoint/resume",
     _c_checkpoint, 0),
]

# ---- Phase II benchmark tasks (Baseline C, measured vs known references) --
# Each returns dict(value, reference, tolerance, detail[, passed]).
# Tolerances are pre-stated here, before measurement. Seeds are fixed and
# recorded in the output; synthetic fixtures are labeled synthetic.
import base64 as _b64
import copy as _copy
import random as _random

SEEDS = {"did": 20261228, "iv": 20261229, "aipw": 20261230,
         "sobol": 42, "timeseries": 7}


def _p2_meta(lab):
    effects, ses = [0.2, 0.5, 0.8], [0.1, 0.2, 0.3]
    w = [1.0 / s ** 2 for s in ses]                      # hand reference
    fe_hand = sum(wi * y for wi, y in zip(w, effects)) / sum(w)
    q_hand = sum(wi * (y - fe_hand) ** 2 for wi, y in zip(w, effects))
    c = sum(w) - sum(wi ** 2 for wi in w) / sum(w)
    tau2_hand = max(0.0, (q_hand - (len(effects) - 1)) / c)
    r = lab.invoke("sia.meta.pool",
                   {"effects": effects, "standard_errors": ses})["result"]
    return {"value": r["fixed_effect"]["estimate"], "reference": fe_hand,
            "tolerance": 1e-9,
            "detail": {"hand_fixed_effect": fe_hand, "hand_Q": q_hand,
                       "tool_Q": r["heterogeneity"]["Q"],
                       "hand_tau2_dl": tau2_hand,
                       "tool_tau2_dl": r["heterogeneity"]["tau2_dl"],
                       "tau2_abs_error": abs(r["heterogeneity"]["tau2_dl"]
                                             - tau2_hand),
                       "random_effects_dl": r["random_effects_dl"]["estimate"],
                       "I2_pct": r["heterogeneity"]["I2_pct"]}}


def _p2_power(lab):
    r = lab.invoke("sia.stats.power_analysis",
                   {"effect_size": 0.5, "n_per_group": 64,
                    "alpha": 0.05})["result"]
    return {"value": r["power"], "reference": 0.8015, "tolerance": 5e-4,
            "detail": {"method": r["method"],
                       "power_normal_approx": r["power_normal_approx"],
                       "df": r["df"]}}


def _p2_did(lab):
    rng = _random.Random(SEEDS["did"])
    records = []
    for u in range(400):
        g, base = u % 2, rng.gauss(0, 1)
        for per in (0, 1):
            records.append({"outcome": base + per * 1.0 + g * per * 2.5
                            + rng.gauss(0, 0.5),
                            "group": g, "period": per, "unit": u})
    r = lab.invoke("sia.causal.difference_in_differences",
                   {"records": records})["result"]
    return {"value": r["estimate"], "reference": 2.5, "tolerance": 0.35,
            "detail": {"synthetic": True, "seed": SEEDS["did"], "n_units": 400,
                       "se": r["se"], "ci": r["ci"],
                       "ci_contains_truth": r["ci"][0] <= 2.5 <= r["ci"][1],
                       "estimand": r["estimand"]}}


def _p2_iv(lab):
    rng = _random.Random(SEEDS["iv"])
    z_list, d_list, y_list = [], [], []
    for _ in range(8000):
        z, u = rng.randint(0, 1), rng.gauss(0, 1)
        d = 1 if 1.5 * z + u > 0 else 0
        z_list.append(z); d_list.append(d)
        y_list.append(3.0 * d + 2.0 * u + rng.gauss(0, 1))
    r = lab.invoke("sia.causal.instrumental_variable",
                   {"outcome": y_list, "treatment": d_list,
                    "instrument": z_list})["result"]
    return {"value": r["estimate"], "reference": 3.0, "tolerance": 0.5,
            "detail": {"synthetic": True, "seed": SEEDS["iv"], "n": 8000,
                       "se_robust_hc1": r["se_robust_hc1"], "ci": r["ci"],
                       "ci_contains_truth": r["ci"][0] <= 3.0 <= r["ci"][1],
                       "first_stage_F": r["first_stage"]["F"],
                       "estimand": r["estimand"]}}


def _p2_aipw(lab):
    rng = _random.Random(SEEDS["aipw"])
    xs, ts, ys = [], [], []
    for _ in range(4000):
        x = rng.gauss(0, 1)
        p = 1.0 / (1.0 + math.exp(-x))
        t = 1 if rng.random() < p else 0
        xs.append([x]); ts.append(t)
        ys.append(2.0 * t + x + rng.gauss(0, 1))
    r = lab.invoke("sia.causal.aipw",
                   {"covariates": xs, "treatment": ts, "outcome": ys,
                    "seed": 42})["result"]
    return {"value": r["estimate"], "reference": 2.0, "tolerance": 0.25,
            "detail": {"synthetic": True, "seed": SEEDS["aipw"], "n": 4000,
                       "se": r["se"], "ci": r["ci"],
                       "ci_contains_truth": r["ci"][0] <= 2.0 <= r["ci"][1],
                       "components": r["component_estimates"]}}


# Ishigami (a=7, b=0.1) analytical indices (Saltelli et al.).
ISHIGAMI_S1 = {"x1": 0.31390519, "x2": 0.44241114, "x3": 0.0}
ISHIGAMI_ST = {"x1": 0.55764855, "x2": 0.44241114, "x3": 0.24368367}


def _p2_sobol(lab):
    r = lab.invoke("sia.sensitivity.sobol", {
        "expression": "sin(x1)+7*sin(x2)**2+0.1*x3**4*sin(x1)",
        "bounds": {v: [-math.pi, math.pi] for v in ("x1", "x2", "x3")},
        "base_samples": 4096, "seed": SEEDS["sobol"]})["result"]
    got = {row["variable"]: row for row in r["indices_ranked_by_total"]}
    errors = {v: {"S1": got[v]["S1"], "S1_ref": ISHIGAMI_S1[v],
                  "S1_abs_error": abs(got[v]["S1"] - ISHIGAMI_S1[v]),
                  "ST": got[v]["ST"], "ST_ref": ISHIGAMI_ST[v],
                  "ST_abs_error": abs(got[v]["ST"] - ISHIGAMI_ST[v])}
              for v in ISHIGAMI_S1}
    worst = max(max(e["S1_abs_error"], e["ST_abs_error"])
                for e in errors.values())
    return {"value": worst, "reference": 0.0, "tolerance": 0.08,
            "detail": {"seed": SEEDS["sobol"], "base_samples": 4096,
                       "model_evaluations": r["model_evaluations"],
                       "per_variable": errors, "sum_S1": r["sum_S1"]}}


def _p2_timeseries(lab):
    rng = _random.Random(SEEDS["timeseries"])
    y = [10 + 0.3 * t + rng.gauss(0, 1) for t in range(132)]
    train, holdout = y[:120], y[120:]
    rmses = {}
    for method in ("holt", "naive", "drift"):
        r = lab.invoke("sia.timeseries.forecast",
                       {"series": train, "horizon": 12,
                        "method": method})["result"]
        rmses[method] = math.sqrt(
            sum((a - b) ** 2 for a, b in zip(r["point_forecast"], holdout))
            / len(holdout))
    ratio = rmses["holt"] / rmses["naive"]
    return {"value": ratio, "reference": 1.0, "tolerance": None,
            "passed": ratio < 1.0,
            "criterion": "holdout RMSE ratio Holt/naive < 1",
            "detail": {"synthetic": True, "seed": SEEDS["timeseries"],
                       "train_n": 120, "holdout_n": 12,
                       "holdout_rmse": rmses}}


def _p2_sealed(lab):
    evaluator = {"metric": "mse"}
    dataset = {"name": "final", "ids": [1, 2, 3], "targets": [1.0, 2.0, 3.0]}
    manifest = lab.invoke("sia.sealed.seal",
                          {"evaluator": evaluator, "dataset": dataset,
                           "seal_id": "benchmark-seal"})["result"]["manifest"]
    intact = lab.invoke("sia.sealed.verify",
                        {"manifest": manifest, "evaluator": evaluator,
                         "dataset": dataset})["result"]
    bad_ds = _copy.deepcopy(dataset); bad_ds["targets"][2] = 99.0
    tampered_ds = lab.invoke("sia.sealed.verify",
                             {"manifest": manifest, "evaluator": evaluator,
                              "dataset": bad_ds})["result"]
    tampered_ev = lab.invoke(
        "sia.sealed.verify",
        {"manifest": manifest, "evaluator": {"metric": "mae"},
         "dataset": dataset})["result"]
    detections = int(not tampered_ds["intact"]) + int(not tampered_ev["intact"])
    return {"value": detections, "reference": 2, "tolerance": 0,
            "passed": bool(intact["intact"]) and detections == 2,
            "detail": {"intact_verifies": intact["intact"],
                       "dataset_tamper_problems": tampered_ds["tamper_problems"],
                       "evaluator_tamper_problems":
                           tampered_ev["tamper_problems"]}}


def _p2_factorial(lab):
    results = [{"config": {"A": a, "B": b}, "score": s}
               for (a, b), s in [((0, 0), 10), ((1, 0), 14),
                                 ((0, 1), 12), ((1, 1), 20)]]
    r = lab.invoke("sia.ablation.factorial_analyze",
                   {"results": results})["result"]
    inter = r["interactions"]["AxB"]
    return {"value": inter["difference_of_differences"], "reference": 4.0,
            "tolerance": 1e-9,
            "detail": {"main_effects": r["main_effects"],
                       "main_effects_hand": {"A": 6.0, "B": 4.0},
                       "coded_regression_coefficient":
                           inter["coded_regression_coefficient"]}}


def _p2_publishing(lab):
    ms = {"title": "Effects & Sizes_1", "authors": ["A. Researcher"],
          "abstract": "Synthetic benchmark manuscript.",
          "keywords": ["benchmark"],
          "sections": [{"heading": "Introduction",
                        "text": "Prior work [@smith2020] and [@jones2021]."},
                       {"heading": "Results", "text": "Estimate 0.42."}],
          "references": [
              {"key": "smith2020", "authors": ["Smith, J."],
               "title": "A paper", "year": 2020, "doi": "10.1000/xyz"},
              {"key": "jones2021", "authors": ["Jones, K."],
               "title": "Another paper", "year": 2021}],
          "claims": [{"text": "Estimate is 0.42", "evidence_ids": ["ev1"]}]}
    md = lab.invoke("sia.publishing.export_markdown",
                    {"manuscript": ms})["result"]
    tex = lab.invoke("sia.publishing.export_latex",
                     {"manuscript": ms})["result"]
    pdf = lab.invoke("sia.publishing.export_pdf",
                     {"manuscript": ms, "filename": "benchmark.pdf"})["result"]
    cit = lab.invoke("sia.publishing.citation_audit",
                     {"manuscript": ms})["result"]
    claim = lab.invoke("sia.publishing.claim_evidence_audit",
                       {"manuscript": ms, "evidence_ids": ["ev1"]})["result"]
    pdf_bytes = _b64.b64decode(pdf["pdf_base64"])
    checks = {
        "markdown_has_title_and_doi": ("Effects & Sizes_1" in md["markdown"]
                                       and "10.1000/xyz" in md["markdown"]),
        "markdown_sha256_matches": md["sha256"] == hashlib.sha256(
            md["markdown"].encode()).hexdigest(),
        "latex_escapes_ampersand_and_underscore":
            r"Effects \& Sizes\_1" in tex["latex"],
        "latex_sha256_matches": tex["sha256"] == hashlib.sha256(
            tex["latex"].encode()).hexdigest(),
        "pdf_magic_bytes": pdf_bytes[:4] == b"%PDF",
        "citation_audit_clean": bool(cit["clean"]),
        "claim_audit_clean": bool(claim["clean"]),
    }
    return {"value": sum(checks.values()), "reference": len(checks),
            "tolerance": 0, "detail": {"checks": checks,
                                       "pdf_bytes": len(pdf_bytes),
                                       "markdown_bytes": md["bytes"],
                                       "latex_bytes": tex["bytes"]}}


TASKS_PHASE2 = [
    ("phase2-meta-analysis-reference", "sia.meta.pool", _p2_meta),
    ("phase2-power-analysis-reference", "sia.stats.power_analysis", _p2_power),
    ("phase2-causal-did-known-effect",
     "sia.causal.difference_in_differences", _p2_did),
    ("phase2-causal-iv-known-effect",
     "sia.causal.instrumental_variable", _p2_iv),
    ("phase2-causal-aipw-known-effect", "sia.causal.aipw", _p2_aipw),
    ("phase2-sobol-ishigami", "sia.sensitivity.sobol", _p2_sobol),
    ("phase2-timeseries-forecast-vs-naive", "sia.timeseries.forecast",
     _p2_timeseries),
    ("phase2-sealed-tamper-detection", "sia.sealed.seal+verify", _p2_sealed),
    ("phase2-ablation-factorial-interaction",
     "sia.ablation.factorial_analyze", _p2_factorial),
    ("phase2-publishing-export-correctness", "sia.publishing.export_*+audits",
     _p2_publishing),
]


def extract_number(result):
    """Best-effort numeric extraction; returns None if not plainly numeric."""
    if isinstance(result, (int, float)):
        return float(result)
    if isinstance(result, dict):
        for k in ("value", "result", "final", "count", "unique_count", "kept"):
            v = result.get(k)
            if isinstance(v, (int, float)):
                return float(v)
            if isinstance(v, list) and v and isinstance(v[-1], (int, float)):
                return float(v[-1])
        for k in ("records", "unique", "kept_records"):
            if isinstance(result.get(k), list):
                return float(len(result[k]))
    if isinstance(result, list) and result and isinstance(result[-1], (int, float)):
        return float(result[-1])
    return None


def _dep_versions():
    out = {}
    for name in ("numpy", "scipy", "sympy", "pandas"):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "unknown")
        except Exception as e:
            out[name] = f"unavailable: {type(e).__name__}"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=os.path.join(ROOT, "BENCHMARK_RESULTS.json"))
    ap.add_argument("--repeats", type=int, default=5)
    args = ap.parse_args()

    results = {
        "generated_by": "benchmarks/run_benchmarks.py",
        "note": "Measured values only. Baseline B is qualitative and carries no numeric score.",
        "generated_at_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "cpu_count": os.cpu_count(),
                        "sia_version": None, "optional_backends": None, "seeds": SEEDS,
                        "dependency_versions": _dep_versions()},
        "repeats": args.repeats,
        "baselines": {
            "A_native": {}, "B_skills_prompts": {
                "status": "qualitative_only",
                "description": "Host agent + Sia skills/prompts. Evaluate by documented expert review "
                               "against benchmarks/tasks.json criteria; this script assigns no number."},
            "C_sia_toolkit": {}},
    }

    for task_id, fn, err_fn in TASKS_A:
        entry, value = timed(fn, args.repeats)
        if value is not None:
            entry["value"] = value
            if err_fn is not None:
                entry["abs_error_vs_reference"] = err_fn(value)
        results["baselines"]["A_native"][task_id] = entry

    try:
        from sia import SiaLab
        lab = SiaLab()
        core_error = None
    except Exception as e:
        lab, core_error = None, f"{type(e).__name__}: {e}"

    if lab is not None:
        caps = lab.capabilities()
        results["environment"]["sia_version"] = caps["version"]
        results["environment"]["engines"] = caps["engines"]
        results["environment"]["tools"] = caps["tools"]
        results["environment"]["optional_backends"] = caps["optional_backends"]

    for task_id, tool_id, fn, reference in TASKS_C:
        if lab is None:
            results["baselines"]["C_sia_toolkit"][task_id] = {
                "status": "unavailable", "tool": tool_id, "error": core_error}
            continue
        entry, value = timed(lambda f=fn: f(lab), args.repeats)
        entry["tool"] = tool_id
        if value is not None:
            entry["value"] = value
            entry["reference"] = reference
            entry["abs_error_vs_reference"] = abs(value - reference)
        results["baselines"]["C_sia_toolkit"][task_id] = entry

    # Phase II tasks: measured against pre-stated references/tolerances.
    phase2 = {}
    for task_id, tool_id, fn in TASKS_PHASE2:
        if lab is None:
            phase2[task_id] = {"status": "unavailable", "tool": tool_id,
                               "error": core_error, "passed": False}
            continue
        entry, outcome = timed(lambda f=fn: f(lab), args.repeats)
        entry["tool"] = tool_id
        if outcome is not None:
            entry["value"] = outcome["value"]
            entry["reference"] = outcome["reference"]
            entry["tolerance"] = outcome["tolerance"]
            entry["abs_error_vs_reference"] = abs(
                outcome["value"] - outcome["reference"])
            if "passed" in outcome:
                entry["passed"] = bool(outcome["passed"])
            elif outcome["tolerance"] is not None:
                entry["passed"] = (entry["abs_error_vs_reference"]
                                   <= outcome["tolerance"])
            else:
                entry["passed"] = False
            if "criterion" in outcome:
                entry["criterion"] = outcome["criterion"]
            entry["detail"] = outcome["detail"]
        else:
            entry["passed"] = False
        phase2[task_id] = entry
    results["phase2"] = phase2
    results["summary"] = {
        "phase2_tasks": len(phase2),
        "phase2_passed": sum(1 for e in phase2.values() if e.get("passed")),
        "phase2_failed": [k for k, e in phase2.items() if not e.get("passed")],
        "baseline_A_tasks_ok": sum(
            1 for e in results["baselines"]["A_native"].values()
            if e.get("status") == "ok"),
        "baseline_C_tasks_ok": sum(
            1 for e in results["baselines"]["C_sia_toolkit"].values()
            if e.get("status") == "ok"),
        "note": "Counts are computed from the measured entries above; "
                "failures are recorded, never removed.",
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"Wrote {args.output}")
    for base, entries in results["baselines"].items():
        if isinstance(entries, dict):
            for k, v in entries.items():
                if isinstance(v, dict) and "status" in v:
                    print(f"  {base} {k}: {v['status']}"
                          + (f" err={v.get('abs_error_vs_reference')}" if "abs_error_vs_reference" in v else ""))


if __name__ == "__main__":
    main()
