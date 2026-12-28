# Pilot systematic literature review: tau2 estimators, Hartung-Knapp and prediction intervals

- Study id: `phase3-08-systematic-literature-review`
- Domain: systematic literature review
- Date: 2026-12-28 (Phase III)
- Data provenance: REAL search records frozen 2026-12-28 from three stated web-search queries (titles/URLs verbatim in data/search_corpus.json). Pilot only — see BLOCKED items.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

What do methodological studies conclude about DL vs REML tau2, Hartung-Knapp intervals, and prediction intervals in random-effects meta-analysis?

## Hypotheses

H1: methodological literature favours REML/HK over DL/normal intervals at small k. H2: prediction intervals are recommended but with coverage caveats. (Assessed at snippet level only — pilot.)

## Methodology (agent's tool choices)

Three stated queries -> frozen corpus -> `sia.literature.dedup` -> eligibility screening (rules in config.json) -> `sia.literature.prisma` counts -> chronology -> snippet-level synthesis with evidence records -> evidence audit. Full-text stage BLOCKED and labelled, not simulated.

## Data sources

REAL search records frozen 2026-12-28 from three stated web-search queries (titles/URLs verbatim in data/search_corpus.json). Pilot only — see BLOCKED items.

## Configuration

`config.json` (queries, eligibility).

## Execution graph

`execution_graph.json`.

## Results

PRISMA counts: {'identified': 13, 'duplicates_removed': 1, 'screened': 12, 'excluded_title_abstract': 8, 'full_text_assessed': 4, 'excluded_full_text': 0, 'included': 4, 'standard': 'PRISMA 2020 flow counts'}.

Included (4):
- Random effects meta-analysis: Coverage performance of 95% confidence and prediction intervals following REML estimation (2017; doi 10.1002/sim.7140) — https://pmc.ncbi.nlm.nih.gov/articles/PMC5157768/
- Hartung-Knapp-Sidik-Jonkman approach and its modification for random-effects meta-analysis with few studies (year not in snippet; doi not in snippet) — https://pdfs.assets.alphaxiv.org/1508.01227v3.pdf
- How to quantify between-study heterogeneity in single-arm evidence synthesis? It depends! (year not in snippet; doi 10.1186/s13643-025-02831-1) — https://link.springer.com/article/10.1186/s13643-025-02831-1
- Assessing the properties of the prediction interval in random-effects meta-analysis (2026; doi 10.1017/rsm.2025.10055) — https://core-varnish-new.prod.aop.cambridge.org/core/journals/research-synthesis-methods/article/assessing-the-properties-of-the-prediction-interval-in-randomeffects-metaanalysis/2AB38E25F6E8A97FBD6CD13971AAC70E

Synthesis (snippet-level):
- Hartung-Knapp performs well for CI coverage across scenarios, outperforming alternatives when heterogeneity is large / study sizes similar; coverage slightly low when I2<30% and sizes vary. [10.1002/sim.7140]
- Conventional prediction intervals are only valid when heterogeneity is large (I2>30%) and study sizes similar; otherwise coverage is far too low — caution advised. [10.1002/sim.7140]
- HKSJ works well with comparable precisions but exceeds nominal error when SEs vary considerably; modified Knapp-Hartung is more conservative and recommended with few studies of varying precision. [Hartung-Knapp-Sidik-Jonkman approach and its modification (Rover, Knapp & Friede)]
- Higgins-Thompson-Spiegelhalter prediction interval cannot keep nominal mean coverage with few studies; parametric bootstrap can; single-PI interpretation as covering 95% of true effects is not valid. [10.1017/rsm.2025.10055]
- Heterogeneity-variance estimator choice in single-arm synthesis depends on setting (simulation comparison of seven estimators). [10.1186/s13643-025-02831-1]

## Uncertainty

Snippet extraction, single screener, search-engine coverage unknown; no risk-of-bias assessment. Conclusions are pilot-grade.

## Negative results

- search_route_quality: 8 of 12 deduplicated records were blogs/guides/applications/fragments, including future-dated SEO content. A general web search engine is a poor systematic-review database. Kept as a finding; a definitive review needs bibliographic databases + dual screening (BLOCKED here).
- BLOCKED items are listed under Limitations.

## Limitations

- BLOCKED (definitive SLR): general web search is not a bibliographic database (no PubMed/Scopus/Web of Science coverage, no controlled vocabulary, ranking opaque).
- BLOCKED (full-text stage): no full texts retrieved; screening/synthesis rest on titles + search snippets only.
- Single agent screener; no dual independent screening or inter-rater agreement; no risk-of-bias assessment possible from snippets.
- Future-dated/SEO content appeared in results; eligibility rules excluded non-peer-reviewed sources, which is itself reported as a finding about the search route.

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

Pilot supports H1/H2 directionally at snippet level (HK preferred with caveats; PI coverage fragile at small k). A definitive systematic review is BLOCKED on database access, full texts and dual screening — not claimed here.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/08_systematic_literature_review/run_study.py
```
