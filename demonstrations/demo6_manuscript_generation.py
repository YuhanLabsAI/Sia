#!/usr/bin/env python3
"""Demo 6: manuscript generation from verified artifacts — Markdown,
LaTeX and PDF via Sia publishing tools, with citation/claim audits.
Numbers come from BENCHMARK_RESULTS.json (measured), never typed by hand
into claims without an evidence link."""
import base64
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (ROOT, artifact_dir, fmt, invoke, make_lab, sha256_file,
                     write_json, write_report, write_text)

DEMO = "demo6_manuscript_generation"


def main():
    lab = make_lab()
    bench_path = os.path.join(ROOT, "BENCHMARK_RESULTS.json")
    bench = json.load(open(bench_path, encoding="utf-8"))
    phase2 = bench["phase2"]
    summary = bench["summary"]
    bench_sha = sha256_file(bench_path)

    def val(task):
        return phase2[task]["value"]

    claims = [
        {"text": f"Phase II benchmark suite: {summary['phase2_passed']}/"
                 f"{summary['phase2_tasks']} tasks passed their pre-stated "
                 "tolerances.",
         "evidence_ids": ["benchmark-results"]},
        {"text": f"Meta-analysis fixed-effect estimate matched the "
                 f"hand-computed reference with abs error "
                 f"{fmt(phase2['phase2-meta-analysis-reference']['abs_error_vs_reference'])}.",
         "evidence_ids": ["benchmark-results"]},
        {"text": f"Power at d=0.5, n=64/group measured "
                 f"{fmt(val('phase2-power-analysis-reference'))} vs "
                 "reference 0.8015.",
         "evidence_ids": ["benchmark-results"]},
        {"text": f"Sobol worst-index abs error on Ishigami was "
                 f"{fmt(val('phase2-sobol-ishigami'))} at base_samples=4096.",
         "evidence_ids": ["benchmark-results"]},
    ]
    rows = [[task, fmt(e["value"]), fmt(e["reference"]),
             fmt(e["abs_error_vs_reference"]),
             "pass" if e["passed"] else "FAIL"]
            for task, e in sorted(phase2.items())]
    table, _ = invoke(lab, "sia.publishing.table_render", {
        "columns": ["task", "value", "reference", "abs error", "verdict"],
        "rows": rows, "caption": "Phase II benchmark results (measured)",
        "label": "tab:phase2", "format": "markdown", "precision": 6})
    table_text = table.get("markdown") or table.get("rendered") or str(table)

    manuscript = {
        "title": "Validating an Agent-Operated Scientific Toolkit "
                 "Against Known References",
        "authors": ["Sia Research Lab demonstration (host-agent authored)"],
        "abstract": "We report measured validation of Phase II Sia tools "
                    "against hand-computed, analytical and known-effect "
                    "references. All numbers are taken from the measured "
                    "benchmark artifact; no result is asserted without an "
                    "evidence link.",
        "keywords": ["validation", "benchmarks", "meta-analysis",
                     "sensitivity analysis"],
        "sections": [
            {"heading": "Introduction",
             "text": "Agent-operated toolkits must prove their instruments "
                     "against known answers before their outputs can be "
                     "trusted. Random-effects pooling follows "
                     "[@dersimonian1986]; Sobol indices follow the "
                     "variance-decomposition framework of "
                     "[@saltelli2010] applied to the Ishigami function "
                     "[@ishigami1990]."},
            {"heading": "Methods",
             "text": "Each benchmark task states its reference and "
                     "tolerance before measurement, uses fixed seeds, and "
                     "records failures as failures. Synthetic fixtures "
                     "are labeled synthetic."},
            {"heading": "Results",
             "text": " ".join(c["text"] for c in claims) + "\n\n" + table_text},
            {"heading": "Limitations",
             "text": "Validation covers the tested fixtures and tolerances "
                     "only; it does not establish correctness on arbitrary "
                     "real-world data, nor any host-agent behavioral "
                     "improvement (see HOST_AGENT_EVALUATION_REPORT.md)."},
        ],
        "references": [
            {"key": "dersimonian1986",
             "authors": ["DerSimonian, R.", "Laird, N."],
             "title": "Meta-analysis in clinical trials",
             "journal": "Controlled Clinical Trials", "year": 1986},
            {"key": "saltelli2010",
             "authors": ["Saltelli, A.", "Annoni, P.", "Azzini, I.",
                         "Campolongo, F.", "Ratto, M.", "Tarantola, S."],
             "title": "Variance based sensitivity analysis of model "
                      "output. Design and estimator for the total "
                      "sensitivity index",
             "journal": "Computer Physics Communications", "year": 2010},
            {"key": "ishigami1990",
             "authors": ["Ishigami, T.", "Homma, T."],
             "title": "An importance quantification technique in "
                      "uncertainty analysis for computer models",
             "journal": "Proceedings of ISUMA '90", "year": 1990},
        ],
        "claims": claims,
    }

    md, _ = invoke(lab, "sia.publishing.export_markdown",
                   {"manuscript": manuscript})
    tex, _ = invoke(lab, "sia.publishing.export_latex",
                    {"manuscript": manuscript})
    pdf, _ = invoke(lab, "sia.publishing.export_pdf",
                    {"manuscript": manuscript, "filename": "manuscript.pdf"})
    bib, _ = invoke(lab, "sia.publishing.bibtex_generate",
                    {"manuscript": manuscript})
    cit, _ = invoke(lab, "sia.publishing.citation_audit",
                    {"manuscript": manuscript})
    claim_audit, _ = invoke(lab, "sia.publishing.claim_evidence_audit",
                            {"manuscript": manuscript,
                             "evidence_ids": ["benchmark-results"]})
    appendix, _ = invoke(lab, "sia.publishing.reproducibility_appendix", {
        "seeds": bench["environment"].get("seeds", {}),
        "parameters": {"repeats": bench["repeats"]},
        "commands": ["python3 benchmarks/run_benchmarks.py --repeats 5",
                     "python3 demonstrations/demo6_manuscript_generation.py"],
        "artifacts": [{"path": "BENCHMARK_RESULTS.json",
                       "sha256": bench_sha}],
        "data_sources": ["synthetic fixtures defined in "
                         "benchmarks/run_benchmarks.py"]})

    md_path = write_text(DEMO, "manuscript.md", md["markdown"])
    tex_path = write_text(DEMO, "manuscript.tex", tex["latex"])
    bib_text = bib.get("bibtex") or bib.get("text") or str(bib)
    bib_path = write_text(DEMO, "references.bib", bib_text)
    pdf_bytes = base64.b64decode(pdf["pdf_base64"])
    pdf_path = os.path.join(artifact_dir(DEMO), "manuscript.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)
    appendix_text = (appendix.get("markdown") or appendix.get("text")
                     or json.dumps(appendix, indent=2, default=str))
    app_path = write_text(DEMO, "reproducibility_appendix.md", appendix_text)

    checks = {
        "citation_audit_clean": bool(cit["clean"]),
        "claim_audit_clean": bool(claim_audit["clean"]),
        "pdf_magic_bytes": pdf_bytes[:4] == b"%PDF",
        "markdown_sha256_matches": md["sha256"] == hashlib.sha256(
            md["markdown"].encode()).hexdigest(),
        "latex_sha256_matches": tex["sha256"] == hashlib.sha256(
            tex["latex"].encode()).hexdigest(),
        "benchmark_sha256_recorded": len(bench_sha) == 64,
    }
    artifact = write_json(DEMO, "results.json",
                          {"checks": checks, "citation_audit": cit,
                           "claim_audit": claim_audit,
                           "benchmark_results_sha256": bench_sha,
                           "files": {"markdown": md_path, "latex": tex_path,
                                     "pdf": pdf_path, "bibtex": bib_path,
                                     "appendix": app_path},
                           "pdf_bytes": len(pdf_bytes)})
    write_report(DEMO, "Demo 6 — Manuscript generation from verified "
                       "artifacts", {
        "Question": "Can a manuscript be generated whose every numeric "
                    "claim traces to a measured artifact, in Markdown, "
                    "LaTeX and PDF, with citation and claim audits clean?",
        "Hypothesis": "Yes for linkage/format correctness: audits pass, "
                      "hashes match, PDF is a real PDF. This does not "
                      "validate scientific interpretation.",
        "Method": "`sia.publishing.table_render`, `export_markdown`, "
                  "`export_latex`, `export_pdf`, `bibtex_generate`, "
                  "`citation_audit`, `claim_evidence_audit`, "
                  "`reproducibility_appendix`.",
        "Data": f"`BENCHMARK_RESULTS.json` (sha256 {bench_sha[:16]}...), "
                "measured by benchmarks/run_benchmarks.py. References are "
                "standard methodological sources, cited without DOIs "
                "rather than with unverified ones.",
        "Design": "Claims are constructed programmatically from the "
                  "benchmark artifact and each carries evidence_id "
                  "'benchmark-results'; audits run before export is "
                  "accepted.",
        "Baseline": "Hand-typed manuscript numbers (the failure mode this "
                    "demo replaces): no traceability, silent drift from "
                    "measured results.",
        "Artifacts": f"- `{md_path}`\n- `{tex_path}`\n- `{pdf_path}` "
                     f"({len(pdf_bytes)} bytes)\n- `{bib_path}`\n"
                     f"- `{app_path}`\n- `{artifact}`",
        "Evaluation": "\n".join(f"- {k}: {v}" for k, v in checks.items()) +
                      f"\n- Citation audit: cited {cit['cited_keys']}, "
                      f"unresolved {cit['unresolved_citations']}, "
                      f"orphans {cit['orphan_references']}.\n"
                      f"- Claim audit: {claim_audit['claims_checked']} "
                      f"claims, {claim_audit['issue_count']} issues.",
        "Analysis": "Format/linkage layer is verified end-to-end. Whether "
                    "the cited works support each sentence, and whether "
                    "the interpretation is sound, remains host-agent "
                    "judgment — the audits explicitly do not check that.",
        "Limitations": "PDF is a simple generated document, not a "
                       "typeset journal article; LaTeX needs a standard "
                       "LaTeX install to compile (not bundled).",
        "Reproducibility": "- Re-run benchmarks first, then this demo; "
                           "benchmark sha256 recorded in artifact.",
    }, lab, "python3 demonstrations/demo6_manuscript_generation.py")
    print("checks:", checks)


if __name__ == "__main__":
    main()
