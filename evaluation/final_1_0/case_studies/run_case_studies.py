#!/usr/bin/env python3
"""Rerun 10 case studies unchanged; compare results.json hashes vs the
pre-rerun snapshot (prior_results_snapshot.json). Failures kept."""
import hashlib, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STUDIES = ["01_meta_analysis", "02_causal_inference", "03_time_series_forecasting",
           "04_symbolic_discovery", "05_algorithm_optimization", "06_scientific_ml",
           "07_global_sensitivity", "08_systematic_literature_review"]
CASES = [(s, f"studies/phase3/{s}/run_study.py", f"studies/phase3/{s}/results.json")
         for s in STUDIES] + [
    ("demo5_sealed", "demonstrations/demo5_controlled_comparison_sealed.py",
     "demonstrations/artifacts/demo5_controlled_comparison_sealed/results.json"),
    ("bcg_trackb", "evaluation/trackb/run_bcg_study.py",
     "evaluation/trackb/bcg_study_results.json")]
snap = {f["path"]: f["sha256"] for f in json.load(
    open(os.path.join(HERE, "..", "prior_results_snapshot.json"))
)["snapshot_before_rerun_2026-12-28"]}
results = []
for name, script, res in CASES:
    t0 = time.perf_counter()
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    r = subprocess.run([sys.executable, script], cwd=ROOT, env=env,
                       capture_output=True, text=True, timeout=900)
    path = os.path.join(ROOT, res)
    after = hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.exists(path) else None
    headline = None
    if os.path.exists(path):
        try:
            d = json.load(open(path)); headline = d.get("headline", str(d)[:300])
        except Exception as e:
            headline = f"unparseable: {e}"
    rec = {"case": name, "script": script, "exit_code": r.returncode,
           "runtime_s": round(time.perf_counter() - t0, 2),
           "results_path": res, "sha256_before": snap.get(res),
           "sha256_after": after, "hash_identical": snap.get(res) == after,
           "headline": headline,
           "stderr_tail": r.stderr[-500:] if r.returncode else ""}
    results.append(rec)
    print(name, "exit", r.returncode, f"{rec['runtime_s']}s", "identical", rec["hash_identical"])
out = {"n_cases": len(results),
       "passed_exit0": sum(r["exit_code"] == 0 for r in results),
       "hash_identical": sum(r["hash_identical"] for r in results),
       "total_runtime_s": round(sum(r["runtime_s"] for r in results), 2),
       "cases": results}
json.dump(out, open(os.path.join(HERE, "case_study_rerun_results.json"), "w"), indent=1, default=str)
print(json.dumps({k: out[k] for k in ("n_cases", "passed_exit0", "hash_identical", "total_runtime_s")}))
