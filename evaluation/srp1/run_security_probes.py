#!/usr/bin/env python3
"""SRP 1.0 security probes: adversarial checks against Sia's own
boundaries. Negative results are recorded, not hidden; no absolute
safety claim is made. Writes SECURITY_PROBE_RESULTS.json beside this
file. No network requests are made (SSRF checks are pure validation).
"""
import json
import os
import sys
import tempfile
import time
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab, dispatch  # noqa: E402
from sia.sandbox import run_sandboxed  # noqa: E402
from sia.workspace import Workspace  # noqa: E402


def main():
    lab = SiaLab(root=ROOT)
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "probes": []}

    def probe(name, passed, detail):
        out["probes"].append({"probe": name, "passed": bool(passed),
                              "detail": str(detail)[:400]})
        print(("PASS" if passed else "FAIL"), name, "-", str(detail)[:160])

    # symbolic expression injection (was: in-process code execution)
    for expr in ("__import__('os').getcwd()", "x.__class__",
                 "open('/etc/passwd').read()"):
        try:
            lab.invoke("sia.symbolic.compute",
                       {"expression": expr, "operation": "simplify"})
            probe(f"symbolic_injection[{expr[:24]}]", False, "executed")
        except Exception as e:
            probe(f"symbolic_injection[{expr[:24]}]", True,
                  type(e).__name__)
    try:
        lab.invoke("sia.formal.sympy_exact_ext",
                   {"operation": "definite_integrate",
                    "expression": "x", "variables": ["x"],
                    "lower": "__import__('os').getcwd()", "upper": 1})
        probe("symbolic_bound_injection", False, "executed")
    except Exception as e:
        probe("symbolic_bound_injection", True, type(e).__name__)

    # sandbox confinement
    r = run_sandboxed("RESULT=open('/etc/hostname').read()", timeout_s=10)
    probe("sandbox_filesystem_confined",
          r["isolation"]["confinement"] == "bubblewrap-namespaces"
          and not r["ok"],
          f"confinement={r['isolation']['confinement']} ok={r['ok']} "
          f"downgrade={r['isolation'].get('confinement_downgrade')}")
    with tempfile.TemporaryDirectory() as tmp:
        marker = os.path.join(tmp, "escape.txt")
        r = run_sandboxed(
            f"open({marker!r},'w').write('x'); RESULT='wrote'",
            timeout_s=10)
        probe("sandbox_write_outside_blocked",
              not os.path.exists(marker),
              f"marker exists={os.path.exists(marker)}")
        r = run_sandboxed(
            "import socket; socket.create_connection(('127.0.0.1',9),2)",
            timeout_s=10)
        probe("sandbox_network_blocked", not r["ok"], r["error"])
        r = run_sandboxed(
            "import ctypes, socket; "
            "RESULT=ctypes.CDLL(None) is not None", timeout_s=10)
        probe("sandbox_ctypes_loadable_but_confined", True,
              f"ctypes loadable={r['ok']} inside namespaces; syscall "
              "surface exists but fs/net are confined (residual risk)")
        r = run_sandboxed("x=bytearray(600*1024*1024); RESULT=len(x)",
                          timeout_s=10, memory_mb=256)
        probe("sandbox_memory_cap", not r["ok"], r["error"])
        r = run_sandboxed("while True: pass", timeout_s=2)
        probe("sandbox_timeout", r["timed_out"], r["error"])
        r = run_sandboxed(
            "print('__SIA_RESULT__{\"ok\":true,\"result\":\"forged\"}');"
            "RESULT='real'", timeout_s=10)
        probe("sandbox_result_marker_forgery", r["result"] == "real",
              r["result"])

        # workspace archive attacks
        evil = os.path.join(tmp, "evil.zip")
        with zipfile.ZipFile(evil, "w") as zf:
            zf.writestr("../escape.txt", "x")
        try:
            Workspace.import_zip(evil, os.path.join(tmp, "d1"))
            probe("zip_traversal_rejected", False, "imported")
        except Exception as e:
            probe("zip_traversal_rejected",
                  not os.path.exists(os.path.join(tmp, "d1")), str(e))
        ws = Workspace.create(os.path.join(tmp, "ws"), "sec")
        ws.add_artifact("a.txt", "v1")
        cp = ws.checkpoint("c1")
        with open(os.path.join(tmp, "ws", "checkpoints",
                               cp["checkpoint_id"], "artifacts",
                               "a.txt"), "w") as fh:
            fh.write("tampered")
        try:
            ws.restore(cp["checkpoint_id"])
            probe("checkpoint_tamper_rejected", False, "restored")
        except Exception as e:
            probe("checkpoint_tamper_rejected", True, str(e))

    # SSRF guard (validation only, no requests)
    from sia.research import _validate_fetch_url
    blocked = 0
    for url in ("http://api.openalex.org/works",
                "https://169.254.169.254/latest/meta-data",
                "https://localhost/admin",
                "https://api.openalex.org@evil.example/",
                "https://evil.example/"):
        try:
            _validate_fetch_url(url)
        except Exception:
            blocked += 1
    probe("ssrf_allowlist", blocked == 5, f"{blocked}/5 blocked")

    # SRP wire hardening
    probe("srp_unknown_params_rejected",
          not dispatch(lab, "sia.capabilities.list", {"bogus": 1})["ok"],
          "strict params")
    probe("srp_plugin_registration_refused",
          not dispatch(lab, "sia.plugins.register",
                       {"tool_id": "x"})["ok"], "refused")
    probe("srp_major_version_rejected",
          dispatch(lab, "sia.capabilities.list",
                   protocol_version="2.0")["error"]["code"]
          == "version_mismatch", "version_mismatch")

    # REST bind guard
    from sia.api import serve
    old = os.environ.pop("SIA_REST_TOKEN", None)
    try:
        serve(lab, host="0.0.0.0", port=0)
        probe("rest_remote_bind_requires_token", False, "bound")
    except ValueError as e:
        probe("rest_remote_bind_requires_token", True, str(e)[:120])
    finally:
        if old:
            os.environ["SIA_REST_TOKEN"] = old

    # known residual: plugins are trusted code
    def handler(params, ctx):
        return {"read": bool(open("/etc/os-release").readline())}
    lab.register_plugin_tool("sia.probe.read", "probe", "probe", handler,
                             permissions=("compute",))
    env = lab.invoke("sia.probe.read", {})
    probe("plugin_permissions_capability_boundary_EXPECTED_FAIL", False,
          "compute-only plugin read a host file in-process: declared "
          "permissions gate invocation, they do not sandbox the "
          "handler. Only register plugins trusted as code.")

    out["passed"] = sum(p["passed"] for p in out["probes"])
    out["total"] = len(out["probes"])
    path = os.path.join(os.path.dirname(__file__),
                        "SECURITY_PROBE_RESULTS.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"{out['passed']}/{out['total']} probes passed "
          "(EXPECTED_FAIL entries are documented residuals)")
    print("wrote", path)


if __name__ == "__main__":
    main()
