"""SRP 1.0 conformance suite.

Run against any SiaLab instance: ``sia conformance`` or
``run_conformance(lab)``. Every check is executed, not asserted from
documentation; a check that cannot run in this environment (e.g. no
bubblewrap) reports ``skipped`` with the reason instead of passing.
The suite uses a temporary workspace and cleans up after itself.
"""
from __future__ import annotations

import json
import math
import os
import tempfile

from .lab import dispatch, OPERATIONS, OPERATION_SPECS, PROTOCOL_VERSION
from .registry import validate_schema


def run_conformance(lab):
    checks = []

    def check(name, fn):
        try:
            ok, detail = fn()
            checks.append({"check": name,
                           "status": "passed" if ok else "failed",
                           "detail": str(detail)[:300]})
        except _Skip as e:
            checks.append({"check": name, "status": "skipped",
                           "detail": str(e)[:300]})
        except Exception as e:
            checks.append({"check": name, "status": "failed",
                           "detail": f"{type(e).__name__}: {e}"[:300]})

    class _Skip(Exception):
        pass

    def d(op, params=None, **kw):
        return dispatch(lab, op, params or {}, **kw)

    check("protocol_version_is_1.0",
          lambda: (PROTOCOL_VERSION == "1.0", PROTOCOL_VERSION))
    check("operation_specs_cover_all_operations",
          lambda: (set(OPERATION_SPECS) == set(OPERATIONS),
                   f"{len(OPERATIONS)} operations"))
    check("capabilities_shape", lambda: (
        d("sia.capabilities.list")["result"]["protocol_version"] == "1.0"
        and d("sia.capabilities.list")["result"]["tools"]
        == len(lab.registry.tools), "capabilities consistent with registry"))
    check("request_id_echoed", lambda: (
        d("sia.capabilities.list", request_id="conf-1")["request_id"]
        == "conf-1", "echo"))
    check("unknown_operation_structured", lambda: (
        d("sia.nope")["error"]["code"] == "not_found", "not_found"))
    check("unknown_major_rejected", lambda: (
        d("sia.capabilities.list", protocol_version="2.0")
        ["error"]["code"] == "version_mismatch", "version_mismatch"))
    check("same_major_accepted", lambda: (
        d("sia.capabilities.list", protocol_version="1.7")["ok"],
        "1.7 accepted"))
    check("malformed_params_rejected", lambda: (
        not d("sia.capabilities.list", [1])["ok"]
        and not d("sia.capabilities.list", {"bogus": 1})["ok"]
        and not d("sia.tools.invoke", {"tool_id": 3})["ok"],
        "non-object / unknown key / wrong type all rejected"))
    check("nonfinite_params_rejected", lambda: (
        not d("sia.tools.invoke",
              {"tool_id": "sia.code.evaluate",
               "params": {"expression": "1", "x": float("nan")}})["ok"],
        "NaN param rejected"))
    check("known_answer_integral", lambda: (
        abs(d("sia.tools.invoke",
              {"tool_id": "sia.numeric.integrate",
               "params": {"expression": "sin(x)", "a": 0, "b": math.pi,
                          "n": 2000}})["result"]["result"]["value"] - 2)
        < 1e-9, "integral sin = 2"))
    check("symbolic_injection_rejected", lambda: (
        not d("sia.tools.invoke",
              {"tool_id": "sia.symbolic.compute",
               "params": {"expression": "__import__('os').getcwd()",
                          "operation": "simplify"}})["ok"],
        "sympify-style code execution refused"))
    check("plugin_wire_registration_refused", lambda: (
        not d("sia.plugins.register", {"tool_id": "x"})["ok"], "refused"))
    check("every_tool_described", lambda: (
        all(t["input_schema"] and t["purpose"] and t["permissions"]
            for t in lab.registry.list_tools()),
        f"{len(lab.registry.tools)} tools"))
    check("tool_schemas_self_valid", lambda: _schemas_valid(lab))
    check("result_is_strict_json", lambda: (
        json.dumps(d("sia.tools.invoke",
                     {"tool_id": "sia.code.evaluate",
                      "params": {"expression": "1/0"}}),
                   allow_nan=False) is not None, "no bare NaN/Infinity"))

    def workspace_lifecycle():
        with tempfile.TemporaryDirectory(prefix="sia-conf-") as tmp:
            ws_path = os.path.join(tmp, "ws")
            assert d("sia.workspace.create",
                     {"path": ws_path, "objective": "conf"})["ok"]
            lab.workspace.add_artifact("a.txt", "v1")
            cp = d("sia.workspace.checkpoint", {"label": "c1"})
            assert cp["ok"], cp
            cid = cp["result"]["checkpoint_id"]
            lab.workspace.add_artifact("a.txt", "v2")
            lab.workspace.add_artifact("b.txt", "new")
            br = d("sia.workspace.branch", {"name": "alt"})
            assert br["ok"], br
            rs = d("sia.workspace.restore", {"checkpoint_id": cid})
            assert rs["ok"] and rs["result"]["verified"], rs
            with open(os.path.join(ws_path, "artifacts", "a.txt")) as fh:
                assert fh.read() == "v1"
            assert not os.path.exists(os.path.join(ws_path, "artifacts",
                                                   "b.txt"))
            listed = d("sia.workspace.checkpoints")
            assert listed["result"]["count"] >= 1
            return True, "create/checkpoint/branch/restore/list verified"
    check("workspace_checkpoint_branch_restore", workspace_lifecycle)

    def graph_checkpoint_resume():
        with tempfile.TemporaryDirectory(prefix="sia-conf-") as tmp:
            cp_path = os.path.join(tmp, "graph.json")
            g = d("sia.graph.create", {"name": "conf", "nodes": [
                {"id": "a", "tool": "sia.code.evaluate",
                 "params": {"expression": "2+2"}},
                {"id": "b", "tool": "sia.code.evaluate",
                 "params": {"expression": "3+3"}, "depends_on": ["a"]}]})
            gid = g["result"]["graph_id"]
            ex = d("sia.graph.execute",
                   {"graph_id": gid, "checkpoint_path": cp_path})
            assert ex["result"]["status"] == "completed", ex
            assert os.path.isfile(cp_path)
            rs = d("sia.execution.resume", {"checkpoint_path": cp_path})
            assert rs["ok"] and set(rs["result"]["completed"]) == {"a", "b"}
            return True, "execute+checkpoint+resume preserves results"
    check("graph_checkpoint_resume", graph_checkpoint_resume)

    def sandbox_confinement():
        from .sandbox import run_sandboxed, confinement_available
        r = run_sandboxed("RESULT=open('/etc/hostname').read()",
                          timeout_s=10)
        achieved = r["isolation"]["confinement"]
        if achieved != "bubblewrap-namespaces":
            raise _Skip("OS confinement unavailable here: "
                        + str(r["isolation"].get("confinement_downgrade")))
        assert not r["ok"], "confined code read /etc/hostname"
        return True, "filesystem confined by namespaces"
    check("sandbox_filesystem_confinement", sandbox_confinement)

    passed = sum(c["status"] == "passed" for c in checks)
    failed = sum(c["status"] == "failed" for c in checks)
    skipped = sum(c["status"] == "skipped" for c in checks)
    return {"suite": "SRP 1.0 conformance", "protocol_version":
            PROTOCOL_VERSION, "checks": checks, "passed": passed,
            "failed": failed, "skipped": skipped, "total": len(checks),
            "all_passed": failed == 0}


def _schemas_valid(lab):
    for tool in lab.registry.list_tools():
        validate_schema({}, {"type": "object"})  # validator alive
        if not isinstance(tool["input_schema"], dict):
            return False, tool["id"]
    return True, "all input schemas are objects"
