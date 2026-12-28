"""Experiment design/execution, data processing, code analysis, benchmarks,
visualization, validation/publication support, hardware and artifacts."""
from __future__ import annotations

import ast
import csv
import hashlib
import io
import itertools
import json
import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter

from .compute import compile_expr
from .errors import ValidationError, ExecutionError


# ---------- experiment design ----------
def factorial_design(params, ctx):
    factors = params["factors"]  # {name: [levels]}
    names = list(factors)
    runs = [dict(zip(names, combo)) for combo in
            itertools.product(*[factors[n] for n in names])]
    if len(runs) > 100000:
        raise ValidationError("design too large (>100k runs)")
    return {"runs": runs, "run_count": len(runs),
            "method": "full factorial", "factors": names}


def latin_hypercube(params, ctx):
    bounds = params["bounds"]; n = int(params.get("samples", 20))
    seed = int(params.get("seed", 42)); rng = random.Random(seed)
    axes = {}
    for name, (lo, hi) in bounds.items():
        strata = [(lo + (hi - lo) * (i + rng.random()) / n) for i in range(n)]
        rng.shuffle(strata)
        axes[name] = strata
    samples = [{name: axes[name][i] for name in bounds} for i in range(n)]
    return {"samples": samples, "count": n, "seed": seed,
            "method": "Latin hypercube sampling"}


def parameter_sweep(params, ctx):
    variables = params["variables"]
    f = compile_expr(params["expression"], variables=tuple(variables))
    grid = params["grid"]  # {var: [values]}
    rows = []
    for combo in itertools.product(*[grid[v] for v in variables]):
        env = dict(zip(variables, combo))
        rows.append({**env, "value": f(**env)})
        if len(rows) > 100000:
            raise ValidationError("sweep too large")
    best = min(rows, key=lambda r: r["value"])
    return {"rows": rows, "count": len(rows), "best": best}


def sensitivity_oat(params, ctx):
    variables = params["variables"]
    f = compile_expr(params["expression"], variables=tuple(variables))
    base = {v: float(params["base"][v]) for v in variables}
    delta = float(params.get("relative_delta", 0.1))
    y0 = f(**base)
    effects = []
    for v in variables:
        step = abs(base[v]) * delta if base[v] != 0 else delta
        up = dict(base); up[v] += step
        down = dict(base); down[v] -= step
        dy = f(**up) - f(**down)
        effects.append({"variable": v, "effect": dy,
                        "normalized_sensitivity":
                            (dy / y0) / (2 * delta) if y0 else None})
    effects.sort(key=lambda e: -abs(e["effect"]))
    return {"base_value": y0, "effects_ranked": effects,
            "method": "one-at-a-time central sensitivity",
            "note": "Local measure; interactions are not captured (use factorial/Sobol designs for global sensitivity)."}


def ablation(params, ctx):
    """Compare full configuration vs ablated variants supplied by the agent."""
    full = float(params["full_score"])
    rows = []
    for name, score in params["ablated"].items():
        rows.append({"removed": name, "score": float(score),
                     "delta_vs_full": float(score) - full})
    rows.sort(key=lambda r: r["delta_vs_full"])
    return {"full_score": full, "ablations": rows,
            "most_important": rows[0]["removed"] if rows else None,
            "note": "Scores are agent-supplied measurements; the tool computes deltas only."}


# ---------- data ----------
def csv_profile(params, ctx):
    text = params["csv_text"]
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise ValidationError("no data rows")
    columns = {}
    for col in rows[0]:
        vals = [r[col] for r in rows]
        missing = sum(1 for v in vals if v is None or v.strip() == "")
        numeric = []
        for v in vals:
            try:
                numeric.append(float(v))
            except (TypeError, ValueError):
                pass
        info = {"missing": missing, "unique": len(set(vals)),
                "numeric_count": len(numeric)}
        if numeric and len(numeric) == len(vals) - missing:
            info.update({"type": "numeric", "mean": statistics.fmean(numeric),
                         "min": min(numeric), "max": max(numeric),
                         "std": statistics.pstdev(numeric) if len(numeric) > 1 else 0.0})
        else:
            info["type"] = "categorical"
            info["top_values"] = Counter(vals).most_common(5)
        columns[col] = info
    return {"row_count": len(rows), "columns": columns}


def csv_clean(params, ctx):
    rows = list(csv.DictReader(io.StringIO(params["csv_text"])))
    if not rows:
        raise ValidationError("no data rows")
    drop_dupes = params.get("drop_duplicates", True)
    seen, kept, dropped = set(), [], 0
    for r in rows:
        key = tuple(sorted(r.items()))
        if drop_dupes and key in seen:
            dropped += 1
            continue
        seen.add(key)
        kept.append({k: (v.strip() if isinstance(v, str) else v)
                     for k, v in r.items()})
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
    writer.writeheader(); writer.writerows(kept)
    return {"csv_text": out.getvalue(), "input_rows": len(rows),
            "output_rows": len(kept), "duplicates_dropped": dropped}


# ---------- code / algorithm analysis ----------
def code_analysis(params, ctx):
    code = params["code"]
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ValidationError(f"syntax error: {e}")
    functions = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity = 1
            for sub in ast.walk(node):
                if isinstance(sub, (ast.If, ast.For, ast.While, ast.ExceptHandler,
                                    ast.With, ast.comprehension)):
                    complexity += 1
                elif isinstance(sub, ast.BoolOp):
                    complexity += len(sub.values) - 1
            functions.append({"name": node.name, "line": node.lineno,
                              "cyclomatic_complexity": complexity,
                              "args": [a.arg for a in node.args.args]})
    imports = sorted({(n.module or "") if isinstance(n, ast.ImportFrom)
                      else a.name for n in ast.walk(tree)
                      if isinstance(n, (ast.Import, ast.ImportFrom))
                      for a in ([type("x", (), {"name": n.module or ""})]
                                if isinstance(n, ast.ImportFrom) else n.names)})
    return {"functions": functions, "imports": imports,
            "lines": len(code.splitlines()),
            "max_complexity": max((f["cyclomatic_complexity"] for f in functions),
                                  default=0)}


def complexity_fit(params, ctx):
    """Fit empirical growth: log(time) vs log(n) slope -> exponent estimate."""
    ns = [float(v) for v in params["sizes"]]
    ts = [float(v) for v in params["times"]]
    if len(ns) != len(ts) or len(ns) < 3 or any(v <= 0 for v in ns + ts):
        raise ValidationError("sizes/times must match, length>=3, all positive")
    lx = [math.log(v) for v in ns]; ly = [math.log(v) for v in ts]
    mx, my = statistics.fmean(lx), statistics.fmean(ly)
    slope = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / \
        sum((x - mx) ** 2 for x in lx)
    return {"estimated_exponent": slope,
            "interpretation": f"runtime grows approximately as n^{slope:.2f} over measured range",
            "note": "Empirical fit over measured sizes only; not an asymptotic proof."}


def benchmark_run(params, ctx):
    """Time a whitelisted math expression over input sizes (real measurement)."""
    f = compile_expr(params["expression"], variables=("n",))
    sizes = params.get("sizes", [100, 1000, 10000])
    repeats = int(params.get("repeats", 5))
    results = []
    for size in sizes:
        times = []
        for _ in range(repeats):
            tracemalloc.start()
            t0 = time.perf_counter()
            acc = 0.0
            for i in range(int(size)):
                acc += f(n=float(i + 1))
            times.append(time.perf_counter() - t0)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        results.append({"size": int(size), "median_s": statistics.median(times),
                        "min_s": min(times), "peak_memory_bytes": peak,
                        "checksum": acc})
    return {"results": results, "repeats": repeats,
            "note": "Measured on this machine at call time; compare only under equivalent conditions."}


def svg_chart(params, ctx):
    xs = [float(v) for v in params["xs"]]; ys = [float(v) for v in params["ys"]]
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValidationError("xs/ys must match, length >= 2")
    w, h, pad = 640, 400, 50
    xmin, xmax = min(xs), max(xs); ymin, ymax = min(ys), max(ys)
    if xmax == xmin or ymax == ymin:
        raise ValidationError("degenerate axis range")
    def px(x): return pad + (x - xmin) / (xmax - xmin) * (w - 2 * pad)
    def py(y): return h - pad - (y - ymin) / (ymax - ymin) * (h - 2 * pad)
    points = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in zip(xs, ys))
    title = params.get("title", "Sia chart")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
           f'<rect width="100%" height="100%" fill="white"/>'
           f'<text x="{w//2}" y="24" text-anchor="middle" font-family="sans-serif">{title}</text>'
           f'<line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="black"/>'
           f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="black"/>'
           f'<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="2"/>'
           f'<text x="{pad}" y="{h-28}" font-family="sans-serif" font-size="11">{xmin:g}</text>'
           f'<text x="{w-pad-30}" y="{h-28}" font-family="sans-serif" font-size="11">{xmax:g}</text>'
           f'<text x="4" y="{pad}" font-family="sans-serif" font-size="11">{ymax:g}</text>'
           f'<text x="4" y="{h-pad}" font-family="sans-serif" font-size="11">{ymin:g}</text>'
           f'</svg>')
    return {"svg": svg, "points": len(xs), "format": "SVG (dependency-free)"}


# ---------- reproducibility / artifacts / hardware ----------
def hash_artifact(params, ctx):
    content = params["content"]
    data = content.encode() if isinstance(content, str) else json.dumps(
        content, sort_keys=True).encode()
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "algorithm": "SHA-256"}


def environment_capture(params, ctx):
    from .compute import backends
    return {"python": sys.version, "platform": platform.platform(),
            "machine": platform.machine(), "cpu_count": os.cpu_count(),
            "backends": backends(), "captured_at": time.time()}


def reproducibility_manifest(params, ctx):
    manifest = {
        "experiment_id": params["experiment_id"],
        "objective": params.get("objective"),
        "hypothesis": params.get("hypothesis"),
        "parameters": params.get("parameters", {}),
        "random_seed": params.get("seed"),
        "inputs": params.get("inputs", []),
        "environment": environment_capture({}, ctx),
        "created_at": time.time(),
    }
    canonical = json.dumps(manifest, sort_keys=True, default=str)
    manifest["manifest_sha256"] = hashlib.sha256(canonical.encode()).hexdigest()
    return {"manifest": manifest}


def hardware_discovery(params, ctx):
    from .compute import backends
    mem_total = None
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    mem_total = int(line.split()[1]) * 1024
    except OSError:
        pass
    gpu = os.path.exists("/dev/nvidia0") or os.path.exists("/dev/dri")
    return {"cpu_architecture": platform.machine(),
            "cpu_count": os.cpu_count(),
            "memory_total_bytes": mem_total,
            "gpu_detected": gpu,
            "gpu_note": ("GPU device node detected; accelerator support is "
                         "not claimed without a tested backend." if gpu else
                         "No GPU detected on this machine; CPU execution only. "
                         "CUDA/ROCm/Metal compatibility is NOT claimed."),
            "os": platform.platform(),
            "python": platform.python_version(),
            "optional_backends": backends(),
            "disk_free_bytes": _disk_free()}


def _disk_free():
    try:
        st = os.statvfs(os.getcwd())
        return st.f_bavail * st.f_frsize
    except OSError:
        return None


def resource_budget(params, ctx):
    hw = hardware_discovery({}, ctx)
    requested_mem = params.get("memory_mb", 512)
    available_mb = (hw["memory_total_bytes"] // (1024 * 1024)
                    if hw["memory_total_bytes"] else None)
    return {"requested": params, "hardware": hw,
            "memory_fits": (available_mb is None or requested_mem <= available_mb),
            "recommendation": ("Within detected memory." if available_mb and
                               requested_mem <= available_mb else
                               "Reduce memory, batch the work, or use an "
                               "authorized larger environment."),
            "paid_services_required": False}


# ---------- validation / publication ----------
def peer_review_checklist(params, ctx):
    checks = params["checks"]  # {criterion: bool}
    criteria = ["question_clear", "methods_reproducible", "statistics_valid",
                "limitations_stated", "citations_verified", "data_available",
                "ethics_addressed", "conclusions_supported"]
    rows = [{"criterion": c, "passed": bool(checks.get(c, False)),
             "assessed": c in checks} for c in criteria]
    passed = sum(r["passed"] for r in rows)
    return {"criteria": rows, "passed": passed, "total": len(criteria),
            "score": passed / len(criteria),
            "unassessed": [r["criterion"] for r in rows if not r["assessed"]],
            "note": "Checklist arithmetic only; scientific judgment is the reviewer's (host agent's)."}


def integrity_check(params, ctx):
    issues = []
    for ref in params.get("references", []):
        if not ref.get("doi") and not ref.get("url"):
            issues.append({"reference": ref.get("title"),
                           "issue": "no DOI or URL: not independently verifiable"})
        if ref.get("retracted"):
            issues.append({"reference": ref.get("title"),
                           "issue": "marked retracted"})
        if not ref.get("year"):
            issues.append({"reference": ref.get("title"),
                           "issue": "missing year"})
    for claim in params.get("claims", []):
        if not claim.get("evidence_ids"):
            issues.append({"claim": claim.get("text"),
                           "issue": "claim without linked evidence"})
    return {"issues": issues, "issue_count": len(issues),
            "clean": len(issues) == 0}


def writing_structure_check(params, ctx):
    sections = params["sections"]  # {name: text}
    required = params.get("required_sections",
                          ["abstract", "introduction", "methods", "results",
                           "discussion", "limitations", "references"])
    rows = []
    for name in required:
        text = sections.get(name, "")
        rows.append({"section": name, "present": bool(text.strip()),
                     "words": len(text.split())})
    return {"sections": rows,
            "missing": [r["section"] for r in rows if not r["present"]],
            "total_words": sum(r["words"] for r in rows)}


def innovation_score(params, ctx):
    """Transparent multi-criteria scoring with agent-supplied weights/scores."""
    criteria = params["criteria"]  # {name: {score 0-1, weight}}
    total_w = sum(c["weight"] for c in criteria.values())
    if total_w <= 0:
        raise ValidationError("weights must sum to a positive value")
    weighted = sum(c["score"] * c["weight"] for c in criteria.values()) / total_w
    return {"weighted_score": weighted,
            "breakdown": {k: {"score": v["score"], "weight": v["weight"],
                              "contribution": v["score"] * v["weight"] / total_w}
                          for k, v in criteria.items()},
            "note": "Scores/weights are agent judgments; arithmetic is transparent and reproducible. Novelty is not established by a score."}


def technology_compare(params, ctx):
    techs = params["technologies"]  # [{name, criteria:{k:score}}]
    weights = params["weights"]
    rows = []
    for t in techs:
        score = sum(t["criteria"].get(k, 0) * w for k, w in weights.items()) / \
            max(1e-12, sum(weights.values()))
        rows.append({"name": t["name"], "weighted_score": score,
                     "criteria": t["criteria"]})
    rows.sort(key=lambda r: -r["weighted_score"])
    return {"ranking": rows,
            "note": "Ranking follows supplied scores/weights; verify licences and maintenance from primary sources."}


def documentation_generate(params, ctx):
    lab = getattr(ctx, "lab", None)
    if lab is None:
        raise ExecutionError("documentation generation requires a SiaLab context")
    lines = ["# Sia Tool Reference (generated from the live registry)", ""]
    for engine in lab.registry.list_engines():
        lines.append(f"## {engine['name']} (`{engine['id']}`)")
        lines.append(engine["purpose"])
        for tool_id in engine["tools"]:
            t = lab.registry.describe_tool(tool_id)
            lines.append(f"- `{t['id']}` v{t['version']} — {t['purpose']}")
            if t["limitations"]:
                lines.append(f"  - Limitations: {'; '.join(t['limitations'])}")
        lines.append("")
    return {"markdown": "\n".join(lines),
            "engines": len(lab.registry.engines),
            "tools": len(lab.registry.tools)}
