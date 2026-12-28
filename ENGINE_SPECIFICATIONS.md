# Engine Specifications

40 logical engines were the 0.1.0 minimum planning scope (41 with
hardware intelligence); **0.2.0 (Phase II) ships 50 engines / 202 tools**
consolidated into shared implementations where they overlap. Every engine must expose real,
discoverable, executable tools. Engines needing language-based scientific
judgment support host-agent participation; none embeds a mandatory
autonomous reasoning agent, and none is a renamed prompt wrapper.
Implementation status per engine: `REQUIREMENTS_TRACEABILITY.json`
(`implemented-pending-verification` until core tests pass).

## Research and Discovery

### E01 Research Discovery Engine

Multi-source scholarly search via replaceable adapters. Implemented adapters: OpenAlex, Crossref, Semantic Scholar, arXiv, PubMed, Europe PMC, Unpaywall, federated search and live multi-source retraction checking (network only with explicit permission; OpenAlex/Semantic Scholar live success is unproven — HTTP 429 on shared keyless budgets in live validation, and Unpaywall live behaviour is unproven pending a caller contact email; see `KNOWN_LIMITATIONS.md` and `LITERATURE_PROVENANCE_1_0_REPORT.md`). Zenodo/OpenAIRE remain candidate adapters, not implemented tools. Deduplication and metadata normalization are local tools.

### E02 Literature Review Engine

Screening support with PRISMA-2020 flow counts, inclusion/exclusion bookkeeping, chronology and topic mapping.

### E03 Citation Intelligence Engine

Citation graph traversal, reference expansion, DOI validation, retraction-signal checks from provider metadata.

### E04 Semantic Search Engine

Lexical TF-IDF/BM25 core; embedding/ANN only via optional adapters (FAISS/Qdrant/LanceDB). No mandatory embedding model.

### E05 Research Gap Engine

Keyword/concept co-occurrence and coverage analysis over a corpus; gaps are hypotheses for the host agent, never conclusions.

## Knowledge and Evidence

### E06 Knowledge Graph Engine

Typed entities/relations (sources, claims, concepts, hypotheses, experiments) with path queries; JSON-LD export.

### E07 Evidence Engine

Claim-evidence store: supporting/contradicting links, verification status, source locations, limitations.

### E08 Fact Verification Engine

Citation validity, unsupported-claim detection, source-quality signals; automated checks labelled as such.

### E09 Contradiction Engine

Polarity/stance conflict detection across claims and findings; contradictions preserved, never averaged away.

### E10 Knowledge Synthesis Engine

Extractive, provenance-linked synthesis scaffolding; interpretive synthesis remains host-agent work.

## Scientific Reasoning Support

### E11 Hypothesis Engine

Hypothesis registry with assumptions, predictions, falsification criteria, and test linkage.

### E12 Causal Inference Engine

Effect estimation instruments with explicit identification assumptions: difference-in-means, DAG d-separation, adjustment sets, propensity scores, AIPW, instrumental variables, difference-in-differences, sensitivity bounds (Phase II). DoWhy/EconML remain adapter candidates, not dependencies.

### E13 Logic Engine

Propositional logic: truth tables, bounded SAT, proof-step checking; external provers via adapters.

### E14 First Principles Engine

Structured decomposition: quantities, constraints, conservation/dimensional checks, assumption registry.

### E15 Uncertainty Engine

Error propagation and Monte Carlo uncertainty quantification with distributions and seeds recorded.

## Mathematics and Computing

### E16 Symbolic Mathematics Engine

Exact algebra/calculus via optional SymPy; honest capability-unavailable without it; never fake exactness numerically.

### E17 Numerical Computing Engine

Integration, differentiation, root finding, linear algebra, interpolation with tolerances and convergence reporting.

### E18 Optimization Engine

Grid/random/Nelder-Mead/gradient/evolutionary methods, Pareto fronts; solver parameters exposed.

### E19 Statistics Engine

Descriptive/inferential statistics, hypothesis tests, regression, bootstrap, Beta-Binomial Bayesian updates.

### E20 Formal Verification Engine

Propositional verification core; Lean/Z3/cvc5 external adapter path; proof status never overstated.

## Experiments and Simulation

### E21 Experiment Design Engine

Factorial designs, Latin hypercube, parameter sweeps, controls/comparisons, randomization/blocking, power/sample-size analysis (`sia.stats.power_analysis`), replication power.

### E22 Experiment Execution Engine

Isolated, resource-limited, cancellable, checkpointed runs with full experiment records.

### E23 Simulation Engine

ODE (RK4), discrete-event queues, Monte Carlo, agent-based scaffolding; model validity is the scientist's.

### E24 Sensitivity Analysis Engine

One-at-a-time perturbation and ranking; Sobol global sensitivity indices added in Phase II (`sia.sensitivity.sobol`).

### E25 Reproducibility Engine

Manifests, environment capture, seed tracking, artifact hashing, reproduction reports, PROV/RO-Crate export.

## Data and Engineering

### E26 Data Processing Engine

CSV/tabular profiling and cleaning with explicit transformations recorded.

### E27 Scientific Code Engine

AST-based code analysis (complexity, structure) and sandboxed execution support.

### E28 Algorithm Analysis Engine

Empirical complexity measurement and asymptotic comparison against baselines.

### E29 Benchmark Engine

Repeatable benchmark runner with timing/memory/failure reporting; results never fabricated.

### E30 Scientific Visualization Engine

Dependency-free SVG charts core; Matplotlib/Plotly optional adapters; figures carry data provenance.

## Innovation and Discovery

### E31 Innovation Engine

Assumption analysis, alternative explanations, counterexample search, novelty-assessment bookkeeping.

### E32 Cross-Domain Discovery Engine

Concept/analogy mapping across domain packs via the knowledge graph; analogies labelled as hypotheses.

### E33 Algorithm Discovery Engine

Evaluator-guided evolutionary program/expression search (FunSearch/AlphaEvolve pattern, host-controlled), negative results preserved.

### E34 Technology Discovery Engine

Search over the technology registry and source adapters; selection justification required.

### E35 Design Space Exploration Engine

Bounded multi-objective exploration with Pareto analysis and constraint handling.

## Validation and Publication

### E36 Peer Review Engine

Structured review checklists and automated consistency checks; expert judgment explicitly separated.

### E37 Research Integrity Engine

Invalid-citation, unsupported-claim, retraction, and provenance-completeness checks.

### E38 Scientific Writing Engine

Structure/abstract/report scaffolding with claim-evidence linkage; prose judgment stays with the host agent.

### E39 Research Documentation Engine

Documentation generation from registries/manifests so docs cannot silently drift from implementation.

### E40 Artifact Management Engine

Content-addressed artifact store, integrity verification, export/import with hashes.

## Phase II engines (E41-E50, 0.2.0)

The registry (`schemas/tool-registry.json`, regenerated from
`SiaLab().registry`) is the authoritative engine/tool list; counts:
50 engines, 202 tools, every engine with at least one real tool.

### E41 Meta-Analysis Engine
Pooling (fixed/random effects, Hartung-Knapp), heterogeneity,
forest/funnel plots, meta-regression, leave-one-out, subgroups.

### E42 Time-Series Engine
Decomposition, stationarity, autocorrelation, forecasting,
change-points, cross-validation; assumptions returned in output.

### E43 Research Task Engine
Task contracts, rubrics, validation — bookkeeping for host-agent work,
never autonomous task execution.

### E44 Evaluator Engine
Evaluator registration/validation, baseline comparison; exact
evaluators preferred, scores never fabricated.

### E45 Sealed Evaluation Engine
Sealed splits/final evaluation with access records and hash
verification, so final evaluation cannot quietly leak into tuning.

### E46 Ablation Engine
Ablation planning/analysis, factorial analysis, replication,
generalization gap.

### E47 Campaign Engine
Campaign manifests (validated as execution graphs), checkpoints,
budgets, progress, failure recovery.

### E48 Inspector Engine
Run inspection and HTML report of recorded executions.

### E49 Security Hardening Engine
Secret scan, dependency audit, prompt-injection screen, artifact
integrity, sandbox audit probes.

### E50 Hardware Intelligence (extended)
Extended discovery, workload estimation, fit/budget/parallel
planning, sandbox profiling. Still no GPU validation claim.

Existing engines also gained Phase II tools (causal DAG/propensity/
AIPW/IV/DiD, Semantic Scholar retrieval, publishing/review tools,
SMT-LIB/Lean adapters, power/sample-size, calibration, posterior
predictive checks); see the registry snapshot for the full list.
