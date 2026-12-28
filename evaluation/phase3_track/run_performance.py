#!/usr/bin/env python3
"""Phase III performance + hardware measurements. Everything measured on
this machine at run time; conditions (load, memory pressure from other
agents on the shared VM) are recorded, not hidden. No GPU claims."""
import json
import os
import random
import resource
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2]


def timed(fn, repeats=3):
    times = []
    result = None
    for _ in range(repeats):
        t = time.perf_counter()
        result = fn()
        times.append(time.perf_counter() - t)
    return median(times), times, result


def rss_mb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def main():
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "measurements": {}}
    m = out["measurements"]

    # cold import + registry build in a fresh interpreter
    code = ("import time; t=time.perf_counter();"
            "from sia import SiaLab; lab=SiaLab(root='.');"
            "print(time.perf_counter()-t, len(lab.registry.tools))")
    cold = []
    for _ in range(3):
        r = subprocess.run([sys.executable, "-c", code], capture_output=True,
                           text=True, cwd=ROOT,
                           env=dict(os.environ,
                                    PYTHONPATH=os.path.join(ROOT, "src")),
                           timeout=120)
        cold.append(float(r.stdout.split()[0]))
    m["cold_import_and_registry_s"] = {"median": median(cold), "runs": cold}

    from sia import SiaLab
    lab = SiaLab(root=ROOT)
    hw = lab.invoke("sia.hardware.discover_extended", {})["result"]
    out["hardware"] = hw
    m["rss_mb_after_import"] = rss_mb()

    # invoke overhead: trivial tool, 200 calls
    t = time.perf_counter()
    for _ in range(200):
        lab.invoke("sia.hardware.resource_budget", {"memory_mb": 128})
    m["invoke_overhead_ms_per_call"] = (time.perf_counter() - t) / 200 * 1000

    # numeric kernel scaling
    for n in (1000, 10000, 100000):
        med, runs, env = timed(lambda n=n: lab.invoke(
            "sia.numeric.integrate",
            {"expression": "sin(x)*exp(-x/3)", "a": 0, "b": 10, "n": n}))
        m[f"integrate_n{n}_s"] = {"median": med, "runs": runs,
                                  "value": env["result"]["value"]}

    # TF-IDF + LSA + dedup scaling (synthetic corpus, seeded)
    rng = random.Random(20261228)
    vocab = [f"term{i}" for i in range(800)]
    for n_docs in (1000, 10000):
        docs = [{"id": i, "text": " ".join(rng.choice(vocab)
                                           for _ in range(40))}
                for i in range(n_docs)]
        med, runs, _ = timed(lambda docs=docs: lab.invoke(
            "sia.search.tfidf",
            {"documents": docs, "query": "term1 term2 term3", "top_k": 10}),
            repeats=2)
        m[f"tfidf_{n_docs}_docs_s"] = {"median": med, "runs": runs}
        if n_docs == 1000:
            med, runs, env = timed(lambda docs=docs: lab.invoke(
                "sia.retrieval.hybrid_rank",
                {"documents": docs, "query": "term1 term2",
                 "local_semantic": "lsa", "dimensions": 16, "top_k": 10}),
                repeats=1)
            m["hybrid_lsa_1000_docs_s"] = {"median": med, "runs": runs,
                                          "method": env["result"]["method"]}
        sources = [{"id": str(i), "doi": f"10.1000/x{i % (n_docs * 9 // 10)}",
                    "title": " ".join(rng.choice(vocab) for _ in range(6))}
                   for i in range(n_docs)]
        med, runs, env = timed(lambda sources=sources: lab.invoke(
            "sia.literature.dedup", {"sources": sources}), repeats=2)
        m[f"dedup_{n_docs}_records_s"] = {
            "median": med, "runs": runs,
            "kept": env["result"]["kept_count"]}

    # citation graph 50k edges
    edges = [{"from": i, "to": (i * 7) % 20000} for i in range(50000)]
    med, runs, env = timed(lambda: lab.invoke(
        "sia.retrieval.citation_graph_explore", {"edges": edges}), repeats=2)
    m["citation_graph_50k_edges_s"] = {"median": med, "runs": runs,
                                       "nodes": env["result"]["node_count"]}

    # parallel graph: thread pool, CPU-bound vs sleep-bound nodes.
    # Sandbox nodes run in subprocesses (true parallelism); in-process
    # numeric nodes share the GIL.
    def graph_run(tool, params, nodes=4, parallel=True):
        g = lab.create_graph("perf", [
            {"id": f"n{i}", "tool": tool, "params": params}
            for i in range(nodes)])
        t = time.perf_counter()
        g.execute(lab, parallel=parallel, max_workers=4)
        return time.perf_counter() - t

    cpu_params = {"expression": "sin(x)*exp(-x/3)", "a": 0, "b": 10,
                  "n": 30000}
    serial = graph_run("sia.numeric.integrate", cpu_params, parallel=False)
    par = graph_run("sia.numeric.integrate", cpu_params, parallel=True)
    m["graph_cpu_inprocess_4_nodes"] = {
        "serial_s": serial, "parallel_threads_s": par,
        "speedup": serial / par if par else None,
        "note": "In-process tools share the GIL; expect ~1x for CPU work."}
    sleep_code = {"code": "import time; time.sleep(0.5); RESULT=1",
                  "timeout_s": 10}
    serial = graph_run("sia.experiment.sandbox_execute", sleep_code, parallel=False)
    par = graph_run("sia.experiment.sandbox_execute", sleep_code, parallel=True)
    m["graph_sandbox_4_nodes"] = {
        "serial_s": serial, "parallel_threads_s": par,
        "speedup": serial / par if par else None,
        "note": "Sandbox nodes are subprocesses; threads only wait."}

    # checkpoint / resume cost + failure recovery
    tmp = tempfile.mkdtemp(prefix="sia-perf-")
    g = lab.create_graph("ckpt", [
        {"id": f"n{i}", "tool": "sia.numeric.integrate",
         "params": {"expression": "x**2", "a": 0, "b": 1, "n": 2000}}
        for i in range(20)])
    g.execute(lab)
    ckpt = os.path.join(tmp, "ckpt.json")
    med, runs, info = timed(lambda: g.checkpoint(ckpt), repeats=3)
    m["checkpoint_20_nodes_s"] = {"median": med, "runs": runs,
                                  "bytes": os.path.getsize(ckpt)}
    from sia.orchestrator import ExecutionGraph
    med, runs, _ = timed(lambda: ExecutionGraph.resume(ckpt), repeats=3)
    m["resume_load_s"] = {"median": med, "runs": runs}

    # failure recovery: node b fails first (bad expression), fix, resume
    g2 = lab.create_graph("fail", [
        {"id": "a", "tool": "sia.numeric.integrate",
         "params": {"expression": "x", "a": 0, "b": 1, "n": 100}},
        {"id": "b", "tool": "sia.numeric.integrate",
         "params": {"expression": "undefined_name(x)", "a": 0, "b": 1,
                    "n": 100}, "depends_on": ["a"]}])
    failure = None
    try:
        g2.execute(lab, parallel=False)
    except Exception as e:
        failure = f"{type(e).__name__}: {e}"
    kept_after_failure = sorted(g2.results)
    g2.update_node("b", params={"expression": "x**3", "a": 0, "b": 1,
                                "n": 100})
    g2.execute(lab, parallel=False)
    m["failure_recovery"] = {
        "failure": failure, "results_kept_after_failure": kept_after_failure,
        "status_after_fix_and_resume": g2.status,
        "completed": sorted(g2.results),
        "note": "Completed nodes are not re-run on resume (pending "
                "excludes results); the failed node is retried."}

    # cancellation latency: cancel during a long sandbox node batch.
    # Cooperative: the running batch finishes; later batches never start.
    g3 = lab.create_graph("cancel", [
        {"id": "slow", "tool": "sia.experiment.sandbox_execute",
         "params": {"code": "import time; time.sleep(3); RESULT=1",
                    "timeout_s": 10}},
        {"id": "after", "tool": "sia.numeric.integrate",
         "params": {"expression": "x", "a": 0, "b": 1, "n": 10},
         "depends_on": ["slow"]}])
    t0 = time.perf_counter()
    thread = threading.Thread(
        target=lambda: g3.execute(lab, parallel=False), daemon=True)
    thread.start()
    time.sleep(0.5)
    cancel_at = time.perf_counter()
    g3.cancel()
    thread.join(timeout=30)
    m["cancellation"] = {
        "cancel_requested_after_s": cancel_at - t0,
        "execute_returned_after_s": time.perf_counter() - t0,
        "final_status": g3.status,
        "completed": sorted(g3.results),
        "note": "Running node is NOT interrupted; cancellation takes "
                "effect between batches. 'after' never ran."}

    # resource budgets: sandbox memory + timeout enforcement
    for label, params in (
            ("sandbox_memory_cap_256mb_alloc_600mb",
             {"code": "x=bytearray(600*1024*1024); RESULT=len(x)",
              "memory_mb": 256, "timeout_s": 10}),
            ("sandbox_timeout_2s_busy_loop",
             {"code": "while True: pass", "timeout_s": 2}),
            ("sandbox_output_flood_200mb",
             {"code": "print('x'*200_000_000); RESULT='done'",
              "timeout_s": 15})):
        t = time.perf_counter()
        env = lab.invoke("sia.experiment.sandbox_execute", params)
        r = env["result"]
        m[label] = {"ok": r["ok"], "error": (r["error"] or "")[:160],
                    "wall_s": time.perf_counter() - t,
                    "stdout_returned_chars": len(r["stdout"])}

    # literature cache: second identical call replays from disk (mock-free
    # local measurement of cache read path via a pre-seeded cache entry)
    from sia import research
    cache_dir = os.path.join(tmp, "litcache")
    url = "https://api.crossref.org/works?query=test&rows=2"
    research._cache_write(cache_dir, url, json.dumps(
        {"message": {"items": [], "total-results": 0}}), 200)
    med, runs, (data, meta) = timed(lambda: research._get_json_meta(
        url, cache_dir=cache_dir), repeats=5)
    m["literature_cache_hit_s"] = {"median": med, "runs": runs,
                                   "cache_hit": meta["cache_hit"]}

    # large dataset: 200k-row CSV through the data tool if present
    rows = ["a,b,c"] + [f"{i},{i*2},{i%7}" for i in range(200000)]
    csv_text = "\n".join(rows)
    try:
        med, runs, env = timed(lambda: lab.invoke(
            "sia.data.csv_profile", {"csv_text": csv_text}), repeats=1)
        m["csv_profile_200k_rows_s"] = {"median": med, "runs": runs,
                                        "result_keys":
                                            sorted(env["result"])[:8]}
    except Exception as e:
        m["csv_profile_200k_rows_s"] = {"error": f"{type(e).__name__}: {e}"}

    m["rss_mb_peak"] = rss_mb()
    out["conditions"] = {
        "load_average_at_start": os.getloadavg(),
        "note": "Shared VM; other agents may contend for CPU/memory. "
                "Medians of repeated runs; treat as order-of-magnitude, "
                "not benchmark-grade isolation."}
    with open(os.path.join(HERE, "PERFORMANCE_RESULTS.json"), "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print(json.dumps(m, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
