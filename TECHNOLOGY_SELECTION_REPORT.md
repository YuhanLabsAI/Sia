# Technology Selection Report

Selection rule: **zero mandatory paid or third-party dependencies.** Core =
Python standard library. Everything else is optional (detected at runtime),
an explicit-permission adapter, an interop/export target, not-yet, or
rejected-as-dependency. Full per-technology record (official source,
repository, verified licence, maintenance, CPU/GPU, limitations,
justification): `TECHNOLOGY_REGISTRY.json` (checked 2026-12-28; entries
marked unverified must not be bundled).

## Selected optional
NumPy (BSD-3), SciPy (BSD-3), SymPy (BSD-3) — permissive, mature, already
present on the build host; each core tool keeps a stdlib path or honest
capability-unavailable. Matplotlib (PSF-based) is an optional figure
adapter candidate; core visualization is dependency-free SVG.

## Adapter candidates (explicit permission, terms encoded)
Scholarly sources OpenAlex (CC0 metadata), Crossref (metadata largely
CC0/factual; abstracts publisher-owned), Semantic Scholar (attribution,
non-commercial data terms), arXiv (CC0 metadata, per-paper full-text
licence, 3s etiquette), PubMed, Europe PMC, Zenodo, OpenAIRE; document
intelligence GROBID (Apache-2.0) and Docling (MIT, models separate);
provers Lean (Apache-2.0), Z3 (MIT), cvc5 (BSD-3); PySR (Apache-2.0, Julia
runtime) for symbolic regression.

## Not yet (candidate, measure first)
JAX, Numba, CuPy, PyTorch, scikit-learn, CVXPY, OR-Tools, Optuna,
Nevergrad, statsmodels, PyMC, ArviZ, DoWhy, EconML, Polars, Pandas, DuckDB,
Arrow/Parquet, NetworkX, RDFLib, Jena, FAISS, Qdrant, LanceDB, Pyserini and
Tantivy (licence unverified in this pass), SimPy, FiPy (licence unverified),
Diffrax, Dask, Ray, MPI, MLflow, DVC, Nix, OCI, Plotly, ParaView. GPU
stacks additionally require GPU hardware validation — none exists on the
build host, so no compatibility is claimed.

## Rejected as dependencies (copyleft vs Apache-2.0 core)
SageMath (GPL), DEAP (LGPL-3.0), PyMuPDF (AGPL-3.0/commercial),
OpenModelica (AGPL/OSMC-PL), FEniCSx (LGPL-3.0). Sia is Apache-2.0
(public, YuhanLabsAI/Sia); these may only ever be user-installed
external processes, never bundled, unless a legal review says otherwise.
(Historical: this section originally cited the then-pending licence.)

## Evaluated upstream (Phase II)
Sia's discovery instruments (`agentic-scientist` 0.1.0, Apache-2.0, commit
``) was audited as a source of
instrument concepts, not as a dependency: autonomous pipeline, yolo
agent launching, internal LLM, mandatory Docker/Slurm/Hydra rejected;
task-contract, evaluation-evidence, ledger, and claims-grounding
instruments adopted as Sia-native designs. See
`the design documentation` and
`the design documentation`. Its Python dependencies (pandas,
hydra-core, fastapi, scholarly, bibtexparser, …) are not adopted as
mandatory; BibTeX handling is planned as a stdlib instrument.

## Adopted standards
W3C PROV, RO-Crate, CSL data model, FAIR design goals, PRISMA 2020
reporting, JSON Schema, OpenAPI, MCP. Standards alignment is tested, not
assumed; profile conformance claims require conformance tests.
