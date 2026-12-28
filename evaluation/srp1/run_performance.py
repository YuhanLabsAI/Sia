#!/usr/bin/env python3
"""SRP 1.0 performance measurements. Medians of repeats on whatever
machine runs this; conditions are recorded in the output. No claim is
made beyond these numbers.

    PYTHONPATH=src python3 evaluation/srp1/run_performance.py
Writes evaluation/srp1/PERFORMANCE_RESULTS.json
"""
import json
import math
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))


def median_ms(fn, n):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(ts), 3)


def main():
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "python": sys.version.split()[0],
           "load_average": os.getloadavg(), "measurements": {}}
    m = out["measurements"]

    env = {**os.environ, "PYTHONPATH": os.path.join(ROOT, "src")}
    cold = []
    for _ in range(5):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-c",
                        "from sia import SiaLab; SiaLab()"],
                       env=env, capture_output=True, timeout=60)
        cold.append((time.perf_counter() - t0) * 1000)
    m["cold_import_plus_registry_ms"] = round(statistics.median(cold), 1)
    cli = []
    for _ in range(3):
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-m", "sia.cli", "capabilities"],
                       env=env, capture_output=True, timeout=60)
        cli.append((time.perf_counter() - t0) * 1000)
    m["cli_capabilities_cold_ms"] = round(statistics.median(cli), 1)

    from sia import SiaLab, dispatch
    lab = SiaLab(root=ROOT)
    m["rss_after_import_mb"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    m["capabilities_ms"] = median_ms(lab.capabilities, 200)
    lab.registry.list_tools()
    m["list_tools_cached_ms"] = median_ms(lab.registry.list_tools, 200)
    m["list_tools_json_ms"] = median_ms(
        lambda: json.dumps(lab.registry.list_tools()), 50)
    m["list_tools_json_kb"] = round(
        len(json.dumps(lab.registry.list_tools())) / 1024, 1)
    m["dispatch_capabilities_ms"] = median_ms(
        lambda: dispatch(lab, "sia.capabilities.list"), 200)
    m["protocol_describe_ms"] = median_ms(
        lambda: dispatch(lab, "sia.protocol.describe"), 50)
    for n in (1000, 10000, 100000):
        m[f"integrate_n{n}_ms"] = median_ms(
            lambda n=n: lab.invoke(
                "sia.numeric.integrate",
                {"expression": "sin(x)*exp(-x/10)", "a": 0,
                 "b": math.pi, "n": n}), 5)
    m["invoke_trivial_ms"] = median_ms(
        lambda: lab.invoke("sia.code.evaluate", {"expression": "1+1"}),
        200)

    with tempfile.TemporaryDirectory(prefix="sia-perf-") as tmp:
        ws_path = os.path.join(tmp, "ws")
        lab.create_workspace(ws_path, "perf")
        for i in range(50):
            lab.workspace.add_artifact(f"a{i}.txt", "x" * 4096)
        m["workspace_checkpoint_50x4kb_ms"] = median_ms(
            lambda: lab.checkpoint_workspace("perf"), 5)
        cid = lab.list_checkpoints()["head_checkpoint"]
        m["workspace_restore_ms"] = median_ms(
            lambda: lab.restore_workspace(cid), 5)
        # graph checkpoint/resume, 20 nodes
        g = lab.create_graph("perf", [
            {"id": f"n{i}", "tool": "sia.code.evaluate",
             "params": {"expression": f"{i}+1"}} for i in range(20)])
        g.execute(lab, parallel=False)
        cp = os.path.join(tmp, "graph.json")
        m["graph_checkpoint_20_nodes_ms"] = median_ms(
            lambda: g.checkpoint(cp), 20)
        from sia.orchestrator import ExecutionGraph
        m["graph_resume_20_nodes_ms"] = median_ms(
            lambda: ExecutionGraph.resume(cp), 20)
        # sandbox overhead: confined vs process-only
        from sia.sandbox import run_sandboxed
        r = run_sandboxed("RESULT=1", timeout_s=10)
        m["sandbox_confinement"] = r["isolation"]["confinement"]
        m["sandbox_confined_ms"] = median_ms(
            lambda: run_sandboxed("RESULT=1", timeout_s=10), 5)
        m["sandbox_process_only_ms"] = median_ms(
            lambda: run_sandboxed("RESULT=1", timeout_s=10,
                                  confinement="none"), 5)

    # REST throughput (localhost, keep-alive via http.client)
    import http.client
    import threading
    from sia.api import make_handler, _BoundedServer
    server = _BoundedServer(("127.0.0.1", 0), make_handler(lab))
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        body = json.dumps({"operation": "sia.capabilities.list",
                           "params": {}})
        t0 = time.perf_counter()
        for _ in range(200):
            conn.request("POST", "/srp", body,
                         {"Content-Type": "application/json"})
            resp = conn.getresponse(); resp.read()
        m["rest_srp_capabilities_req_per_s"] = round(
            200 / (time.perf_counter() - t0), 1)
        conn.close()
    finally:
        server.shutdown(); server.server_close()

    out_path = os.path.join(os.path.dirname(__file__),
                            "PERFORMANCE_RESULTS.json")
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))
    print("wrote", out_path)


if __name__ == "__main__":
    main()
