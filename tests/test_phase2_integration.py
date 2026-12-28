"""Phase II release-integration tests (0.2.0).

Registry counts must agree across SDK / CLI / MCP / REST-OpenAPI / schema
snapshot; package version must agree across pyproject, SDK and schemas;
SRP 1.0: 29 operations / protocol_version 1.0
(Phase II added tools, not operations); a Phase II tool must work through
SRP dispatch and the CLI; the OpenAlex adapter must support the polite
pool (mailto) and Retry-After/backoff on HTTP 429 (mocked opener, no
network). Run: PYTHONPATH=src python -m unittest tests.test_phase2_integration
"""
import io
import json
import os
import re
import sys
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = os.path.join(os.path.dirname(__file__), "..")

from sia import SiaLab, dispatch, OPERATIONS, PROTOCOL_VERSION, __version__  # noqa: E402
from sia.cli import main as cli_main  # noqa: E402
from sia.errors import ExecutionError  # noqa: E402
from sia.mcp import handle_message  # noqa: E402
from sia import research  # noqa: E402


def _load(*parts):
    with open(os.path.join(ROOT, *parts)) as fh:
        return json.load(fh)


class TestCountsConsistent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = SiaLab()
        cls.caps = cls.lab.capabilities()

    def test_registry_counts(self):
        self.assertEqual(self.caps["engines"], 50)
        self.assertEqual(self.caps["tools"], 210)
        self.assertEqual(len(self.lab.registry.list_engines()), 50)
        self.assertEqual(len(self.lab.registry.list_tools()), 210)
        for engine in self.lab.registry.list_engines():
            self.assertTrue(engine["tools"], engine["id"])

    def test_cli_counts(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli_main(["capabilities"]), 0)
        caps = json.loads(buf.getvalue())
        self.assertEqual((caps["engines"], caps["tools"]), (50, 210))
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli_main(["engines"]), 0)
        self.assertEqual(len(json.loads(buf.getvalue())["engines"]), 50)
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli_main(["hardware"]), 0)
        self.assertIn("cpu", json.dumps(json.loads(buf.getvalue())).lower())

    def test_cli_invoke_phase2_tool(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["invoke", "sia.meta.pool", "--params",
                           json.dumps({"effects": [0.2, 0.3],
                                       "variances": [0.01, 0.02]})])
        self.assertEqual(rc, 0)
        env = json.loads(buf.getvalue())
        self.assertAlmostEqual(
            env["result"]["fixed_effect"]["estimate"], 0.2333333, places=6)

    def test_mcp_tools_list_count(self):
        resp = handle_message(self.lab, {"jsonrpc": "2.0", "id": 1,
                                         "method": "tools/list"})
        tools = resp["result"]["tools"]
        # registry tools + sia.srp.dispatch (full SRP reach over MCP)
        self.assertEqual(len(tools), len(self.lab.registry.tools) + 1)
        self.assertIn("sia.srp.dispatch", {t["name"] for t in tools})
        self.assertEqual({t["name"] for t in tools},
                         set(self.lab.registry.tools) | {"sia.srp.dispatch"})
        init = handle_message(self.lab, {"jsonrpc": "2.0", "id": 2,
                                         "method": "initialize",
                                         "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["version"], __version__)

    def test_schema_snapshot_counts(self):
        snap = _load("schemas", "tool-registry.json")
        self.assertEqual(len(snap["engines"]), self.caps["engines"])
        self.assertEqual(len(snap["tools"]), self.caps["tools"])
        self.assertEqual({t["id"] for t in snap["tools"]},
                         set(self.lab.registry.tools))
        self.assertEqual(snap["counts"]["srp_operations"], 29)

    def test_openapi_includes_all_tools(self):
        oa = _load("schemas", "openapi.json")
        enum = (oa["components"]["schemas"]["InvokeRequest"]
                ["properties"]["tool_id"]["enum"])
        self.assertEqual(set(enum), set(self.lab.registry.tools))
        self.assertEqual(oa["info"]["x-sia-counts"]["tools"], 210)


class TestVersionConsistency(unittest.TestCase):
    def test_package_version_everywhere(self):
        self.assertEqual(__version__, "1.0.1")
        with open(os.path.join(ROOT, "pyproject.toml")) as fh:
            pyproject = fh.read()
        m = re.search(r'^version = "([^"]+)"', pyproject, re.M)
        self.assertEqual(m.group(1), __version__)
        self.assertIn("50 engines, 210", pyproject)
        self.assertEqual(_load("schemas", "tool-registry.json")["version"],
                         __version__)
        self.assertEqual(_load("schemas", "openapi.json")["info"]["version"],
                         __version__)
        with open(os.path.join(ROOT, "README.md")) as fh:
            self.assertIn("version-1.0.1", fh.read())

    def test_no_stale_repo_url_in_owned_sources(self):
        for rel in ("src/sia/lab.py", "src/sia/cli.py", "src/sia/protocol.py",
                    "src/sia/__init__.py", "schemas/openapi.json"):
            with open(os.path.join(ROOT, rel)) as fh:
                self.assertNotIn("yusufhanyy/sia", fh.read(), rel)

    def test_srp_wire_version_unchanged(self):
        self.assertEqual(PROTOCOL_VERSION, "1.0")
        self.assertEqual(len(OPERATIONS), 29)
        sr = _load("schemas", "srp-request.schema.json")
        self.assertEqual(set(sr["properties"]["operation"]["enum"]),
                         set(OPERATIONS))


class TestSrpStillWorks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = SiaLab()

    def test_all_29_operations_dispatchable(self):
        # Every operation must be reachable; ones needing state may return
        # a structured error, but never "unknown operation".
        for op in sorted(OPERATIONS):
            resp = dispatch(self.lab, op, {}, protocol_version="1.0")
            self.assertEqual(resp["protocol_version"], "1.0", op)
            if not resp["ok"]:
                self.assertNotIn("unknown SRP operation",
                                 resp["error"]["message"], op)

    def test_phase2_tool_via_srp_dispatch(self):
        resp = dispatch(self.lab, "sia.tools.invoke", {
            "tool_id": "sia.retrieval.rate_limit_policy",
            "params": {"status": 429, "attempt": 0, "retry_after": 7}})
        self.assertTrue(resp["ok"], resp)
        result = resp["result"]["result"]
        self.assertTrue(result["retry"])
        self.assertEqual(result["wait_s"], 7.0)

    def test_unknown_major_protocol_rejected(self):
        resp = dispatch(self.lab, "sia.capabilities.list", {},
                        protocol_version="2.0")
        self.assertFalse(resp["ok"])


class _FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _http_error(code, retry_after=None):
    headers = {"Retry-After": str(retry_after)} if retry_after else {}
    return urllib.error.HTTPError("https://api.openalex.org/works", code,
                                  "err", headers, None)


class TestOpenAlexPolitePoolAndRetry(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab(network_allowed=True)
        self.payload = {"results": [{
            "id": "https://openalex.org/W1", "doi": "10.1/x",
            "display_name": "T", "publication_year": 2026,
            "cited_by_count": 1, "authorships": []}]}

    def test_mailto_param_in_url_and_polite_pool_flag(self):
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen["url"] = req.full_url
            return _FakeResponse(self.payload)

        with mock.patch.object(research, "_urlopen",
                               fake_urlopen):
            out = self.lab.invoke(
                "sia.discovery.search_openalex",
                {"query": "x", "mailto": "lab@example.org"})["result"]
        self.assertIn("mailto=lab%40example.org", seen["url"])
        self.assertTrue(out["polite_pool"])
        self.assertEqual(out["count"], 1)

    def test_no_mailto_no_invented_identity(self):
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen["url"] = req.full_url
            return _FakeResponse(self.payload)

        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(research, "_urlopen",
                                  fake_urlopen):
            out = self.lab.invoke("sia.discovery.search_openalex",
                                  {"query": "x"})["result"]
        self.assertNotIn("mailto", seen["url"])
        self.assertFalse(out["polite_pool"])

    def test_429_retry_after_then_success(self):
        calls = {"n": 0}
        sleeps = []

        def fake_urlopen(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise _http_error(429, retry_after=2)
            return _FakeResponse(self.payload)

        with mock.patch.object(research, "_urlopen",
                               fake_urlopen), \
                mock.patch.object(research.time, "sleep",
                                  lambda s: sleeps.append(s)):
            out = self.lab.invoke("sia.discovery.search_openalex",
                                  {"query": "x"})["result"]
        self.assertEqual(calls["n"], 2)
        self.assertEqual(sleeps, [2.0])  # Retry-After honoured
        self.assertEqual(out["count"], 1)

    def test_persistent_429_structured_rate_limited(self):
        def fake_urlopen(req, timeout=None):
            raise _http_error(429)

        with mock.patch.object(research, "_urlopen",
                               fake_urlopen), \
                mock.patch.object(research.time, "sleep", lambda s: None):
            with self.assertRaises(ExecutionError) as cm:
                self.lab.invoke("sia.discovery.search_openalex",
                                {"query": "x"})
        self.assertEqual(cm.exception.code, "rate_limited")
        self.assertEqual(cm.exception.details["status"], 429)
        self.assertEqual(len(cm.exception.details["attempts"]), 3)

    def test_long_retry_after_surfaced_not_slept(self):
        def fake_urlopen(req, timeout=None):
            raise _http_error(429, retry_after=3600)

        with mock.patch.object(research, "_urlopen",
                               fake_urlopen):
            with self.assertRaises(ExecutionError) as cm:
                self.lab.invoke("sia.discovery.search_openalex",
                                {"query": "x"})
        self.assertEqual(cm.exception.code, "rate_limited")
        self.assertIn("3600", cm.exception.message)


if __name__ == "__main__":
    unittest.main()
