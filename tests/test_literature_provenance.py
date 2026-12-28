"""Sia 1.0 literature + provenance tests (mocked network; live evidence
is recorded separately in LITERATURE_PROVENANCE_1_0_REPORT.md)."""
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab  # noqa: E402
from sia import research  # noqa: E402
from sia.errors import ExecutionError, ValidationError  # noqa: E402
from sia.provenance import (build_claim_evidence_graph, export_prov,  # noqa: E402
                            export_ro_crate, verify_prov,
                            verify_ro_crate)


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


PUBMED_XML = b"""<?xml version="1.0"?>
<PubmedArticleSet><PubmedArticle>
<MedlineCitation><PMID>12345</PMID><Article>
<ArticleTitle>Effects of caf\xc3\xa9 on sleep</ArticleTitle>
<Abstract><AbstractText Label="BACKGROUND">We studied it.</AbstractText>
<AbstractText Label="RESULTS">It worked.</AbstractText></Abstract>
<AuthorList><Author><ForeName>Jane</ForeName><LastName>Doe</LastName>
</Author></AuthorList>
<Journal><Title>Journal of Sleep</Title><JournalIssue><PubDate>
<Year>2021</Year></PubDate></JournalIssue></Journal>
<ELocationID EIdType="doi">10.1000/XYZ.1</ELocationID>
<PublicationTypeList><PublicationType>Journal Article</PublicationType>
<PublicationType>Retracted Publication</PublicationType>
</PublicationTypeList></Article>
<MeshHeadingList><MeshHeading><DescriptorName>Sleep</DescriptorName>
</MeshHeading></MeshHeadingList>
<CommentsCorrectionsList><CommentsCorrections RefType="RetractionIn">
<PMID>99999</PMID></CommentsCorrections></CommentsCorrectionsList>
</MedlineCitation>
<PubmedData><ArticleIdList>
<ArticleId IdType="pubmed">12345</ArticleId>
<ArticleId IdType="pmc">PMC123</ArticleId>
<ArticleId IdType="doi">10.1000/xyz.1</ArticleId>
</ArticleIdList></PubmedData></PubmedArticle></PubmedArticleSet>"""


def router(routes):
    """routes: list of (url_substring, payload-or-callable)."""
    def fake(req, timeout=None):
        for needle, payload in routes:
            if needle in req.full_url:
                return payload(req) if callable(payload) \
                    else FakeResponse(payload)
        raise AssertionError(f"unexpected URL {req.full_url}")
    return fake


class TestNewAdapters(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab(network_allowed=True)
        self.tmp = tempfile.mkdtemp(prefix="sia-lit-")

    def test_network_disabled_refuses(self):
        lab = SiaLab(network_allowed=False)
        for tool, params in (
                ("sia.discovery.search_pubmed", {"query": "x"}),
                ("sia.discovery.search_europepmc", {"query": "x"}),
                ("sia.discovery.unpaywall_lookup",
                 {"doi": "10.1/x", "email": "a@b.c"}),
                ("sia.discovery.search_all", {"query": "x"}),
                ("sia.retrieval.retraction_check_doi", {"doi": "10.1/x"})):
            with self.assertRaises(Exception, msg=tool):
                lab.invoke(tool, params)

    def test_pubmed_parse_and_retraction(self):
        fake = router([
            ("esearch.fcgi", {"esearchresult": {"count": "7",
                                           "idlist": ["12345"]}}),
            ("efetch.fcgi", lambda req: FakeResponse(PUBMED_XML))])
        with mock.patch.object(research._OPENER, "open", fake):
            out = self.lab.invoke("sia.discovery.search_pubmed",
                                  {"query": "cafe sleep"})["result"]
        self.assertEqual(out["total_reported"], 7)
        work = out["works"][0]
        self.assertEqual(work["pmid"], "12345")
        self.assertEqual(work["pmcid"], "PMC123")
        self.assertEqual(work["doi"], "10.1000/xyz.1")
        self.assertEqual(work["year"], 2021)
        self.assertIn("BACKGROUND: We studied it.", work["abstract"])
        self.assertTrue(work["is_retracted"])
        self.assertEqual(work["mesh_terms"], ["Sleep"])
        self.assertEqual(out["provenance"]["source"], "PubMed")

    def test_europepmc_parse_and_cursor(self):
        payload = {"hitCount": 42, "nextCursorMark": "CURSOR2",
                   "resultList": {"result": [{
                       "id": "12345", "source": "MED", "pmid": "12345",
                       "pmcid": "PMC123", "doi": "10.1000/XYZ.1",
                       "title": "Effects of cafe on sleep",
                       "abstractText": "Abstract.",
                       "authorList": {"author": [{"fullName": "Doe J"}]},
                       "pubYear": "2021", "citedByCount": 5,
                       "isOpenAccess": "Y", "inEPMC": "Y",
                       "journalInfo": {"journal": {"title": "J Sleep"}},
                       "pubTypeList": {"pubType": ["Journal Article"]},
                       "fullTextUrlList": {"fullTextUrl": [{
                           "url": "https://example.org/full",
                           "availability": "Open access",
                           "documentStyle": "html"}]}}]}}
        with mock.patch.object(research._OPENER, "open",
                               router([("europepmc", payload)])):
            out = self.lab.invoke("sia.discovery.search_europepmc",
                                  {"query": "cafe"})["result"]
        work = out["works"][0]
        self.assertEqual((work["pmid"], work["doi"], work["year"]),
                         ("12345", "10.1000/xyz.1", 2021))
        self.assertTrue(work["is_open_access"])
        self.assertEqual(out["next_cursor_mark"], "CURSOR2")

    def test_unpaywall_requires_email_and_handles_404(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SIA_CONTACT_EMAIL", None)
            os.environ.pop("SIA_UNPAYWALL_EMAIL", None)
            with self.assertRaises(ValidationError):
                self.lab.invoke("sia.discovery.unpaywall_lookup",
                                {"doi": "10.1000/xyz.1"})

        def not_found(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 404, "nf", {},
                                         None)
        with mock.patch.object(research._OPENER, "open",
                               not_found):
            out = self.lab.invoke(
                "sia.discovery.unpaywall_lookup",
                {"doi": "10.1000/xyz.1", "email": "a@b.c"})["result"]
        self.assertFalse(out["found"])

        payload = {"is_oa": True, "oa_status": "gold",
                   "best_oa_location": {
                       "url": "https://example.org/paper",
                       "url_for_pdf": "https://example.org/paper.pdf",
                       "host_type": "publisher", "license": "cc-by",
                       "version": "publishedVersion", "is_best": True},
                   "oa_locations": [], "title": "T", "year": 2021,
                   "journal_name": "J", "publisher": "P",
                   "is_paratext": False, "z_authors": [{"family": "Doe"}]}
        seen = {}

        def fake(req, timeout=None):
            seen["url"] = req.full_url
            return FakeResponse(payload)
        with mock.patch.object(research._OPENER, "open", fake):
            out = self.lab.invoke(
                "sia.discovery.unpaywall_lookup",
                {"doi": "10.1000/XYZ.1", "email": "a@b.c",
                 "cache_dir": self.tmp})["result"]
        self.assertTrue(out["is_oa"])
        self.assertEqual(out["best_oa_location"]["license"], "cc-by")
        # email must not land in cache filenames/records
        for name in os.listdir(self.tmp):
            self.assertNotIn("a@b.c", name)
            with open(os.path.join(self.tmp, name)) as fh:
                self.assertNotIn("a%40b.c", fh.read())

    def test_search_all_partial_429_and_dedup(self):
        crossref = {"message": {"total-results": 1, "items": [{
            "DOI": "10.1000/xyz.1", "title": ["Effects of cafe on sleep"],
            "issued": {"date-parts": [[2021]]},
            "type": "journal-article", "author": []}]}}
        europe = {"hitCount": 1, "resultList": {"result": [{
            "id": "12345", "source": "MED", "pmid": "12345",
            "doi": "10.1000/XYZ.1", "title": "Effects of café on sleep",
            "abstractText": "Abstract.", "pubYear": "2021"}]}}

        def rate_limited(req, timeout=None):
            raise urllib.error.HTTPError(
                req.full_url, 429, "slow down",
                {"Retry-After": "3600"}, None)
        fake = router([("api.crossref.org", crossref),
                       ("europepmc", europe),
                       ("semanticscholar", rate_limited)])
        with mock.patch.object(research._OPENER, "open", fake):
            out = self.lab.invoke(
                "sia.discovery.search_all",
                {"query": "cafe sleep",
                 "sources": ["crossref", "europepmc",
                             "semantic_scholar"]})["result"]
        self.assertEqual(out["per_source"]["semantic_scholar"]
                         ["error_code"], "rate_limited")
        self.assertEqual(out["per_source"]["crossref"]["status"], "ok")
        self.assertEqual(out["count"], 1)  # same DOI deduplicated
        kept = out["works"][0]
        self.assertEqual(kept["pmid"], "12345")      # merged identity
        self.assertEqual(kept["abstract"], "Abstract.")  # merged field
        self.assertTrue(kept["merged_from"])

    def test_retraction_check_doi_aggregates(self):
        crossref = {"message": {"title": ["T"], "type": "journal-article",
                                "issued": {"date-parts": [[2020]]},
                                "author": [], "update-to": [
                                    {"type": "retraction",
                                     "DOI": "10.1/notice"}]}}
        europe = {"hitCount": 1, "resultList": {"result": [{
            "id": "1", "source": "MED", "doi": "10.1000/xyz.1",
            "title": "T",
            "pubTypeList": {"pubType": ["Retracted Publication"]}}]}}
        fake = router([("api.crossref.org", crossref),
                       ("europepmc", europe)])
        with mock.patch.object(research._OPENER, "open", fake):
            out = self.lab.invoke(
                "sia.retrieval.retraction_check_doi",
                {"doi": "10.1000/xyz.1"})["result"]
        self.assertEqual(out["status"], "retracted")
        self.assertEqual(set(out["sources_checked"]),
                         {"Crossref", "Europe PMC"})

    def test_arxiv_retry_after_429(self):
        atom = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"
 xmlns:arxiv="http://arxiv.org/schemas/atom"
 xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
<opensearch:totalResults>1</opensearch:totalResults>
<entry><id>http://arxiv.org/abs/1706.03762v5</id>
<title>Attention Is All You Need</title><summary>S.</summary>
<published>2017-06-12T00:00:00Z</published>
<updated>2017-12-06T00:00:00Z</updated>
<author><name>Ashish Vaswani</name></author>
<category term="cs.CL"/>
<link title="pdf" href="https://arxiv.org/pdf/1706.03762"/>
</entry></feed>"""
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    req.full_url, 429, "slow", {"Retry-After": "0"}, None)
            return FakeResponse(atom)
        research._arxiv_last_call[0] = 0.0
        with mock.patch.object(research._OPENER, "open", fake):
            out = self.lab.invoke("sia.discovery.search_arxiv",
                                  {"query": "attention"})["result"]
        self.assertEqual(calls["n"], 2)
        self.assertEqual(out["works"][0]["arxiv_id"], "1706.03762")
        self.assertEqual(out["works"][0]["pdf_url"],
                         "https://arxiv.org/pdf/1706.03762")
        self.assertEqual(len(out["provenance"]["attempts"]), 2)

    def test_cache_tamper_is_a_miss(self):
        payload = {"message": {"total-results": 0, "items": []}}
        calls = {"n": 0}

        def fake(req, timeout=None):
            calls["n"] += 1
            return FakeResponse(payload)
        params = {"query": "x", "cache_dir": self.tmp}
        with mock.patch.object(research._OPENER, "open", fake):
            self.lab.invoke("sia.discovery.search_crossref", params)
            for name in os.listdir(self.tmp):
                path = os.path.join(self.tmp, name)
                with open(path) as fh:
                    rec = json.load(fh)
                rec["body"] = '{"message": {"total-results": 999, "items": []}}'
                with open(path, "w") as fh:
                    json.dump(rec, fh)
            out = self.lab.invoke("sia.discovery.search_crossref",
                                  params)["result"]
        self.assertEqual(calls["n"], 2)  # tampered cache not replayed
        self.assertEqual(out["total_reported"], 0)


class TestDedupAndRetractionOffline(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab()

    def test_dedup_pmid_unicode_and_retraction_preserved(self):
        out = self.lab.invoke("sia.literature.dedup", {"sources": [
            {"id": "a", "title": "Effects of café on sleep",
             "source": "Crossref"},
            {"id": "b", "title": "Effects of cafe on sleep",
             "pmid": "12345", "is_retracted": True, "source": "PubMed"},
            {"id": "c", "title": "Unrelated", "pmid": "12345",
             "source": "Europe PMC"},
        ]})["result"]
        self.assertEqual(out["kept_count"], 1)
        kept = out["kept"][0]
        self.assertEqual(kept["pmid"], "12345")
        self.assertTrue(kept["is_retracted"])
        self.assertEqual(len(kept["merged_from"]), 2)

    def test_retraction_check_new_signals(self):
        out = self.lab.invoke("sia.retrieval.retraction_check",
                              {"records": [
                                  {"id": "1", "publication_types":
                                   ["Retracted Publication"]},
                                  {"id": "2", "comments_corrections": [
                                      {"ref_type": "RetractionIn",
                                       "pmid": "9"}]},
                                  {"id": "3", "retraction_status":
                                   "corrected"},
                                  {"id": "4", "title": "Clean"}]})["result"]
        statuses = {r["id"]: r["status"] for r in out["records"]}
        self.assertEqual(statuses, {"1": "retracted", "2": "retracted",
                                    "3": "corrected",
                                    "4": "no_signal_found"})


GRAPH_PARAMS = {
    "claims": [
        {"id": "c1", "text": "X improves Y",
         "classification": "reported_finding"},
        {"id": "c2", "text": "Z is proven",
         "classification": "verified_fact"},
        {"id": "c3", "text": "W holds", "supports_claim_ids": ["c4"]},
        {"id": "c4", "text": "V holds", "supports_claim_ids": ["c3"]}],
    "evidence": [
        {"id": "e1", "claim_id": "c1", "stance": "supports",
         "source_id": "s1", "locator": "Table 2",
         "description": "RCT table"},
        {"id": "e2", "claim_id": "c1", "stance": "contradicts",
         "source_id": "s2", "description": "null replication"},
        {"id": "e3", "claim_id": "ghost", "stance": "supports"}],
    "sources": [
        {"id": "s1", "doi": "10.1/a", "title": "Paper A"},
        {"id": "s2", "doi": "10.1/b", "title": "Paper B",
         "is_retracted": True}],
}


class TestClaimEvidenceGraph(unittest.TestCase):
    def test_audit_findings(self):
        out = build_claim_evidence_graph(GRAPH_PARAMS)
        codes = {f["code"] for f in out["findings"]}
        self.assertTrue({"unsupported_claim", "contradictory_evidence",
                         "orphan_evidence", "evidence_without_locator",
                         "classification_exceeds_evidence",
                         "claim_support_cycle"} <= codes)
        self.assertFalse(out["healthy"])
        # retracted source contradicts (not supports) -> no such error
        self.assertNotIn("retracted_source_supporting", codes)
        self.assertEqual(len(out["graph_sha256"]), 64)

    def test_retracted_support_is_error(self):
        params = json.loads(json.dumps(GRAPH_PARAMS))
        params["evidence"][1]["stance"] = "supports"
        out = build_claim_evidence_graph(params)
        self.assertIn("retracted_source_supporting",
                      {f["code"] for f in out["findings"]})

    def test_healthy_graph(self):
        out = build_claim_evidence_graph({
            "claims": [{"id": "c1", "text": "X",
                        "classification": "reported_finding"}],
            "evidence": [{"id": "e1", "claim_id": "c1",
                          "stance": "supports", "source_id": "s1",
                          "locator": "p. 3"}],
            "sources": [{"id": "s1", "doi": "10.1/a"}]})
        self.assertTrue(out["healthy"])
        self.assertEqual(out["error_count"], 0)


class TestProvRoCrate(unittest.TestCase):
    def setUp(self):
        self.params = {**GRAPH_PARAMS,
                       "artifacts": [{"name": "data.csv",
                                      "content": "a,b\n1,2\n"}],
                       "activities": [{"id": "run1",
                                       "type": "sia:ToolInvoke",
                                       "started_at": "2026-12-28T00:00:00Z",
                                       "generated": ["data.csv"]}]}

    def test_prov_export_verify_and_tamper(self):
        doc = export_prov(self.params)["document"]
        ok = verify_prov(doc, {"data.csv": "a,b\n1,2\n"})
        self.assertTrue(ok["valid"], ok["findings"])
        bad = verify_prov(doc, {"data.csv": "tampered"})
        self.assertFalse(bad["valid"])
        self.assertIn("hash_mismatch",
                      {f["code"] for f in bad["findings"]})
        doc["wasDerivedFrom"]["sia:deriv/x"] = {
            "prov:generatedEntity": "sia:claim/nope",
            "prov:usedEntity": "sia:evidence/e1"}
        dangling = verify_prov(doc)
        self.assertIn("dangling_reference",
                      {f["code"] for f in dangling["findings"]})

    def test_ro_crate_export_verify_and_tamper(self):
        doc = export_ro_crate(self.params)["document"]
        ok = verify_ro_crate(doc, {"data.csv": "a,b\n1,2\n"})
        self.assertTrue(ok["valid"], ok["findings"])
        ids = {e["@id"] for e in doc["@graph"]}
        self.assertTrue({"./", "ro-crate-metadata.json", "data.csv",
                         "#claim-c1", "#source-s1",
                         "#evidence-e1"} <= ids)
        bad = verify_ro_crate(doc, {"data.csv": "tampered!"})
        self.assertFalse(bad["valid"])
        doc["@graph"] = [e for e in doc["@graph"]
                         if e["@id"] != "data.csv"]
        broken = verify_ro_crate(doc)
        self.assertIn("dangling_has_part",
                      {f["code"] for f in broken["findings"]})

    def test_tools_registered_and_round_trip(self):
        lab = SiaLab()
        for tool in ("sia.discovery.search_pubmed",
                     "sia.discovery.search_europepmc",
                     "sia.discovery.unpaywall_lookup",
                     "sia.discovery.search_all",
                     "sia.retrieval.retraction_check_doi",
                     "sia.evidence.claim_graph",
                     "sia.provenance.export", "sia.provenance.verify"):
            self.assertIn(tool, lab.registry.tools)
        exported = lab.invoke("sia.provenance.export",
                              {"format": "ro-crate", **self.params}
                              )["result"]
        verified = lab.invoke(
            "sia.provenance.verify",
            {"document": exported["document"],
             "artifact_contents": {"data.csv": "a,b\n1,2\n"}})["result"]
        self.assertTrue(verified["valid"], verified["findings"])

    def test_workspace_export_includes_claim_graph(self):
        lab = SiaLab()
        with tempfile.TemporaryDirectory() as tmp:
            lab.create_workspace(os.path.join(tmp, "ws"),
                                 objective="test")
            lab.invoke("sia.fact.add_claim",
                       {"id": "c1", "text": "X works",
                        "classification": "reported_finding",
                        "source_ids": ["s1"]})
            lab.invoke("sia.evidence.add",
                       {"id": "e1", "claim_id": "c1",
                        "stance": "supports", "description": "table",
                        "source_id": "s1", "locator": "Table 2"})
            lab.invoke("sia.artifact.add",
                       {"name": "data.csv", "content": "a,b\n1,2\n"})
            prov = lab.workspace.prov_json()
            crate = lab.workspace.ro_crate()
        self.assertIn("sia:claim/c1", prov["entity"])
        self.assertTrue(prov["wasGeneratedBy"])
        self.assertTrue(verify_prov(
            prov, {"data.csv": "a,b\n1,2\n"})["valid"])
        self.assertTrue(verify_ro_crate(
            crate, {"data.csv": "a,b\n1,2\n"})["valid"])


if __name__ == "__main__":
    unittest.main()
