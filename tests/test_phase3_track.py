"""Phase III track tests: literature adapters (mocked network), LSA,
dedup, interface hardening, sandbox/workspace security fixes."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab, dispatch  # noqa: E402
from sia import research  # noqa: E402
from sia.mcp import handle_message  # noqa: E402
from sia.sandbox import run_sandboxed  # noqa: E402
from sia.workspace import Workspace  # noqa: E402
from sia.errors import ExecutionError, ValidationError  # noqa: E402


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self._body = payload if isinstance(payload, bytes) \
            else json.dumps(payload).encode()
        self.status = status
        self.headers = headers or {}

    def read(self, n=-1):
        return self._body if n is None or n < 0 else self._body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestLiteratureAdapters(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab(network_allowed=True)
        self.tmp = tempfile.mkdtemp(prefix="sia-p3-")

    def test_openalex_api_key_header_not_in_url(self):
        seen = {}
        payload = {"meta": {"count": 1}, "results": [{
            "id": "https://openalex.org/W1", "doi": "10.1/x",
            "display_name": "T", "publication_year": 2026,
            "cited_by_count": 3, "is_retracted": False,
            "referenced_works": ["https://openalex.org/W2"],
            "authorships": []}]}

        def fake(req, timeout=None):
            seen["url"] = req.full_url
            seen["auth"] = req.headers.get("Authorization")
            return FakeResponse(payload)

        with mock.patch.dict(os.environ,
                             {"SIA_OPENALEX_API_KEY": "test-key-123"}), \
                mock.patch.object(research.urllib.request, "urlopen", fake):
            out = self.lab.invoke("sia.discovery.search_openalex",
                                  {"query": "x"})["result"]
        self.assertEqual(seen["auth"], "Bearer test-key-123")
        self.assertNotIn("test-key-123", seen["url"])
        self.assertNotIn("test-key-123", json.dumps(out))
        self.assertEqual(out["auth_mode"], "api_key")
        self.assertEqual(out["works"][0]["referenced_works_count"], 1)
        self.assertEqual(out["total_reported"], 1)

    def test_cache_hit_replays_without_network(self):
        payload = {"message": {"total-results": 1, "items": [{
            "DOI": "10.1/y", "title": ["Cached"], "issued":
            {"date-parts": [[2020]]}, "type": "journal-article",
            "author": [], "update-to": [{"type": "retraction",
                                         "DOI": "10.1/z"}]}]}}
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            return FakeResponse(payload)

        params = {"query": "x", "cache_dir": self.tmp}
        with mock.patch.object(research.urllib.request, "urlopen", fake):
            first = self.lab.invoke("sia.discovery.search_crossref",
                                    params)["result"]
            second = self.lab.invoke("sia.discovery.search_crossref",
                                     params)["result"]
        self.assertEqual(calls["n"], 1)
        self.assertFalse(first["provenance"]["cache_hit"])
        self.assertTrue(second["provenance"]["cache_hit"])
        self.assertEqual(second["works"][0]["update_to"][0]["type"],
                         "retraction")

    def test_response_too_large_refused(self):
        big = FakeResponse(b"x" * (research._MAX_RESPONSE_BYTES + 1))
        with mock.patch.object(research.urllib.request, "urlopen",
                               lambda req, timeout=None: big):
            with self.assertRaises(ExecutionError) as cm:
                self.lab.invoke("sia.discovery.search_crossref",
                                {"query": "x"})
        self.assertEqual(cm.exception.code, "response_too_large")

    def test_verify_doi_404_and_bibliographic_match(self):
        def not_found(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, None)

        with mock.patch.object(research.urllib.request, "urlopen",
                               not_found):
            out = self.lab.invoke(
                "sia.fact.verify_doi",
                {"doi": "10.9999/nope", "resolve": True})["result"]
        self.assertFalse(out["resolved"])

        payload = {"message": {
            "title": ["Efficacy of BCG vaccine in the prevention of "
                      "tuberculosis"],
            "type": "journal-article",
            "issued": {"date-parts": [[1994]]},
            "author": [{"given": "G A", "family": "Colditz"}],
            "container-title": ["JAMA"],
            "update-to": [{"type": "correction", "DOI": "10.1/c"}]}}
        with mock.patch.object(
                research.urllib.request, "urlopen",
                lambda req, timeout=None: FakeResponse(payload)):
            out = self.lab.invoke(
                "sia.fact.verify_doi",
                {"doi": "https://doi.org/10.1001/JAMA.1994.X",
                 "resolve": True,
                 "expected_title": "Efficacy of BCG vaccine in the "
                                   "prevention of tuberculosis",
                 "expected_year": 1994})["result"]
        self.assertTrue(out["resolved"])
        self.assertEqual(out["doi"], "10.1001/jama.1994.x")
        self.assertEqual(out["retraction_status"], "corrected")
        self.assertEqual(out["bibliographic_check"]["verdict"], "match")

    def test_dedup_fuzzy_and_merged_provenance(self):
        sources = [
            {"id": "1", "doi": "10.1000/ABC",
             "title": "Deep learning for protein folding prediction"},
            {"id": "2", "doi": "https://doi.org/10.1000/abc",
             "title": "Deep learning for protein folding prediction"},
            {"id": "3", "title": "Deep learning for protein folding "
                                  "predictions"},
            {"id": "4", "title": "Ocean tides and lunar cycles"},
        ]
        out = self.lab.invoke("sia.literature.dedup",
                              {"sources": sources,
                               "fuzzy_threshold": 0.7})["result"]
        self.assertEqual(out["kept_count"], 2)
        self.assertEqual(len(out["duplicates"]), 2)
        self.assertEqual(len(out["kept"][0]["merged_from"]), 2)
        self.assertNotIn("merged_from", sources[0])  # input not mutated

    def test_lsa_finds_cooccurring_terms(self):
        docs = [{"id": "a", "text": "cat kitten feline pet animal"},
                {"id": "b", "text": "dog puppy canine pet animal"},
                {"id": "c", "text": "cat dog pet animal home"},
                {"id": "d", "text": "quantum photon electron physics"},
                {"id": "e", "text": "photon light quantum energy"},
                {"id": "f", "text": "kitten cat meow pet"}]
        out = self.lab.invoke("sia.retrieval.hybrid_rank",
                              {"documents": docs, "query": "feline",
                               "local_semantic": "lsa", "dimensions": 3,
                               "top_k": 3})["result"]
        self.assertIn("LSA", out["method"])
        self.assertIn(out["ranked"][0]["id"], ("a", "f"))
        self.assertTrue(all(r["semantic_score"] is not None
                            for r in out["ranked"]))


class TestInterfaceHardening(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab(root=".")

    def test_mcp_version_negotiation(self):
        resp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2999-01-01"}})
        self.assertEqual(resp["result"]["protocolVersion"], "2024-11-05")
        resp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 2, "method": "initialize",
            "params": {"protocolVersion": "2025-03-26"}})
        self.assertEqual(resp["result"]["protocolVersion"], "2025-03-26")

    def test_mcp_tools_call_requires_name(self):
        resp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"arguments": {}}})
        self.assertEqual(resp["error"]["code"], -32602)


class TestSecurityFixes(unittest.TestCase):
    def test_sandbox_output_flood_capped(self):
        r = run_sandboxed("print('x'*200_000_000); RESULT='done'",
                          timeout_s=15)
        self.assertLessEqual(len(r["stdout"]), 4000)

    def test_zip_symlink_rejected(self):
        tmp = tempfile.mkdtemp(prefix="sia-p3-")
        evil = os.path.join(tmp, "evil.zip")
        with zipfile.ZipFile(evil, "w") as zf:
            info = zipfile.ZipInfo("link")
            info.external_attr = 0o120777 << 16
            zf.writestr(info, tmp)
            zf.writestr("link/escape.txt", "pwned")
        with self.assertRaises(ValidationError):
            Workspace.import_zip(evil, os.path.join(tmp, "dest"))
        self.assertFalse(os.path.exists(os.path.join(tmp, "escape.txt")))

    def test_export_skips_symlinks(self):
        tmp = tempfile.mkdtemp(prefix="sia-p3-")
        ws = Workspace.create(os.path.join(tmp, "ws"), "t")
        ws.add_artifact("a.txt", "hello")
        os.symlink("/etc/hostname",
                   os.path.join(tmp, "ws", "artifacts", "link.txt"))
        exp = ws.export_zip(os.path.join(tmp, "ws.zip"))
        self.assertEqual(exp["skipped_symlinks"], ["artifacts/link.txt"])
        with zipfile.ZipFile(os.path.join(tmp, "ws.zip")) as zf:
            self.assertNotIn("artifacts/link.txt", zf.namelist())

    def test_secret_scan_no_prefix_leak(self):
        lab = SiaLab()
        r = lab.invoke("sia.security.secret_scan",
                       {"text": "k='sk-1234567890abcdefghij1234567890'"})
        self.assertNotIn("sk-1", json.dumps(r["result"]))


if __name__ == "__main__":
    unittest.main()
