# Reproducibility Guide (Phase III)

> Root copy (Phase III consolidation, 2026-12-28): adapted from `studies/phase3/REPRODUCIBILITY_GUIDE.md` with relative links rewritten for the repository root. The original at `studies/phase3/REPRODUCIBILITY_GUIDE.md` is kept unchanged and remains the study-local version.

Every Phase III study directory is a self-contained reproducibility
package. The host agent is the scientist; Sia is the laboratory. No
internal LLM, zero paid services, stdlib-only infrastructure
(`studies/phase3/common.py`). Core engine code was not modified.

## Package contents (per study)

| path | content |
|---|---|
| `run_study.py` | evaluation/execution script; regenerates the whole package |
| `REPORT.md` | final report: question, hypotheses, methodology, data sources, config, execution graph, results, uncertainty, negative results, limitations, evidence |
| `study_meta.json` | title, domain, question, data provenance, limitations, study date, commit-SHA placeholder |
| `config.json` | full configuration incl. **seeds** and the agent's chosen tools |
| `environment.json` | environment manifest: Python/platform, Sia version/protocol, engine/tool counts, optional dependency versions actually present (absent = `null`, never guessed), commit-SHA placeholder |
| `data/` | raw data files (real published data or clearly-labelled synthetic), hashed |
| `results.json` | raw + processed results, headline numbers, `dataset_sha256`, `negative_results` |
| `evidence.json` | evidence records (claim, stance, description, source, locator, limitations) |
| `execution_graph.json` | every tool invocation actually executed, in order, with purpose, status (incl. failures), parameter/result SHA-256, dependencies |
| `figures/`, `tables/` | SVG figures and CSV tables |
| `run.log` | execution log |
| `reproducibility/package.json` | package index: commit placeholder, environment/config/seeds/dataset hashes, raw results, evaluation script, rubrics/evidence, negative results, limitations, rerun/verify commands |
| `reproducibility/manifest.sha256` | SHA-256 of every package file except the manifest itself |
| `reproducibility/ro-crate-metadata.json` | RO-Crate 1.1 (JSON-LD) export with per-file SHA-256 |
| `reproducibility/prov.json` | W3C PROV-JSON export: entities (files+hashes), activities (tool invocations incl. failures), agents (host agent = scientist, Sia = laboratory) |

## Commit SHA placeholder (honest)

This checkout has **no local `.git` directory**, so no real commit SHA
exists to record. Packages carry
`COMMIT_SHA_PLACEHOLDER: ... replace with the real commit SHA when the
study is committed.` A placeholder is never presented as a verified
revision. The validator checks the placeholder is present.

## Exporters

Core Sia already exports RO-Crate/PROV for *workspaces*
(`src/sia/workspace.py`; SRP `sia.artifacts.export`). Package-level
export for a study directory was missing and is implemented in
`studies/phase3/common.py` (`export_ro_crate`, `export_prov`,
`write_sha_manifest`, `verify_sha_manifest`) with a standalone CLI:

```bash
python3 studies/phase3/reproducibility/exporters.py studies/phase3/01_meta_analysis
```

## Rerun commands

```bash
cd <repo-root>
PYTHONPATH=src python3 studies/phase3/01_meta_analysis/run_study.py   # any single study
PYTHONPATH=src python3 studies/phase3/skills_evaluation/run_evaluation.py
PYTHONPATH=src python3 studies/phase3/skills_evaluation/run_ablations.py
PYTHONPATH=src python3 studies/phase3/run_all.py                      # everything + summary
PYTHONPATH=src python3 studies/phase3/reproducibility/validate_packages.py
```

## Determinism contract

- Fixed seeds everywhere randomness is used; study date fixed at
  2026-12-28; no wall-clock timestamps in results. Reruns on the same
  machine regenerate hash-identical packages.
- Documented exception: Study 05 records measured timings
  (machine/load dependent). Its reproducible claims are the exact
  comparison-count exponent and timing exponents within tolerance.
- Study 08 reruns from the frozen search corpus
  (`data/search_corpus.json`); web search is not re-executed.
- Environment manifest records dependency versions actually present;
  a different environment is visible as a manifest diff, not silently
  absorbed.

## Validation

`validate_packages.py` checks, per study: required files, manifest
verification, RO-Crate/PROV parse + non-empty graph/activities/
entities, seeds in config, honest commit placeholder, negative
results + dataset hashes in results, non-empty execution graph.
Exit code 1 on any failure.

## Rubrics / evaluation scripts

- Study scoring rubrics are stated in each `REPORT.md` (hypotheses vs
  known ground truth or published reference values).
- Skills/prompts/packs: `studies/phase3/skills_evaluation/run_evaluation.py` +
  `EVALUATION.md` / `evaluation.json`.
- Ablations: `studies/phase3/skills_evaluation/run_ablations.py` +
  `ABLATION_STUDY_REPORT.md` (agent-level = Not Yet Tested).
