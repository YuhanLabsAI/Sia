"""Phase II Track D publishing/review tests.
Run: PYTHONPATH=src python -m unittest tests.test_phase2_publishing -v"""
import base64
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab  # noqa: E402
from sia.errors import ValidationError  # noqa: E402
from sia.phase2_publishing import latex_escape  # noqa: E402

MS = {
    "title": "Effects of X & Y: 50%_gain #1",
    "authors": [{"name": "Ada Lovelace"}, "Alan Turing"],
    "abstract": "We studied X in a controlled experiment with n = 120 "
                "participants and found accuracy = 0.91 with a 95% CI.",
    "keywords": ["x", "experiment"],
    "sections": [
        {"heading": "Introduction",
         "text": "Prior work [@smith2020] motivates this study."},
        {"heading": "Methods",
         "text": ("We ran a randomized controlled experiment with a control "
                  "group. Inclusion criteria were stated. " * 8) +
                 "Sample size n = 120. Seed 42. Ethics approval obtained. "
                 "Data availability: dataset is available. "
                 "Code is available at github.com/example/x. Version 1.2. "
                 "SHA-256 hashes recorded. Confounders addressed. "
                 "Alternative explanation considered. Generalizability "
                 "discussed. Measurement validity checked."},
        {"heading": "Results",
         "text": "accuracy = 0.91, effect size 0.8, p = 0.003, "
                 "confidence interval [0.85, 0.96]. Power analysis done. "
                 "Missing data handled by imputation. Assumptions checked. "
                 "Bonferroni correction applied."},
        {"heading": "Limitations",
         "text": "Small sample size limits power. Single site limits "
                 "generalizability. Self-report measurement error and "
                 "unmeasured confounding remain possible."},
    ],
    "references": [
        {"key": "smith2020", "type": "article", "authors": ["Smith, J."],
         "title": "On X", "journal": "J. X", "year": 2020,
         "doi": "10.1000/xyz123"},
        {"key": "orphan2021", "type": "article", "authors": ["Doe, J."],
         "title": "Never cited", "journal": "J. Y", "year": 2021,
         "doi": "10.1000/orphan"},
    ],
    "claims": [{"id": "c1", "text": "X improves accuracy",
                "evidence_ids": ["ev1"]},
               {"id": "c2", "text": "Unsupported claim", "evidence_ids": []}],
    "results": {"accuracy": 0.91},
    "tables": [{"caption": "Main results", "label": "tab:main",
                "columns": ["Model", "Accuracy"],
                "rows": [["A|B", 0.91234], ["C", 0.5]], "precision": 2}],
}


class PublishingTestCase(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab()

    def run_tool(self, tid, params=None):
        return self.lab.invoke(tid, params or {})["result"]


class TestExports(PublishingTestCase):
    def test_scaffold(self):
        r = self.run_tool("sia.publishing.manuscript_scaffold",
                          {"title": "T"})
        headings = [s["heading"] for s in r["manuscript"]["sections"]]
        self.assertIn("Methods", headings)
        self.assertIn("Limitations", headings)

    def test_markdown_html_exports(self):
        md = self.run_tool("sia.publishing.export_markdown",
                           {"manuscript": MS})
        self.assertIn("# Effects of X", md["markdown"])
        self.assertIn("[@smith2020]", md["markdown"])
        self.assertIn("A\\|B", md["markdown"])  # pipe escaped in table
        h = self.run_tool("sia.publishing.export_html", {"manuscript": MS})
        self.assertIn("&amp;", h["html"])  # title ampersand escaped
        self.assertIn("<table>", h["html"])

    def test_latex_escaping(self):
        self.assertEqual(latex_escape("50% & a_b #1 $x {y} ~ ^ \\"),
                         r"50\% \& a\_b \#1 \$x \{y\} "
                         r"\textasciitilde{} \textasciicircum{} "
                         r"\textbackslash{}")
        tex = self.run_tool("sia.publishing.export_latex",
                            {"manuscript": MS})["latex"]
        self.assertIn(r"50\%\_gain \#1", tex)
        self.assertIn(r"\cite{smith2020}", tex)
        self.assertIn(r"\begin{thebibliography}", tex)
        self.assertIn(r"\toprule", tex)

    def test_pdf_header_and_structure(self):
        r = self.run_tool("sia.publishing.export_pdf", {"manuscript": MS})
        pdf = base64.b64decode(r["pdf_base64"])
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))
        self.assertIn(b"%%EOF", pdf)
        self.assertIn(b"/Type /Catalog", pdf)
        self.assertIn(b"xref", pdf)
        self.assertEqual(len(pdf), r["bytes"])
        self.assertGreaterEqual(r["pages"], 1)
        # xref offsets must point at object headers
        import re
        for m in re.finditer(rb"^(\d{10}) 00000 n", pdf, re.M):
            off = int(m.group(1))
            self.assertRegex(pdf[off:off + 12], rb"^\d+ 0 obj")

    def test_table_render_all_formats(self):
        r = self.run_tool("sia.publishing.table_render",
                          {"table": MS["tables"][0]})
        self.assertIn("0.91", r["markdown"])
        self.assertIn(r"\caption{Main results}", r["latex"])
        self.assertIn("<td>0.50</td>", r["html"])
        with self.assertRaises(ValidationError):
            self.run_tool("sia.publishing.table_render",
                          {"columns": ["a", "b"], "rows": [[1]]})

    def test_figure_embed_from_chart_data(self):
        r = self.run_tool("sia.publishing.figure_embed",
                          {"xs": [0, 1, 2], "ys": [0, 1, 4],
                           "caption": "Growth & decay"})
        self.assertIn("<svg", r["html"])
        self.assertIn(r"Growth \& decay", r["latex"])
        self.assertIn("convert", r["latex_note"])


class TestBibtex(PublishingTestCase):
    def test_round_trip(self):
        gen = self.run_tool("sia.publishing.bibtex_generate",
                            {"references": MS["references"]})
        self.assertIn("@article{smith2020,", gen["bibtex"])
        parsed = self.run_tool("sia.publishing.bibtex_parse",
                               {"bibtex": gen["bibtex"]})
        self.assertEqual(parsed["keys"], ["smith2020", "orphan2021"])
        first = parsed["entries"][0]
        self.assertEqual(first["title"], "On X")
        self.assertEqual(first["doi"], "10.1000/xyz123")
        self.assertEqual(first["authors"], ["Smith, J."])
        regen = self.run_tool("sia.publishing.bibtex_generate",
                              {"references": parsed["entries"]})
        reparsed = self.run_tool("sia.publishing.bibtex_parse",
                                 {"bibtex": regen["bibtex"]})
        self.assertEqual(reparsed["keys"], parsed["keys"])

    def test_bibliography_manage_flags_problems(self):
        refs = MS["references"] + [
            {"key": "smith2020", "type": "article", "title": "Dup key"},
            {"key": "nodoi", "type": "misc", "title": "No identifier"}]
        r = self.run_tool("sia.publishing.bibliography_manage",
                          {"references": refs, "deduplicate": True})
        issues = " ".join(i["issue"] for i in r["issues"])
        self.assertIn("duplicate key", issues)
        self.assertIn("no DOI or URL", issues)
        self.assertEqual(len(r["deduplicated_references"]), 3)


class TestAudits(PublishingTestCase):
    def test_citation_audit_catches_orphan_and_unresolved(self):
        r = self.run_tool("sia.publishing.citation_audit",
                          {"manuscript": MS})
        self.assertEqual(r["orphan_references"], ["orphan2021"])
        self.assertEqual(r["unresolved_citations"], [])
        self.assertFalse(r["clean"])
        ms2 = dict(MS, sections=[{"heading": "Intro",
                                  "text": "See [@ghost2099]."}])
        r2 = self.run_tool("sia.publishing.citation_audit",
                           {"manuscript": ms2})
        self.assertEqual(r2["unresolved_citations"], ["ghost2099"])

    def test_claim_evidence_audit(self):
        r = self.run_tool("sia.publishing.claim_evidence_audit",
                          {"manuscript": MS, "evidence_ids": ["ev1"]})
        self.assertEqual(r["claims_checked"], 2)
        self.assertEqual(r["issue_count"], 1)
        self.assertEqual(r["issues"][0]["claim_id"], "c2")

    def test_consistency_check_mismatch(self):
        ok = self.run_tool("sia.publishing.consistency_check",
                           {"manuscript": MS})
        self.assertTrue(ok["consistent"], ok)
        bad = dict(MS, sections=[{"heading": "Results",
                                  "text": "accuracy = 0.75 overall"}])
        r = self.run_tool("sia.publishing.consistency_check",
                          {"manuscript": bad})
        self.assertFalse(r["consistent"])
        self.assertEqual(r["mismatches"][0]["text_value"], 0.75)
        self.assertEqual(r["mismatches"][0]["results_value"], 0.91)

    def test_reproducibility_appendix(self):
        r = self.run_tool("sia.publishing.reproducibility_appendix",
                          {"seeds": {"main": 42},
                           "artifacts": [{"name": "data.csv",
                                          "content": "a,b\n1,2"},
                                         {"name": "model.bin"}],
                           "commands": ["python run.py --seed 42"]})
        self.assertIn("## Reproducibility Appendix", r["appendix_markdown"])
        self.assertEqual(r["missing_hashes"], ["model.bin"])
        self.assertEqual(len(r["record"]["record_sha256"]), 64)


class TestReview(PublishingTestCase):
    def test_review_checks_labelled_not_peer_review(self):
        for tid in ("sia.review.methodological", "sia.review.statistical",
                    "sia.review.experimental_validity",
                    "sia.review.reproducibility",
                    "sia.review.reporting_guideline"):
            r = self.run_tool(tid, {"manuscript": MS,
                                    "study": {"human_subjects": True,
                                              "funding": "grant",
                                              "conflicts_of_interest": "none",
                                              "author_contributions": "all"}})
            self.assertFalse(r["is_expert_peer_review"], tid)
            self.assertIn("NOT expert peer review", r["disclaimer"])
            self.assertGreater(r["score"], 0.5, (tid, r["failed"]))

    def test_review_report_no_editorial_decision(self):
        r = self.run_tool("sia.review.report", {"manuscript": MS})
        self.assertIsNone(r["editorial_decision"])
        self.assertIn("rule-based", r["report_markdown"])
        self.assertIn("orphan2021", r["report_markdown"])

    def test_limitation_assessment(self):
        r = self.run_tool("sia.review.limitation_assessment",
                          {"manuscript": MS})
        self.assertIn("sample_size_power", r["categories_covered"])
        self.assertIn("missing_data_attrition",
                      r["categories_not_mentioned"])

    def test_revision_diff_and_response_scaffold(self):
        old = {"sections": [{"heading": "Intro", "text": "old text here"}]}
        new = {"sections": [{"heading": "Intro", "text": "new text here"},
                            {"heading": "Methods", "text": "added"}]}
        r = self.run_tool("sia.review.revision_diff",
                          {"old": old, "new": new})
        self.assertEqual(r["sections_added"], ["Methods"])
        self.assertEqual(r["sections_changed"], ["Intro"])
        self.assertIn("+## Methods", r["unified_diff"])
        s = self.run_tool("sia.review.response_scaffold",
                          {"comments": [{"reviewer": "R1",
                                         "text": "Clarify n."},
                                        "Add limitations."]})
        self.assertEqual(s["pending"], 2)
        self.assertIn("Clarify n.", s["scaffold_markdown"])


if __name__ == "__main__":
    unittest.main()
