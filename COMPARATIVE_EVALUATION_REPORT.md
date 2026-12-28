# Comparative Evaluation Report — Sia Research Lab (Phase III track)

Date: 2026-12-28. Scope: MLflow, DVC, Snakemake, Nextflow, AiiDA, REANA,
Jupyter, RO-Crate, prior autonomous research systems, FunSearch, AlphaEvolve, PySR,
compared with Sia **only on shared capabilities**. These systems have
different goals; this report makes no ranking and no "first of its kind"
claim for Sia or anyone else.

## Method: tested vs docs-based (kept separate)

`evaluation/phase3_track/run_comparative_probe.py` checked what is
actually installed in this environment (zero-cost runnable):

| System | Installed here? | Evidence class |
|---|---|---|
| MLflow | No | docs-based |
| DVC | No | docs-based |
| Snakemake | No | docs-based |
| Nextflow | No (no Java either) | docs-based |
| AiiDA | No | docs-based |
| REANA | No | docs-based |
| Jupyter | **Partial**: `nbformat` 5.9.1 only; no JupyterLab/Notebook/kernel | format actually tested; server docs-based |
| RO-Crate | No `rocrate` package | Sia export structurally self-checked; spec docs-based |
| prior autonomous research systems | No (needs paid LLM keys) | published papers (documentation-based) |
| FunSearch | No (not a runnable public package) | paper-based |
| AlphaEvolve | No (proprietary) | paper-based |
| PySR | No (no Julia) | docs-based |

Nothing was installed for this study: heavyweight installs (MLflow,
AiiDA, Julia/PySR) would change the environment other tracks share, and
prior autonomous research system/FunSearch/AlphaEvolve cannot run at zero cost here at all.
Installing Snakemake/DVC in an isolated venv is a reasonable follow-up
for a head-to-head workflow task; it was not done, so no such result is
claimed. Raw probe output: `evaluation/phase3_track/COMPARATIVE_PROBE_RESULTS.json`.

Actually tested here:

- **nbformat round-trip**: a 2-cell notebook (markdown + a Sia SDK call)
  was created, validated, serialized and re-read. This tests the
  notebook *file format* as an interchange surface for Sia, not
  JupyterLab, kernels, or execution.
- **Sia RO-Crate export**: 6/6 structural checks against RO-Crate 1.1
  (context, metadata descriptor, `conformsTo`, root Dataset, `hasPart`,
  artifact entity). Gaps, stated plainly: no `ro-crate-preview.html`
  (optional), no contextual entities (Person/Organization/
  SoftwareApplication), `sha256` is a Sia extension property, and the
  reference validator was not run (not installed).

## Shared-capability comparison

Capabilities compared only where they genuinely overlap: experiment/run
tracking, workflow execution, provenance, packaging/interchange,
discovery/search, interface model, cost/dependency model.

| System | Primary goal (its own, not Sia's) | Shared capabilities | Where Sia differs in goal |
|---|---|---|---|
| MLflow | ML lifecycle: tracking, model registry, serving | Run/experiment records (params, metrics, artifacts, code version), Python/REST APIs [1] | Sia tracks general research executions + evidence/claims, not models; no registry/serving. MLflow has a mature UI and multi-language clients Sia lacks. |
| DVC | Data/model versioning on Git + ML pipelines | Pipeline DAG (`dvc.yaml`), stage caching (rerun only changed stages), experiment snapshots, params/metrics [2] | Sia versions workspace artifacts by hash but does not version large datasets in Git or manage remotes; DVC's content-addressed cache is more mature than Sia's graph checkpointing. |
| Snakemake | Reproducible, scalable data-analysis workflows (bioinformatics origin) | Rule DAG, wildcards, per-rule conda/container, HTML reports with provenance [3] | Sia graphs are agent-built/revisable at runtime and call typed tools, not shell rules over files; Snakemake scales to HPC schedulers, Sia does not. |
| Nextflow | Portable pipelines across local/HPC/cloud executors | Process/channel dataflow, resume/cache, containers per process, trace/report [4] | Same contrast as Snakemake; Nextflow's executor portability and nf-core ecosystem have no Sia equivalent. |
| AiiDA | Computational-science workflows with full provenance graph (materials/quantum origin) | Data+process provenance DAG, checkpointing, HPC schedulers, archive export/import, REST read API [5] | Closest provenance analogue. AiiDA's provenance is database-backed and queryable at millions of nodes; Sia's is workspace JSON + PROV/RO-Crate export. AiiDA targets simulations on HPC; Sia targets an agent-operated general lab. |
| REANA | Reproducible analyses as containerised workflows on remote clouds | `reana.yaml` (inputs/code/environment/steps), CWL/Serial/Snakemake/Yadage engines, Kubernetes/HTCondor/Slurm backends [6] | REANA is a deployed platform; Sia is a local library. REANA's container-per-step isolation is stronger than Sia's process sandbox (see SECURITY_VALIDATION_REPORT.md). |
| Jupyter | Interactive computing notebooks | Notebook document (code+narrative+output), kernels, rich display [7] | Complementary, not competing: a notebook can call the Sia SDK (format tested above). Notebook state is kernel-hidden; Sia records manifests regardless of frontend. Sia has no notebook UI. |
| RO-Crate | Packaging research data+metadata (JSON-LD, schema.org) | Metadata file, data/contextual entities, profiles [8] | A standard Sia exports to, not a competitor. Sia's export is a subset (gaps above). |
| a prior autonomous research system (v1) | End-to-end autonomous ML research from templates | Idea→experiment→paper loop, automated review | Opposite operating model: v1 required human-authored code templates and drives the whole pipeline itself [9]. Sia refuses the scientist role. |
| a prior autonomous research system (v2) | Same, template-free via agentic tree search | Hypothesis/experiment/manuscript generation, VLM reviewer; one workshop-accepted paper reported by its authors [9] | Autonomy and paid-model dependence vs Sia's host-agent judgment + zero mandatory cost. Sia provides task contracts and sealed evaluation as native instruments under host-agent control, without an autonomous pipeline. |
| a prior autonomous research system | "a prior autonomous research system" (audited Phase II at commit ``, prior published work, Apache-2.0) | Sealed final evaluation, ablations, ledgers | See `the design documentation`. Same model contrast as prior systems. |
| FunSearch | Mathematical discovery by LLM program search + exact evaluator | Evaluator-guarded search in function space; cap-set/bin-packing results reported in Nature [10] | Sia provides evaluator/search instruments for a host agent; it has no internal LLM to propose programs and no comparable discovery result. |
| AlphaEvolve | Evolutionary coding agent for algorithmic/scientific discovery | Whole-file diff evolution, evaluation cascades, multi-objective scoring; matrix-multiplication and scheduling results reported by DeepMind [10][11] | Proprietary, frontier-model-driven. Shared idea: machine-checked evaluators define progress — Sia's sealed-evaluation/evaluator tools encode the same discipline at lab scale. |
| PySR | Symbolic regression (Julia backend, Python interface) | Evolutionary equation search, accuracy/complexity Pareto front [12] | Sia embeds a small stdlib GP symbolic regression; PySR is far more capable and performant for that single task and remains an adapter candidate, not a replaced tool. |

## Honest positioning

- Sia's differentiator is the operating model (host agent = scientist,
  Sia = laboratory, no internal LLM, zero mandatory paid services,
  stdlib-only core), not superiority on any shared capability above.
  On workflow scale (Snakemake/Nextflow/REANA), provenance depth
  (AiiDA), ML lifecycle (MLflow), data versioning (DVC), interactive
  UX (Jupyter), autonomous discovery (prior autonomous research system/FunSearch/
  AlphaEvolve) and symbolic regression (PySR), the named systems are
  stronger within their goals. No benchmark in this report contradicts
  that; none was run against them.
- Interop candidates worth doing, in order: (1) Snakemake/DVC export of
  a Sia execution graph, tested head-to-head on one pipeline task;
  (2) MLflow run logging adapter; (3) RO-Crate contextual entities +
  reference-validator check; (4) PySR optional adapter behind the
  existing symbolic-regression tool interface. None is implemented yet;
  all are backlog, not claims.

## Sources (accessed 2026-12-28)

1. MLflow Tracking docs: https://mlflow.org/docs/3.0.1/tracking#runs
2. DVC pipelines/experiments: https://s.dvc.org/user-guide/pipelines/running-pipelines and https://s.dvc.org/user-guide/experiment-management/running-experiments
3. Snakemake reports/deployment: https://snakemake.readthedocs.io/en/v8.28.0/snakefiles/reporting.html and https://snakemake.readthedocs.io/en/stable/snakefiles/deployment.html
4. Nextflow (dataflow, resume, executors, containers): https://www.nextflow.io/nfhack/2018/francesco.html
5. AiiDA provenance/sharing: https://aiida.readthedocs.io/projects/aiida-core/en/v1.1.0/concepts/provenance.html and https://aiida.readthedocs.io/projects/aiida-core/en/latest/howto/share_data.html
6. REANA docs: https://docs.reana.io/ and https://docs.reana.io/reference/reana-yaml/
7. Jupyter: https://docs.jupyter.org/en/latest/what_is_jupyter.html and https://jupyterlab.readthedocs.io/en/latest/getting_started/overview.html
8. RO-Crate 1.1: https://www.researchobject.org/ro-crate/specification/1.1/structure.html
9. a prior autonomous research system (v2) (Yamada et al., arXiv:2504.08066): https://arxiv.org/html/2504.08066 — v1 described therein (Lu et al. 2024).
10. FunSearch (Romera-Paredes et al., Nature 2024, DOI 10.1038/s41586-023-06924-6) and AlphaEvolve overview: https://medium.com/@izzetcansorna/llm-guided-program-search-funsearch-alphaevolve-and-prior-autonomous-research-systems-8a4aeb29a293 (secondary; primary claims attributed to the papers).
11. AlphaEvolve (Novikov et al. 2025, arXiv:2506.13131), as summarized in [10].
12. PySR: https://pypi.org/project/pysr/0.11.5/ (package page; algorithm description).
