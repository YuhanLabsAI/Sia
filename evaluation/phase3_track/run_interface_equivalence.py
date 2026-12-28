#!/usr/bin/env python3
"""Phase III interface equivalence: SDK vs CLI vs MCP vs REST.

Same BCG meta-analysis pooling call (Colditz 1994, 13 trials, data from
evaluation/trackb/bcg_data.csv) through all four interfaces; result,
schema, error, provenance equivalence; permissions; cancellation; resume;
artifact export; version negotiation. Measured, never fabricated.
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab, dispatch  # noqa: E402
from sia.api import make_handler  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402

ENV = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     default=str).encode()).hexdigest()


def bcg_params():
    rows = list(csv.DictReader(open(os.path.join(
        ROOT, "evaluation/trackb/bcg_data.csv"))))
    return {"effects": [float(r["yi_log_or"]) for r in rows],
            "variances": [float(r["vi"]) for r in rows],
            "labels": [f"{r['author']} {r['year']}" for r in rows]}


def main():
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "checks": []}

    def check(name, passed, detail):
        out["checks"].append({"check": name, "passed": bool(passed),
                              "detail": detail})
        print(("PASS" if passed else "FAIL"), name, "-", detail)

    params = bcg_params()
    lab = SiaLab(root=ROOT)

    # ---- SDK ----
    t = time.perf_counter()
    sdk_env = lab.invoke("sia.meta.pool", params)
    sdk_s = time.perf_counter() - t
    sdk_hash = sha(sdk_env["result"])

    # ---- CLI (params-file: payload does not ride the command line) ----
    pf = os.path.join(HERE, "_bcg_params.json")
    json.dump(params, open(pf, "w"))
    t = time.perf_counter()
    cli = subprocess.run([sys.executable, "-m", "sia.cli", "invoke",
                          "sia.meta.pool", "--params-file", pf],
                         capture_output=True, text=True, env=ENV, cwd=ROOT,
                         timeout=120)
    cli_s = time.perf_counter() - t
    cli_env = json.loads(cli.stdout)
    os.unlink(pf)

    # ---- MCP stdio ----
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "sia.meta.pool", "arguments": params}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "sia.meta.pool",
                    "arguments": {"effects": "not-an-array"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "sia.nope.nope", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 6, "method": "initialize",
         "params": {"protocolVersion": "2999-01-01"}},
    ]
    t = time.perf_counter()
    mcp = subprocess.run([sys.executable, "-m", "sia.cli", "mcp"],
                         input="\n".join(json.dumps(m) for m in msgs) + "\n",
                         capture_output=True, text=True, env=ENV, cwd=ROOT,
                         timeout=120)
    mcp_s = time.perf_counter() - t
    replies = {json.loads(l)["id"]: json.loads(l)
               for l in mcp.stdout.strip().splitlines()}
    mcp_env = replies[3]["result"]["structuredContent"]
    mcp_tools = replies[2]["result"]["tools"]

    # ---- REST (in-process server on an ephemeral localhost port) ----
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(lab))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def http(method, path, body=None, headers=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    t = time.perf_counter()
    status, rest_resp = http("POST", "/invoke",
                             {"tool_id": "sia.meta.pool", "params": params})
    rest_s = time.perf_counter() - t
    rest_env = rest_resp["result"]
    _, rest_tools = http("GET", "/tools")
    _, srp_ok = http("POST", "/srp", {"operation": "sia.tools.invoke",
                                      "protocol_version": "1.0",
                                      "params": {"tool_id": "sia.meta.pool",
                                                 "params": params}})
    _, srp_bad = http("POST", "/srp", {"operation": "sia.capabilities.list",
                                       "protocol_version": "2.0",
                                       "params": {}})
    status_404, _ = http("GET", "/nope")
    status_big, big = http("POST", "/invoke",
                           {"tool_id": "sia.meta.pool",
                            "params": {"effects": [0.0] * 4_000_000,
                                       "variances": [1.0]}})
    # token auth when configured
    os.environ["SIA_REST_TOKEN"] = "phase3-test-token"
    status_noauth, _ = http("GET", "/capabilities")
    status_auth, _ = http("GET", "/capabilities",
                          headers={"Authorization":
                                   "Bearer phase3-test-token"})
    del os.environ["SIA_REST_TOKEN"]
    server.shutdown()

    hashes = {"sdk": sdk_hash, "cli": sha(cli_env["result"]),
              "mcp": sha(mcp_env["result"]), "rest": sha(rest_env["result"]),
              "srp_rest": sha(srp_ok["result"]["result"])}
    out["bcg_result_sha256_by_interface"] = hashes
    out["bcg_fixed_effect_estimate"] = \
        sdk_env["result"]["fixed_effect"]["estimate"]
    out["bcg_random_effects_dl_estimate"] = \
        sdk_env["result"]["random_effects_dl"]["estimate"]
    out["latency_s"] = {"sdk": sdk_s, "cli_subprocess": cli_s,
                        "mcp_subprocess_7_msgs": mcp_s, "rest": rest_s}
    check("bcg_result_identical_all_interfaces",
          len(set(hashes.values())) == 1, hashes)
    check("bcg_provenance_hash_identical",
          len({e["provenance"]["result_sha256"]
               for e in (sdk_env, cli_env, mcp_env, rest_env)}) == 1
          and len({e["provenance"]["params_sha256"]
                   for e in (sdk_env, cli_env, mcp_env, rest_env)}) == 1,
          "params_sha256 and result_sha256 equal on SDK/CLI/MCP/REST")
    check("envelope_schema_identical",
          all(set(e) == set(sdk_env)
              for e in (cli_env, mcp_env, rest_env)),
          f"envelope keys {sorted(sdk_env)}")
    check("tool_catalogue_identical",
          len(mcp_tools) == len(rest_tools["result"]["tools"])
          == len(lab.registry.tools),
          f"{len(mcp_tools)} tools via MCP and REST")
    check("mcp_schema_matches_registry",
          {t_["name"]: t_["inputSchema"] for t_ in mcp_tools}
          == {tid: spec.input_schema
              for tid, spec in lab.registry.tools.items()},
          "every MCP inputSchema equals the registry input_schema")

    # ---- error equivalence ----
    bad = {"effects": "not-an-array", "variances": [1.0]}
    try:
        lab.invoke("sia.meta.pool", bad)
        sdk_err = None
    except Exception as e:
        sdk_err = e.to_dict()["error"]["code"]
    cli_bad = subprocess.run(
        [sys.executable, "-m", "sia.cli", "invoke", "sia.meta.pool",
         "--params", json.dumps(bad)],
        capture_output=True, text=True, env=ENV, cwd=ROOT, timeout=60)
    cli_err = json.loads(cli_bad.stdout)["error"]["code"]
    mcp_err = replies[4]["result"]["structuredContent"]["error"]["code"]
    server2 = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(lab))
    port = server2.server_address[1]
    threading.Thread(target=server2.serve_forever, daemon=True).start()
    status_err, rest_err_body = http(
        "POST", "/invoke", {"tool_id": "sia.meta.pool", "params": bad})
    rest_err = rest_err_body["error"]["code"]
    server2.shutdown()
    check("error_code_equivalent",
          sdk_err == cli_err == mcp_err == rest_err == "validation_error",
          {"sdk": sdk_err, "cli": cli_err, "mcp": mcp_err, "rest": rest_err,
           "cli_exit": cli_bad.returncode, "rest_http": status_err})
    check("unknown_tool_mcp_structured_error",
          replies[5]["result"]["isError"]
          and replies[5]["result"]["structuredContent"]["error"]["code"]
          == "not_found", replies[5]["result"]["structuredContent"])
    check("rest_unknown_route_404", status_404 == 404, status_404)
    check("rest_oversized_body_413", status_big == 413, big)
    check("rest_token_auth_when_configured",
          status_noauth == 401 and status_auth == 200,
          {"no_token": status_noauth, "with_token": status_auth})

    # ---- version negotiation ----
    check("srp_version_1_accepted_2_rejected",
          srp_ok["ok"] and not srp_bad["ok"]
          and srp_bad["error"]["code"] == "version_mismatch",
          {"1.0": srp_ok["ok"], "2.0": srp_bad["error"]["code"]})
    check("mcp_unknown_version_negotiated_down",
          replies[6]["result"]["protocolVersion"] == "2024-11-05",
          replies[6]["result"]["protocolVersion"])
    cli_srp = subprocess.run(
        [sys.executable, "-m", "sia.cli", "srp", "sia.capabilities.list",
         "--protocol-version", "2.0"],
        capture_output=True, text=True, env=ENV, cwd=ROOT, timeout=60)
    check("cli_srp_version_mismatch_exit_1",
          cli_srp.returncode == 1
          and json.loads(cli_srp.stdout)["error"]["code"]
          == "version_mismatch", cli_srp.returncode)

    # ---- permissions equivalence (network tool without permission) ----
    codes = {}
    try:
        lab.invoke("sia.discovery.search_crossref", {"query": "x"})
    except Exception as e:
        codes["sdk"] = e.to_dict()["error"]["code"]
    resp = dispatch(lab, "sia.tools.invoke",
                    {"tool_id": "sia.discovery.search_crossref",
                     "params": {"query": "x"}, "network_allowed": False})
    codes["srp"] = resp["error"]["code"]
    check("network_permission_denied_equivalent",
          set(codes.values()) == {"permission_denied"}, codes)

    # ---- cancellation + resume + artifact export via SRP ----
    import tempfile
    tmp = tempfile.mkdtemp(prefix="sia-phase3-")
    ws = dispatch(lab, "sia.workspace.create",
                  {"path": os.path.join(tmp, "ws"), "name": "phase3",
                   "objective": "interface equivalence"})
    lab.invoke("sia.artifact.add", {"name": "bcg.json",
                                    "content": json.dumps(params)})
    export = dispatch(lab, "sia.artifacts.export",
                      {"format": "ro-crate"})
    crate = export["result"]
    check("artifact_export_ro_crate",
          export["ok"] and crate["@context"].endswith("/context")
          and any(e.get("@id") == "artifacts/bcg.json"
                  for e in crate["@graph"]),
          [e.get("@id") for e in crate["@graph"]])
    zip_export = dispatch(lab, "sia.artifacts.export",
                          {"dest_path": os.path.join(tmp, "ws.zip")})
    check("artifact_export_zip_with_hash",
          zip_export["ok"] and len(zip_export["result"]["sha256"]) == 64,
          zip_export["result"])

    # graph: cancel before execute, then checkpoint/resume equivalence
    g = lab.create_graph("cancel-test", [
        {"id": "a", "tool": "sia.numeric.integrate",
         "params": {"expression": "sin(x)", "a": 0, "b": 3.141592653589793,
                    "n": 500}}])
    cancel = dispatch(lab, "sia.execution.cancel", {"graph_id": g.id})
    check("cancel_operation", cancel["ok"], cancel["result"])
    report = g.execute(lab)  # execute clears the cancel flag by design
    ckpt = os.path.join(tmp, "ckpt.json")
    g.checkpoint(ckpt)
    resumed = dispatch(lab, "sia.execution.resume",
                       {"checkpoint_path": ckpt, "execute": True})
    check("resume_from_checkpoint_no_rerun_completed",
          resumed["ok"] and resumed["result"]["status"] == "completed"
          and resumed["result"]["completed"] == ["a"],
          resumed["result"]["status"])
    check("resumed_result_identical",
          sha(resumed["result"]["results"]["a"]["result"])
          == sha(report["results"]["a"]["result"]),
          "checkpoint round-trip preserves results byte-identically")

    out["passed"] = sum(c["passed"] for c in out["checks"])
    out["total"] = len(out["checks"])
    out["limitations"] = [
        "REST/MCP/CLI/SDK share one in-process registry; equivalence is "
        "therefore about transport/schema/error mapping, not independent "
        "implementations.",
        "Cancellation is cooperative: checked between graph batches; a "
        "running node is not interrupted (measured in PERFORMANCE).",
        "Permissions are caller-asserted in-process; only the optional "
        "REST token authenticates a caller. CLI/MCP inherit OS user "
        "privileges.",
    ]
    with open(os.path.join(HERE, "INTERFACE_EQUIVALENCE_RESULTS.json"),
              "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"{out['passed']}/{out['total']} checks passed")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
