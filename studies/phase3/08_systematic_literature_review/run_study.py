#!/usr/bin/env python3
"""Study 08 — Systematic literature review (PILOT, honestly bounded).

Question: what do methodological studies conclude about tau^2
estimators (DL vs REML), Hartung-Knapp intervals, and prediction
intervals in random-effects meta-analysis?

Corpus: REAL records returned by three web searches executed by the
host agent on 2026-12-28, frozen verbatim (title + URL + query) in
data/search_corpus.json. This is a pilot, NOT a definitive systematic
review: a general web search engine is not a bibliographic database,
screening was by a single agent screener on titles/snippets, and no
full texts were retrieved. Those gaps are labelled BLOCKED below
rather than papered over. Reruns use the frozen corpus (search is not
re-executed), so the package is reproducible.
Rerun: PYTHONPATH=src python3 studies/phase3/08_systematic_literature_review/run_study.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (StudyContext, build_package, report_scaffold,  # noqa: E402
                    svg_bar_chart)

# Frozen search corpus (2026-12-28). Titles/URLs copied from search
# results; year/doi only where the result itself displayed them.
# type: agent's classification from the result source, for screening.
CORPUS = [
    {"title": "REML vs DerSimonian-Laird Tau2: Pick the Right Estimator",
     "url": "https://researchgold.org/blog/reml-vs-dersimonian-laird-tau-squared-estimator",
     "query": "q1_dl_vs_reml", "type": "blog_guide"},
    {"title": "Fixed-effect or random-effects meta-analysis?",
     "url": "https://catobio.com/guides/fixed-effect-or-random-effects-meta-analysis",
     "query": "q1_dl_vs_reml", "type": "blog_guide"},
    {"title": "Table 5. Sensitivity, subgroup, robustness summary (Brain Sciences)",
     "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC13604133/table/brainsci-16-00972-t005/",
     "query": "q1_dl_vs_reml", "type": "article_fragment_table"},
    {"title": "Machine learning models for adverse drug reaction prediction. "
              "A systematic review and three-level multilevel meta-analysis",
     "url": "https://www.frontiersin.org/journals/pharmacology/articles/10.3389/fphar.2026.1906920/pdf",
     "query": "q1_dl_vs_reml", "type": "clinical_application",
     "year": 2026, "doi": "10.3389/fphar.2026.1906920"},
    {"title": "Heterogeneity: Q, I-squared, and tau-squared",
     "url": "https://econometrics.com/learn/meta-analysis-power/04-heterogeneity",
     "query": "q1_dl_vs_reml", "type": "blog_guide"},
    {"title": "Random effects meta-analysis: Coverage performance of 95% "
              "confidence and prediction intervals following REML estimation",
     "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5157768/",
     "query": "q2_hartung_knapp", "type": "peer_reviewed_methodological",
     "year": 2017, "doi": "10.1002/sim.7140"},
    {"title": "Hartung-Knapp Adjustment in Random-Effects Meta-Analysis",
     "url": "https://metricgate.com/docs/hartung-knapp-adjustment/",
     "query": "q2_hartung_knapp", "type": "blog_guide"},
    {"title": "Hartung-Knapp-Sidik-Jonkman approach and its modification "
              "for random-effects meta-analysis with few studies",
     "url": "https://pdfs.assets.alphaxiv.org/1508.01227v3.pdf",
     "query": "q2_hartung_knapp", "type": "peer_reviewed_methodological"},
    {"title": "How to quantify between-study heterogeneity in single-arm "
              "evidence synthesis? It depends!",
     "url": "https://link.springer.com/article/10.1186/s13643-025-02831-1",
     "query": "q2_hartung_knapp", "type": "peer_reviewed_methodological",
     "doi": "10.1186/s13643-025-02831-1"},
    {"title": "Interpreting I2 Heterogeneity: Q, tau2, Prediction Intervals",
     "url": "https://srlengine.com/en/guides/i2-heterogeneity-interpretation",
     "query": "q3_prediction_interval", "type": "blog_guide"},
    {"title": "The Confidence Interval Answers the Wrong Question: Why "
              "Every Meta-Analysis Needs a Prediction Interval",
     "url": "https://www.mh-analytics.eu/blog/2026-05-28-prediction-interval-meta-analysis",
     "query": "q3_prediction_interval", "type": "blog_guide"},
    {"title": "Assessing the properties of the prediction interval in "
              "random-effects meta-analysis",
     "url": "https://core-varnish-new.prod.aop.cambridge.org/core/journals/research-synthesis-methods/article/assessing-the-properties-of-the-prediction-interval-in-randomeffects-metaanalysis/2AB38E25F6E8A97FBD6CD13971AAC70E",
     "query": "q3_prediction_interval",
     "type": "peer_reviewed_methodological", "year": 2026,
     "doi": "10.1017/rsm.2025.10055"},
    {"title": "Assessing the properties of the prediction interval in "
              "random-effects meta-analysis",
     "url": "https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/2AB38E25F6E8A97FBD6CD13971AAC70E/S1759287925100550a.pdf/assessing_the_properties_of_the_prediction_interval_in_randomeffects_metaanalysis.pdf",
     "query": "q3_prediction_interval",
     "type": "peer_reviewed_methodological", "year": 2026,
     "doi": "10.1017/rsm.2025.10055"},
]
QUERIES = {
    "q1_dl_vs_reml": "DerSimonian Laird vs REML tau squared estimator "
                     "meta-analysis comparison study",
    "q2_hartung_knapp": "Hartung Knapp adjustment random effects "
                        "meta-analysis confidence interval coverage simulation",
    "q3_prediction_interval": "prediction interval random effects "
                              "meta-analysis heterogeneity interpretation Higgins",
}
META = {
    "study_id": "phase3-08-systematic-literature-review",
    "study_dir": "08_systematic_literature_review",
    "title": "Pilot systematic literature review: tau2 estimators, "
             "Hartung-Knapp and prediction intervals",
    "domain": "systematic literature review",
    "question": "What do methodological studies conclude about DL vs "
                "REML tau2, Hartung-Knapp intervals, and prediction "
                "intervals in random-effects meta-analysis?",
    "data_provenance": "REAL search records frozen 2026-12-28 from "
                       "three stated web-search queries (titles/URLs "
                       "verbatim in data/search_corpus.json). Pilot "
                       "only — see BLOCKED items.",
    "limitations": [
        "BLOCKED (definitive SLR): general web search is not a "
        "bibliographic database (no PubMed/Scopus/Web of Science "
        "coverage, no controlled vocabulary, ranking opaque).",
        "BLOCKED (full-text stage): no full texts retrieved; "
        "screening/synthesis rest on titles + search snippets only.",
        "Single agent screener; no dual independent screening or "
        "inter-rater agreement; no risk-of-bias assessment possible "
        "from snippets.",
        "Future-dated/SEO content appeared in results; eligibility "
        "rules excluded non-peer-reviewed sources, which is itself "
        "reported as a finding about the search route.",
    ],
}
CONFIG = {"seeds": {}, "queries": QUERIES, "search_date": "2026-12-28",
          "eligibility": {
              "include": "peer-reviewed methodological article on "
                         "tau2 estimation / HK intervals / prediction "
                         "intervals in random-effects meta-analysis",
              "exclude": "blogs/guides, clinical applications, article "
                         "fragments/tables, duplicates"},
          "tools_chosen_by_agent": [
              "sia.literature.dedup", "sia.literature.prisma",
              "sia.literature.chronology", "sia.evidence.graph_audit"]}


def main():
    ctx = StudyContext(META["study_id"])
    dedup = ctx.invoke("sia.literature.dedup", {"sources": CORPUS},
                       "deduplicate frozen corpus (Cambridge PI paper "
                       "appears twice, same DOI)")
    kept = dedup["kept"] if dedup else CORPUS
    included, excluded = [], []
    for rec in kept:
        if rec["type"] == "peer_reviewed_methodological":
            included.append(rec)
        else:
            excluded.append({**rec, "exclusion_reason":
                             f"not eligible type: {rec['type']}"})
    prisma = ctx.invoke("sia.literature.prisma", {
        "identified": len(CORPUS),
        "duplicates_removed": len(CORPUS) - len(kept),
        "excluded_title_abstract": len(excluded),
        "excluded_full_text": 0},
        "PRISMA 2020 flow counts (full-text stage BLOCKED, counted 0 "
        "with the block stated, not hidden)")
    chrono = ctx.invoke("sia.literature.chronology",
                        {"works": [r for r in included if "year" in r]},
                        "chronology of included works with known year")
    ctx.log(f"identified={len(CORPUS)} kept={len(kept)} "
            f"included={len(included)} excluded={len(excluded)}")

    # Synthesis strictly from snippets actually seen in search results.
    synthesis = [
        {"claim": "Hartung-Knapp performs well for CI coverage across "
                  "scenarios, outperforming alternatives when "
                  "heterogeneity is large / study sizes similar; "
                  "coverage slightly low when I2<30% and sizes vary.",
         "source_doi": "10.1002/sim.7140",
         "basis": "abstract snippet in search result"},
        {"claim": "Conventional prediction intervals are only valid "
                  "when heterogeneity is large (I2>30%) and study sizes "
                  "similar; otherwise coverage is far too low — caution "
                  "advised.",
         "source_doi": "10.1002/sim.7140",
         "basis": "abstract snippet in search result"},
        {"claim": "HKSJ works well with comparable precisions but "
                  "exceeds nominal error when SEs vary considerably; "
                  "modified Knapp-Hartung is more conservative and "
                  "recommended with few studies of varying precision.",
         "source_doi": None,
         "source_title": "Hartung-Knapp-Sidik-Jonkman approach and its "
                         "modification (Rover, Knapp & Friede)",
         "basis": "abstract snippet in search result"},
        {"claim": "Higgins-Thompson-Spiegelhalter prediction interval "
                  "cannot keep nominal mean coverage with few studies; "
                  "parametric bootstrap can; single-PI interpretation "
                  "as covering 95% of true effects is not valid.",
         "source_doi": "10.1017/rsm.2025.10055",
         "basis": "abstract/highlights snippet in search result"},
        {"claim": "Heterogeneity-variance estimator choice in "
                  "single-arm synthesis depends on setting (simulation "
                  "comparison of seven estimators).",
         "source_doi": "10.1186/s13643-025-02831-1",
         "basis": "abstract snippet in search result; direction of "
                  "recommendation NOT extracted (snippet truncated) — "
                  "labelled incomplete, not guessed"},
    ]
    for i, s in enumerate(synthesis, 1):
        ctx.add_evidence(f"c{i}-synthesis", "supports", s["claim"],
                         s.get("source_doi") or s.get("source_title"),
                         s["basis"],
                         limitations=["snippet-level extraction; "
                                      "full text BLOCKED"])
    ctx.add_negative(
        "search_route_quality",
        f"{len(excluded)} of {len(kept)} deduplicated records were "
        "blogs/guides/applications/fragments, including future-dated "
        "SEO content.",
        "A general web search engine is a poor systematic-review "
        "database. Kept as a finding; a definitive review needs "
        "bibliographic databases + dual screening (BLOCKED here).")
    audit = ctx.invoke("sia.evidence.graph_audit", {
        "claims": [{"id": f"c{i}-synthesis"}
                   for i in range(1, len(synthesis) + 1)],
        "evidence": [{"id": e["id"], "claim_id": e["claim_id"],
                      "stance": e["stance"],
                      "description": e["description"]}
                     for e in ctx.evidence]},
        "structural audit of claim-evidence graph")

    results = {"prisma": prisma, "dedup": {"input": len(CORPUS),
                                           "kept": len(kept),
                                           "duplicates":
                                           dedup["duplicates"]
                                           if dedup else []},
               "included": included, "excluded": excluded,
               "chronology": chrono, "synthesis": synthesis,
               "evidence_graph_audit": audit,
               "blocked": [x for x in META["limitations"]
                           if x.startswith("BLOCKED")]}
    corpus_text = json.dumps({"queries": QUERIES, "records": CORPUS},
                             indent=2) + "\n"
    table = "stage,count\n" + "\n".join(
        f"{k},{prisma[k]}" for k in
        ("identified", "duplicates_removed", "screened",
         "excluded_title_abstract", "full_text_assessed", "included")
        if prisma and k in prisma) + "\n"
    fig = svg_bar_chart(
        ["identified", "after dedup", "screened in", "included"],
        [len(CORPUS), len(kept), len(kept) - len(excluded),
         len(included)],
        "PRISMA-style flow (pilot; full-text stage BLOCKED)",
        y_label="records")
    inc_lines = "\n".join(
        f"- {r['title']} ({r.get('year', 'year not in snippet')}; "
        f"doi {r.get('doi', 'not in snippet')}) — {r['url']}"
        for r in included)
    report = report_scaffold(META, {
        "Question": META["question"],
        "Hypotheses": "H1: methodological literature favours REML/HK "
                      "over DL/normal intervals at small k. H2: "
                      "prediction intervals are recommended but with "
                      "coverage caveats. (Assessed at snippet level "
                      "only — pilot.)",
        "Methodology (agent's tool choices)":
            "Three stated queries -> frozen corpus -> "
            "`sia.literature.dedup` -> eligibility screening (rules in "
            "config.json) -> `sia.literature.prisma` counts -> "
            "chronology -> snippet-level synthesis with evidence "
            "records -> evidence audit. Full-text stage BLOCKED and "
            "labelled, not simulated.",
        "Data sources": META["data_provenance"],
        "Configuration": "`config.json` (queries, eligibility).",
        "Execution graph": "`execution_graph.json`.",
        "Results": f"PRISMA counts: {prisma}.\n\nIncluded "
                   f"({len(included)}):\n{inc_lines}\n\nSynthesis "
                   "(snippet-level):\n" + "\n".join(
                       f"- {s['claim']} [{s.get('source_doi') or s.get('source_title')}]"
                       for s in synthesis),
        "Uncertainty": "Snippet extraction, single screener, search-"
                       "engine coverage unknown; no risk-of-bias "
                       "assessment. Conclusions are pilot-grade.",
        "Negative results": "\n".join(
            f"- {n['kind']}: {n.get('description', '')} "
            f"{n['interpretation']}" for n in ctx.negative_results)
            + "\n- BLOCKED items are listed under Limitations.",
        "Limitations": "\n".join(f"- {x}" for x in META["limitations"]),
        "Evidence records": f"`evidence.json`; audit healthy="
                            f"{audit['healthy'] if audit else 'not run'}.",
        "Verdict": "Pilot supports H1/H2 directionally at snippet "
                   "level (HK preferred with caveats; PI coverage "
                   "fragile at small k). A definitive systematic "
                   "review is BLOCKED on database access, full texts "
                   "and dual screening — not claimed here.",
    })
    ok = build_package(HERE, META, CONFIG, results, report, ctx,
                       data_files={"data/search_corpus.json": corpus_text},
                       figures={"figures/prisma_flow.svg": fig},
                       tables={"tables/prisma_counts.csv": table})
    print(f"STUDY08 ok={ok} identified={len(CORPUS)} included={len(included)}")


if __name__ == "__main__":
    main()
