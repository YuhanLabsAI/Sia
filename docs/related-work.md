# Related Work — Sia 1.0 Positioning


**Current release:** Sia 1.0.0 — 50 engines, 210 tools, 29 SRP
operations, 37 skills, 29 prompts. Statements below labelled 0.3.0
are the historical baseline evidence and are kept as such.

**Author:** Yusuf Hany (Yuhan Labs)
**Baseline:** Sia 0.3.0 evidence; refresh citations and comparison rows at
1.0 freeze before publication.

This document positions Sia against neighbouring systems on the
capabilities they genuinely share. It makes no ranking, no superiority
claim, and no first-of-its-kind claim for Sia or any other system.
Prior autonomous research systems are described generically throughout.

## 1. The operating-model distinction

Two ideas compete under the label "AI for science".

The first is **autonomy**: a system that generates ideas, writes and
executes code, evaluates outcomes, and drafts a manuscript with minimal
human involvement. Prior autonomous research systems are the clearest
example, progressing from template-based pipelines, to template-free
agentic tree search, to orchestration of coding agents for automated
scientific co-discovery.

The second is **instrumentation**, and it is Sia's position: give an
already-capable host agent a laboratory — typed instruments, a
versioned protocol for invoking them (SRP), workspaces that remember
what was done, evidence structures that link claims to artifacts, and
evaluation machinery that can seal a holdout and detect tampering —
while leaving scientific judgement with the agent and its human
principal. Sia has no internal language model and no mandatory
pipeline. Research-task contracts, rubric evaluators, sealed final
evaluation, ablations, campaigns, ledgers and run inspection are native
Sia instruments operated by the host agent under its control; the
underlying concepts are also described in prior published work, and Sia
does not claim to have invented them.

The contrast is one of operating model, not of ambition. Autonomous
systems optimise for end-to-end generation; Sia optimises for
inspectability of whatever the host agent does. The failure modes
differ accordingly: an autonomous pipeline can fail opaquely when its
internal choices are wrong, whereas an agent-operated laboratory is
designed so that misuse leaves evidence — parameters, seeds, hashes,
execution graphs, failed probes and negative results recorded as
first-class artifacts.

## 2. Evaluator-guided discovery and symbolic regression

FunSearch paired a language model proposing programs with an exact
evaluator, producing mathematical discoveries in cap sets and bin
packing. AlphaEvolve generalised evolutionary coding-agent search with
evaluation cascades; related evaluator-guided systems include
AlphaTensor and AlphaGeometry. The shared principle is that a
machine-checked evaluator defines progress.

Sia encodes that principle at laboratory scale — evaluators, sealed
holdouts, candidate ranking, ablation and replication analysis — but
has no internal model to propose programs and no comparable discovery
result, and none is claimed. Its 0.3.0 discovery evaluation (10 tasks,
hidden ground truth) measured 9 pass and 1 partial, with zero verified
novel discoveries claimed, and a negative control on pure noise where
no relationship was claimed.

For symbolic regression, AI Feynman showed the value of
physics-inspired structure search, and PySR provides a mature
evolutionary equation search with an accuracy–complexity Pareto front.
Sia embeds a small standard-library genetic-programming symbolic
regressor with the same Pareto discipline. It recovered a noiseless
quadratic law exactly and approximated laws outside its grammar without
recovering their exact form; it is far less capable than PySR for that
single task, which remains an adapter candidate rather than a replaced
tool.

## 3. Workflow, tracking, provenance and notebook infrastructure

Each named system below is stronger than Sia within its own goal. Sia's
difference is goal, not superiority: a local, agent-operated, general
research laboratory with evidence and claim structures, no internal
model, and no mandatory paid service.

| System | Primary goal | Relation to Sia |
|---|---|---|
| MLflow | ML lifecycle tracking, registry, serving | Tracks runs/models; Sia tracks general research executions, evidence and claims; no registry or serving |
| DVC | Data/model versioning and ML pipelines on Git | Content-addressed cache and remotes are more mature; Sia hashes workspace artifacts but does not version large datasets in Git |
| Snakemake | Reproducible scalable data-analysis workflows | Rule DAG over files, HPC scaling; Sia graphs are agent-built at runtime over typed tools |
| Nextflow | Portable pipelines across executors | Executor portability and ecosystem have no Sia equivalent |
| AiiDA | Computational-science workflows with provenance graph | Closest provenance analogue; database-backed and queryable at scale, where Sia uses workspace JSON plus PROV/RO-Crate export |
| REANA | Containerised reproducible analyses on clouds | Deployed platform with container-per-step isolation stronger than Sia's process sandbox |
| Jupyter | Interactive notebooks | Complementary: a notebook can call the Sia SDK; Sia has no notebook UI |
| RO-Crate | Packaging research data and metadata | A standard Sia exports to, not a competitor; Sia's export is a subset |
| Prior autonomous research systems | Autonomous end-to-end research | Opposite operating model; Sia refuses the scientist role |
| FunSearch | LLM program search with exact evaluator | Sia provides evaluator/search instruments; no internal proposer, no comparable result |
| AlphaEvolve | Evolutionary coding agent for discovery | Proprietary and frontier-model-driven; shared evaluator discipline at different scale |
| PySR | Symbolic regression | Far more capable for that task; adapter candidate, not replaced |

Evidence discipline for this table (carried from 0.3.0): comparison is
documentation- and paper-based for systems not installed in the
evaluation environment, and is labelled as such. Two items were
actually tested at 0.3.0 — a notebook-format round-trip through
nbformat (file-format interchange only, not JupyterLab or kernel
execution), and Sia's RO-Crate export against 6/6 structural checks of
RO-Crate 1.1, with gaps stated (no preview HTML, no contextual
entities, a Sia-specific sha256 property, reference validator not run).
No head-to-head benchmark against any named system is claimed. The
1.0 paper must either repeat this labelling or replace it with real
head-to-head evidence; it must not silently upgrade documentation
comparison into measured comparison.

## 4. Standards and statistical foundations

Sia reuses established standards instead of inventing transport or
packaging: JSON Schema and OpenAPI for contracts, MCP for tool
exposure, W3C PROV for provenance, and RO-Crate for research-object
packaging, including workflow-run provenance profiles. Systematic
review tooling follows PRISMA 2020 reporting structure, and data
stewardship follows the FAIR principles as design guidance rather than
as a compliance claim.

Statistical foundations include DerSimonian–Laird random-effects
meta-analysis, meta-regression, the metafor reference implementation
and its published BCG analyses, variance-based (Sobol) sensitivity
analysis on the Ishigami test function, Nelder–Mead optimisation, and
Latin hypercube sampling. Where Sia implements these methods, the
evaluation checks the implementation against the published or analytic
reference rather than against Sia itself — for example, REML
meta-analysis of the BCG trials reproducing published metafor values
to printed digits (log risk ratio −0.7145, tau² 0.3132, I² 92.22%),
and Sobol indices recovered against analytic Ishigami values.

## 5. What Sia does not claim, relative to prior work

- No autonomous discovery result comparable to evaluator-guided
  program-search systems.
- No workflow scale, HPC scheduling, or executor portability
  comparable to dedicated workflow engines.
- No ML registry, model serving, or large-dataset versioning.
- No database-backed provenance querying at simulation scale.
- No container-grade isolation; the sandbox is process isolation.
- No behavioural improvement of a host agent: the 0.3.0
  four-condition evaluation (24 trials) was inconclusive under a
  ceiling effect, establishing neither benefit, harm, nor equivalence.

## 6. Citation handling for the final paper

- Prior autonomous research systems are cited generically (for example,
  "a prior autonomous research system", with version distinguished as
  template-based, tree-search, or coding-agent-orchestration variants)
  and never by product or organisation name in text, tables, captions
  or reference titles.
- Every other named system keeps its normal citation (paper or
  documentation, with access date for documentation).
- Reference entries inherited from the 0.3.0 archive must be re-checked
  against this rule before reuse; see `paper/archive/0.3.0/ARCHIVE_NOTE.md`.
