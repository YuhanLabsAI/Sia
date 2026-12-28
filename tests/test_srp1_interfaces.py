"""SRP 1.0: interface equivalence, workspace long-horizon, security
probes, schema drift. Run: PYTHONPATH=src python -m unittest
tests.test_srp1_interfaces -v"""
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

from sia import SiaLab, dispatch, OPERATIONS  # noqa: E402
from sia.conformance import run_conformance  # noqa: E402
from sia.errors import SiaError  # noqa: E402
from sia.mcp import handle_message  # noqa: E402
from sia.sandbox import run_sandboxed  # noqa: E402
from sia.workspace import Workspace  # noqa: E402

TOOL = "sia.numeric.integrate"
PARAMS = {"expression": "sin(x)", "a": 0, "b": math.pi, "n": 2000}


def _result_hash(envelope):
    return hashlib.sha256(json.dumps(
        envelope["result"], sort_keys=True).encode()).hexdigest()


class TestEquivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = SiaLab(root=ROOT)

    def test_sdk_cli_mcp_rest_srp_same_result(self):
        sdk = self.lab.invoke(TOOL, PARAMS)
        # CLI subprocess
        env = {**os.environ, "PYTHONPATH": os.path.join(ROOT, "src")}
        out = subprocess.run(
            [sys.executable, "-m", "sia.cli", "invoke", TOOL,
             "--params", json.dumps(PARAMS)],
            capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        cli = json.loads(out.stdout)
        # MCP in-process
        mcp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": TOOL, "arguments": PARAMS}})
        mcp_env = mcp["result"]["structuredContent"]
        # MCP via SRP dispatch tool
        mcp_srp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "sia.srp.dispatch", "arguments": {
                "operation": "sia.tools.invoke",
                "params": {"tool_id": TOOL, "params": PARAMS}}}})
        mcp_srp_env = mcp_srp["result"]["structuredContent"]["result"]
        # REST + SRP-over-REST
        from sia.api import make_handler, _BoundedServer
        server = _BoundedServer(("127.0.0.1", 0), make_handler(self.lab))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            def post(path, body):
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}{path}",
                    data=json.dumps(body).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    return json.loads(r.read())
            rest = post("/invoke", {"tool_id": TOOL, "params": PARAMS})
            rest_srp = post("/srp", {"operation": "sia.tools.invoke",
                                     "params": {"tool_id": TOOL,
                                                "params": PARAMS},
                                     "request_id": "eq-1"})
            self.assertEqual(rest_srp["request_id"], "eq-1")
        finally:
            server.shutdown(); server.server_close()
        hashes = {_result_hash(e) for e in
                  (sdk, cli, mcp_env, mcp_srp_env,
                   rest["result"], rest_srp["result"])}
        self.assertEqual(len(hashes), 1, hashes)
        prov = {(e["provenance"]["params_sha256"],
                 e["provenance"]["result_sha256"])
                for e in (sdk, cli, mcp_env, rest["result"])}
        self.assertEqual(len(prov), 1)

    def test_error_equivalence(self):
        bad = {"expression": "sin(", "a": 0, "b": 1}
        with self.assertRaises(SiaError) as cm:
            self.lab.invoke(TOOL, bad)
        sdk_code = cm.exception.code
        srp = dispatch(self.lab, "sia.tools.invoke",
                       {"tool_id": TOOL, "params": bad})
        self.assertEqual(srp["error"]["code"], sdk_code)
        mcp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": TOOL, "arguments": bad}})
        self.assertTrue(mcp["result"]["isError"])
        self.assertEqual(
            mcp["result"]["structuredContent"]["error"]["code"], sdk_code)

    def test_mcp_malformed_never_crashes(self):
        for msg in ([1], "x", 42, {"method": "tools/call", "id": 1,
                                   "params": {"name": TOOL,
                                              "arguments": [1]}},
                    {"method": "tools/call", "id": 2,
                     "params": {"name": TOOL,
                                "arguments": {"_sia_options": "x"}}}):
            resp = handle_message(self.lab, msg)
            self.assertIn("error", json.dumps(resp))

    def test_conformance_suite_passes(self):
        report = run_conformance(SiaLab(root=ROOT))
        self.assertEqual(report["failed"], 0, report)
        self.assertGreaterEqual(report["passed"], 15)

    def test_schema_files_match_live_registry(self):
        with open(os.path.join(ROOT, "schemas",
                               "srp-request.schema.json")) as fh:
            req = json.load(fh)
        self.assertEqual(
            set(req["properties"]["operation"]["enum"]), set(OPERATIONS))
        with open(os.path.join(ROOT, "schemas", "openapi.json")) as fh:
            api = json.load(fh)
        self.assertEqual(api["info"]["version"], "1.0.1")
        self.assertEqual(
            set(api["components"]["schemas"]["InvokeRequest"]
                ["properties"]["tool_id"]["enum"]),
            set(self.lab.registry.tools))
        with open(os.path.join(ROOT, "schemas",
                               "tool-registry.json")) as fh:
            snap = json.load(fh)
        self.assertEqual(snap["counts"]["srp_operations"],
                         len(OPERATIONS))
        self.assertEqual(snap["version"], "1.0.1")


class TestWorkspaceLongHorizon(unittest.TestCase):
    def test_checkpoint_restore_branch_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace.create(os.path.join(tmp, "ws"), "t",
                                  objective="o")
            ws.add_artifact("a.txt", "v1")
            ws.decisions.append("d1"); ws.save()
            cp = ws.checkpoint("c1")
            ws.add_artifact("a.txt", "v2")
            ws.add_artifact("b.txt", "new")
            ws.decisions.append("d2"); ws.save()
            br = ws.branch("alt")
            fork = Workspace.open(br["path"])
            self.assertEqual(fork.branch_name, "alt")
            self.assertEqual(fork.parent_workspace_id, ws.id)
            self.assertNotEqual(fork.id, ws.id)
            ws.restore(cp["checkpoint_id"])
            self.assertEqual(sorted(ws.artifacts), ["a.txt"])
            self.assertEqual(ws.decisions, ["d1"])
            with open(os.path.join(tmp, "ws", "artifacts", "a.txt")) as fh:
                self.assertEqual(fh.read(), "v1")
            activities = [r["activity"] for r in ws.provenance]
            self.assertIn("workspace.restore", activities)
            # tampered checkpoint refused
            manifest = os.path.join(
                tmp, "ws", "checkpoints", cp["checkpoint_id"],
                "artifacts", "a.txt")
            with open(manifest, "w") as fh:
                fh.write("evil")
            with self.assertRaises(SiaError):
                ws.restore(cp["checkpoint_id"])

    def test_import_rejects_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            evil = os.path.join(tmp, "evil.zip")
            with zipfile.ZipFile(evil, "w") as zf:
                zf.writestr("sia-workspace.json", "{}")
                zf.writestr("sia-workspace.json", "{}")
            dest = os.path.join(tmp, "dest")
            with self.assertRaises(SiaError):
                Workspace.import_zip(evil, dest)
            self.assertFalse(os.path.exists(dest))

    def test_symlink_artifact_write_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace.create(os.path.join(tmp, "ws"), "t")
            target = os.path.join(tmp, "outside.txt")
            with open(target, "w") as fh:
                fh.write("keep")
            os.symlink(target, os.path.join(tmp, "ws", "artifacts",
                                            "link.txt"))
            with self.assertRaises(SiaError):
                ws.add_artifact("link.txt", "overwrite")
            with open(target) as fh:
                self.assertEqual(fh.read(), "keep")


class TestSecurityProbes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = SiaLab(root=ROOT)

    def test_symbolic_code_execution_blocked(self):
        for expr in ("__import__('os').getcwd()", "x.__class__",
                     "(1).__class__.__base__.__subclasses__()",
                     "open('/etc/passwd').read()"):
            with self.assertRaises(SiaError, msg=expr):
                self.lab.invoke("sia.symbolic.compute",
                                {"expression": expr,
                                 "operation": "simplify"})

    def test_sandbox_confinement_reported_honestly(self):
        r = run_sandboxed("RESULT=open('/etc/hostname').read()",
                          timeout_s=10)
        if r["isolation"]["confinement"] == "bubblewrap-namespaces":
            self.assertFalse(r["ok"])
        else:  # fallback must be explicit, never silent
            self.assertIn("confinement_downgrade", r["isolation"])
            self.assertIn("NOT confined", r["isolation"]["filesystem"])

    def test_sandbox_required_refuses_without_confinement(self):
        r = run_sandboxed("RESULT=1", confinement="required",
                          timeout_s=10)
        self.assertEqual(r["isolation"]["confinement"],
                         "bubblewrap-namespaces")

    def test_ssrf_guard(self):
        from sia.research import _validate_fetch_url
        from sia.errors import ExecutionError
        for url in ("http://api.openalex.org/works",
                    "https://169.254.169.254/latest/meta-data",
                    "https://localhost/admin",
                    "https://api.openalex.org@evil.example/"):
            with self.assertRaises(ExecutionError, msg=url):
                _validate_fetch_url(url)
        _validate_fetch_url("https://api.openalex.org/works?search=x")

    def test_rest_nonloopback_requires_token(self):
        from sia.api import serve
        old = os.environ.pop("SIA_REST_TOKEN", None)
        try:
            with self.assertRaises(ValueError):
                serve(self.lab, host="0.0.0.0", port=0)
        finally:
            if old:
                os.environ["SIA_REST_TOKEN"] = old


if __name__ == "__main__":
    unittest.main()
