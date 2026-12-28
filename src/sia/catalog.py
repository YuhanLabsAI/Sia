"""The Sia catalog: 50 engines and 210 tools (1.0.0) with real,
discoverable, executable tools. Overlapping implementations are consolidated;
every capability below is implemented, none is a renamed prompt."""
from __future__ import annotations

from . import compute as C
from . import research as R
from . import experiments as E
from .sandbox import sandbox_tool
from .registry import Registry, EngineSpec, ToolSpec
from .errors import ValidationError

ENGINES = [
    ("research_discovery", "Research Discovery Engine", "discovery"),
    ("literature_review", "Literature Review Engine", "discovery"),
    ("citation_intelligence", "Citation Intelligence Engine", "discovery"),
    ("semantic_search", "Semantic Search Engine", "discovery"),
    ("research_gap", "Research Gap Engine", "discovery"),
    ("knowledge_graph", "Knowledge Graph Engine", "knowledge"),
    ("evidence", "Evidence Engine", "knowledge"),
    ("fact_verification", "Fact Verification Engine", "knowledge"),
    ("contradiction", "Contradiction Engine", "knowledge"),
    ("knowledge_synthesis", "Knowledge Synthesis Engine", "knowledge"),
    ("hypothesis", "Hypothesis Engine", "reasoning"),
    ("causal_inference", "Causal Inference Engine", "reasoning"),
    ("logic", "Logic Engine", "reasoning"),
    ("first_principles", "First Principles Engine", "reasoning"),
    ("uncertainty", "Uncertainty Engine", "reasoning"),
    ("symbolic_mathematics", "Symbolic Mathematics Engine", "mathematics"),
    ("numerical_computing", "Numerical Computing Engine", "mathematics"),
    ("optimization", "Optimization Engine", "mathematics"),
    ("statistics", "Statistics Engine", "mathematics"),
    ("formal_verification", "Formal Verification Engine", "mathematics"),
    ("experiment_design", "Experiment Design Engine", "experiments"),
    ("experiment_execution", "Experiment Execution Engine", "experiments"),
    ("simulation", "Simulation Engine", "experiments"),
    ("sensitivity_analysis", "Sensitivity Analysis Engine", "experiments"),
    ("reproducibility", "Reproducibility Engine", "experiments"),
    ("data_processing", "Data Processing Engine", "engineering"),
    ("scientific_code", "Scientific Code Engine", "engineering"),
    ("algorithm_analysis", "Algorithm Analysis Engine", "engineering"),
    ("benchmark", "Benchmark Engine", "engineering"),
    ("scientific_visualization", "Scientific Visualization Engine", "engineering"),
    ("innovation", "Innovation Engine", "innovation"),
    ("cross_domain_discovery", "Cross-Domain Discovery Engine", "innovation"),
    ("algorithm_discovery", "Algorithm Discovery Engine", "innovation"),
    ("technology_discovery", "Technology Discovery Engine", "innovation"),
    ("design_space_exploration", "Design Space Exploration Engine", "innovation"),
    ("peer_review", "Peer Review Engine", "validation"),
    ("research_integrity", "Research Integrity Engine", "validation"),
    ("scientific_writing", "Scientific Writing Engine", "validation"),
    ("research_documentation", "Research Documentation Engine", "validation"),
    ("artifact_management", "Artifact Management Engine", "validation"),
    ("hardware_intelligence", "Hardware Intelligence Engine", "infrastructure"),
]

_PURPOSES = {
    "research_discovery": "Search legitimate scholarly sources via replaceable adapters (OpenAlex, Crossref, arXiv, Semantic Scholar, PubMed, Europe PMC, Unpaywall).",
    "literature_review": "Deduplicate, screen (PRISMA) and chronologically organize literature.",
    "citation_intelligence": "Traverse citation graphs and compute citation metrics.",
    "semantic_search": "Rank local documents by relevance (TF-IDF lexical baseline; no mandatory embedding model).",
    "research_gap": "Detect candidate research gaps from keyword co-occurrence absence.",
    "knowledge_graph": "Structured scientific knowledge graph with path queries.",
    "evidence": "Claim-evidence linking with stance, provenance and limitations.",
    "fact_verification": "Register classified claims and verify identifiers (DOI).",
    "contradiction": "Surface conflicting evidence and polarity-contradiction candidates.",
    "knowledge_synthesis": "Extractive, source-attributed synthesis of documents.",
    "hypothesis": "Hypothesis registry with predictions and falsification criteria.",
    "causal_inference": "Effect estimation with explicit identification warnings.",
    "logic": "Propositional logic: truth tables and bounded SAT.",
    "first_principles": "Structured decomposition into known/assumed/unknown.",
    "uncertainty": "Monte Carlo uncertainty propagation.",
    "symbolic_mathematics": "Exact symbolic computation (SymPy when available) and dimensional analysis.",
    "numerical_computing": "Numerical integration, differentiation, root finding, linear algebra, interpolation with error reporting.",
    "optimization": "Local, grid and evolutionary optimization.",
    "statistics": "Descriptive statistics, hypothesis tests, regression, Bayesian inference.",
    "formal_verification": "Bounded propositional proof/argument verification with counterexamples.",
    "experiment_design": "Factorial and Latin-hypercube experimental designs.",
    "experiment_execution": "Parameter sweeps, Monte Carlo experiments, sandboxed code execution.",
    "simulation": "ODE, discrete-event queue and agent-based SIR simulation.",
    "sensitivity_analysis": "One-at-a-time sensitivity and ablation deltas.",
    "reproducibility": "Experiment manifests, environment capture, artifact hashing.",
    "data_processing": "CSV profiling and cleaning.",
    "scientific_code": "AST code analysis and safe expression evaluation.",
    "algorithm_analysis": "Empirical complexity fitting from measured runtimes.",
    "benchmark": "Measured timing/memory benchmarking under stated conditions.",
    "scientific_visualization": "Dependency-free SVG scientific charts.",
    "innovation": "Transparent multi-criteria innovation scoring (agent-supplied judgments).",
    "cross_domain_discovery": "Cross-domain concept mapping by structural keyword similarity.",
    "algorithm_discovery": "Genetic-programming symbolic regression for candidate relationships.",
    "technology_discovery": "Weighted technology comparison from agent-supplied criteria.",
    "design_space_exploration": "Pareto-front analysis of design candidates.",
    "peer_review": "Structured peer-review checklist scoring.",
    "research_integrity": "Citation/claim integrity issue detection.",
    "scientific_writing": "Manuscript structure completeness checking.",
    "research_documentation": "Generate tool documentation from the live registry.",
    "artifact_management": "Artifact hashing, storage and integrity verification in workspaces.",
    "hardware_intelligence": "Hardware discovery and resource-budget assessment; no untested accelerator claims.",
}


def _obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required)}


S = {"type": "string"}; N = {"type": "number"}; I = {"type": "integer"}
B = {"type": "boolean"}; A = {"type": "array"}; O = {"type": "object"}
OUT = {"type": "object"}


def _evaluate_expression(params, ctx):
    f = C.compile_expr(params["expression"],
                       variables=tuple(params.get("variables", {})))
    return {"value": f(**{k: float(v) for k, v in
                          params.get("variables", {}).items()}),
            "expression": params["expression"]}


def _artifact_add(params, ctx):
    ws = getattr(ctx, "workspace", None) or getattr(ctx.lab, "workspace", None)
    if ws is None:
        raise ValidationError("no workspace attached; create/open one first")
    return {"artifact": ws.add_artifact(params["name"], params["content"])}


def _artifact_verify(params, ctx):
    ws = getattr(ctx, "workspace", None) or getattr(ctx.lab, "workspace", None)
    if ws is None:
        raise ValidationError("no workspace attached; create/open one first")
    return ws.verify_artifacts()


def build_registry():
    reg = Registry()
    for eid, name, cat in ENGINES:
        reg.add_engine(EngineSpec(id=eid, name=name, category=cat,
                                  purpose=_PURPOSES[eid]))

    def T(tid, engine, purpose, handler, props, required=(), perms=("compute",),
          limitations=(), basis="", network=False):
        reg.add_tool(ToolSpec(
            id=tid, engine=engine, purpose=purpose,
            input_schema=_obj(props, required), output_schema=OUT,
            handler=handler, permissions=list(perms),
            resources={"cpu": "low", "memory_mb": 256, "gpu": False,
                       "network": network, "paid_service": False},
            limitations=list(limitations),
            validation=["schema validation", "unit tests in tests/"],
            failure_conditions=["invalid input (structured validation_error)",
                                "domain errors reported explicitly"],
            scientific_basis=basis))

    net = ("compute", "network")
    # discovery
    T("sia.discovery.search_openalex", "research_discovery",
      "Search OpenAlex works metadata", R.search_openalex,
      {"query": S, "limit": I, "mailto": S, "cache_dir": S,
       "cache_ttl_s": N, "max_retries": I}, ["query"], net, network=True,
      limitations=["Requires explicit network permission",
                   "Keyless use shares a small daily budget per network (HTTP 429 until UTC midnight observed live 2026-12-28); free API key via $SIA_OPENALEX_API_KEY gets its own budget; mailto polite pool deprecated by OpenAlex Feb 2026",
                   "Live success unproven in this environment: keyless budget exhausted (see LIVE_NETWORK_VALIDATION.json)",
                   "Metadata as reported by source"])
    T("sia.discovery.search_crossref", "research_discovery",
      "Search Crossref works metadata", R.search_crossref,
      {"query": S, "limit": I, "mailto": S, "cache_dir": S,
       "cache_ttl_s": N, "max_retries": I}, ["query"], net, network=True,
      limitations=["Requires explicit network permission"])
    T("sia.discovery.search_arxiv", "research_discovery",
      "Search arXiv preprints", R.search_arxiv,
      {"query": S, "limit": I, "cache_dir": S, "cache_ttl_s": N,
       "max_retries": I},
      ["query"], net, network=True,
      limitations=["Preprints are not necessarily peer reviewed"])
    T("sia.literature.dedup", "literature_review",
      "Deduplicate sources by DOI / arXiv id / exact+fuzzy title",
      R.dedup_sources,
      {"sources": A, "fuzzy_threshold": N}, ["sources"])
    T("sia.literature.prisma", "literature_review",
      "PRISMA 2020 screening flow counts", R.prisma_screening,
      {"identified": I, "duplicates_removed": I,
       "excluded_title_abstract": I, "excluded_full_text": I}, ["identified"],
      basis="PRISMA 2020 statement flow diagram")
    T("sia.literature.chronology", "literature_review",
      "Order works chronologically with decade histogram", R.chronology,
      {"works": A}, ["works"])
    T("sia.citation.traverse", "citation_intelligence",
      "Breadth-first citation graph traversal", R.citation_traversal,
      {"edges": A, "start": S, "direction": S, "max_depth": I},
      ["edges", "start"])
    T("sia.citation.metrics", "citation_intelligence",
      "Total citations, h-index, i10-index", R.citation_metrics,
      {"papers": A}, ["papers"])
    T("sia.search.tfidf", "semantic_search",
      "TF-IDF lexical ranking over a local corpus", R.tfidf_search,
      {"documents": A, "query": S, "top_k": I}, ["documents", "query"],
      limitations=["Lexical ranking, not embedding semantics; chosen so no paid model is mandatory"],
      basis="TF-IDF (Salton & Buckley)")
    T("sia.gap.cooccurrence", "research_gap",
      "Candidate gaps from absent keyword co-occurrence", R.gap_analysis,
      {"documents": A, "min_keyword_docs": I}, ["documents"],
      limitations=["Absence in a limited corpus does not prove a field gap"])
    # knowledge / evidence
    T("sia.knowledge.add_node", "knowledge_graph", "Add a knowledge-graph node",
      R.kg_add_node, {"id": S, "kind": S, "label": S, "attributes": O},
      ["id", "kind", "label"])
    T("sia.knowledge.add_edge", "knowledge_graph", "Add a typed relation",
      R.kg_add_edge, {"from": S, "to": S, "relation": S},
      ["from", "to", "relation"])
    T("sia.knowledge.query", "knowledge_graph",
      "Node neighbors or shortest path", R.kg_query,
      {"node": S, "relation": S, "path_from": S, "path_to": S})
    T("sia.evidence.add", "evidence",
      "Link evidence (supports/contradicts/qualifies) to a claim",
      R.evidence_add,
      {"id": S, "claim_id": S, "stance": S, "description": S,
       "source_id": S, "locator": S, "limitations": A},
      ["id", "claim_id", "stance", "description"])
    T("sia.evidence.claim_report", "evidence",
      "Claim with supporting/contradicting evidence counts", R.claim_report,
      {"claim_id": S}, ["claim_id"])
    T("sia.fact.add_claim", "fact_verification",
      "Register a claim with an epistemic classification", R.claim_add,
      {"id": S, "text": S, "classification": S, "source_ids": A},
      ["id", "text", "classification"],
      limitations=["Classification is asserted by the agent; the tool enforces the taxonomy, not truth"])
    T("sia.fact.verify_doi", "fact_verification",
      "Validate DOI syntax and optionally resolve via Crossref", R.verify_doi,
      {"doi": S, "resolve": B, "expected_title": S, "expected_year": I,
       "mailto": S, "cache_dir": S, "cache_ttl_s": N, "max_retries": I},
      ["doi"])
    T("sia.contradiction.scan", "contradiction",
      "Find claims with conflicting evidence and polarity candidates",
      R.contradiction_scan, {"claims": A},
      limitations=["Polarity heuristic; candidates need agent judgment"])
    T("sia.synthesis.extractive", "knowledge_synthesis",
      "Extractive synthesis with source attribution", R.extractive_synthesis,
      {"documents": A, "top_k": I}, ["documents"],
      limitations=["Verbatim extracts only; no generated interpretation"])
    # reasoning
    T("sia.hypothesis.register", "hypothesis",
      "Register a testable hypothesis", R.hypothesis_register,
      {"id": S, "statement": S, "predictions": A,
       "falsification_criteria": A, "status": S,
       "alternative_explanations": A}, ["id", "statement"],
      basis="Popperian falsifiability criteria")
    T("sia.causal.difference_in_means", "causal_inference",
      "Difference-in-means with bootstrap CI and identification warning",
      C.causal_diff_means,
      {"treated": A, "control": A, "bootstrap": I, "seed": I},
      ["treated", "control"],
      limitations=["Causal only under random assignment/unconfoundedness"])
    T("sia.logic.truth_table", "logic", "Propositional truth table",
      C.truth_table, {"expression": S}, ["expression"],
      limitations=["Max 12 variables"])
    T("sia.logic.sat", "logic", "Bounded brute-force SAT with models",
      C.sat_solve, {"expression": S, "max_models": I}, ["expression"],
      limitations=["Max 22 variables; use Z3/cvc5 adapters beyond that"])
    T("sia.first_principles.decompose", "first_principles",
      "Known/assumed/unknown decomposition completeness check",
      R.first_principles, {"question": S, "components": A},
      ["question", "components"])
    T("sia.uncertainty.monte_carlo", "uncertainty",
      "Monte Carlo uncertainty propagation", C.uncertainty_mc,
      {"expression": S, "inputs": O, "samples": I, "seed": I},
      ["expression", "inputs"])
    # mathematics
    T("sia.symbolic.compute", "symbolic_mathematics",
      "Exact symbolic simplify/expand/factor/diff/integrate/solve/limit/series",
      C.symbolic,
      {"operation": S, "expression": S, "variable": S, "point": N, "order": I},
      ["operation", "expression"],
      limitations=["Requires optional SymPy; explicit error when absent, never a numeric substitute labelled exact"])
    T("sia.symbolic.dimensional_check", "symbolic_mathematics",
      "Dimensional consistency of sums/products/quotients",
      C.dimensional_check, {"terms": O, "operation": S}, ["terms"],
      basis="Dimensional analysis (Buckingham Pi context)")
    T("sia.numeric.integrate", "numerical_computing",
      "Composite Simpson integration with Richardson error estimate",
      C.integrate, {"expression": S, "a": N, "b": N, "n": I},
      ["expression", "a", "b"])
    T("sia.numeric.derivative", "numerical_computing",
      "Central-difference derivative with error estimate", C.derivative,
      {"expression": S, "x": N, "h": N}, ["expression", "x"])
    T("sia.numeric.root_find", "numerical_computing",
      "Bisection/Newton root finding with convergence reporting",
      C.root_find,
      {"expression": S, "method": S, "a": N, "b": N, "x0": N,
       "tol": N, "max_iter": I}, ["expression"])
    T("sia.numeric.linear_solve", "numerical_computing",
      "Linear system solve with residual and condition number",
      C.linear_solve, {"A": A, "b": A}, ["A", "b"])
    T("sia.numeric.interpolate", "numerical_computing",
      "Lagrange polynomial interpolation", C.interpolate,
      {"xs": A, "ys": A, "x": N}, ["xs", "ys", "x"],
      limitations=["Runge phenomenon at high degree"])
    T("sia.optimize.nelder_mead", "optimization",
      "Nelder-Mead local optimization", C.nelder_mead,
      {"expression": S, "variables": A, "x0": A, "step": N,
       "max_iter": I, "tol": N}, ["expression", "variables", "x0"],
      basis="Nelder & Mead (1965) simplex method")
    T("sia.optimize.grid_search", "optimization", "Exhaustive grid search",
      C.grid_search,
      {"expression": S, "variables": A, "bounds": O, "points_per_dim": I},
      ["expression", "variables", "bounds"])
    T("sia.optimize.evolutionary", "optimization",
      "Elitist evolutionary optimization (seeded)", C.evolutionary_optimize,
      {"expression": S, "variables": A, "bounds": O, "population": I,
       "generations": I, "seed": I}, ["expression", "variables", "bounds"])
    T("sia.stats.describe", "statistics",
      "Descriptive statistics with 95% mean CI", C.describe_stats,
      {"data": A}, ["data"])
    T("sia.stats.t_test", "statistics", "Welch two-sample t-test",
      C.t_test, {"a": A, "b": A}, ["a", "b"],
      basis="Welch (1947) unequal-variances t-test")
    T("sia.stats.regression", "statistics", "OLS simple linear regression",
      C.regression, {"xs": A, "ys": A}, ["xs", "ys"])
    T("sia.stats.bayesian_beta", "statistics",
      "Beta-Binomial Bayesian posterior", C.bayesian_beta,
      {"successes": I, "trials": I, "prior_alpha": N, "prior_beta": N},
      ["successes", "trials"])
    T("sia.formal.proof_check", "formal_verification",
      "Propositional argument validity check with counterexample",
      C.proof_check, {"premises": A, "conclusion": S},
      ["premises", "conclusion"],
      limitations=["Propositional only, max 20 variables; richer logics need Lean/Z3 adapters"])
    # experiments
    T("sia.experiment.factorial", "experiment_design",
      "Full factorial design", E.factorial_design, {"factors": O}, ["factors"])
    T("sia.experiment.latin_hypercube", "experiment_design",
      "Latin hypercube sampling design", E.latin_hypercube,
      {"bounds": O, "samples": I, "seed": I}, ["bounds"])
    T("sia.experiment.sweep", "experiment_execution",
      "Parameter sweep over a math expression", E.parameter_sweep,
      {"expression": S, "variables": A, "grid": O},
      ["expression", "variables", "grid"])
    T("sia.experiment.monte_carlo_pi", "experiment_execution",
      "Monte Carlo estimation experiment (pi) with standard error",
      C.monte_carlo_pi, {"samples": I, "seed": I})
    T("sia.experiment.sandbox_execute", "experiment_execution",
      "Execute Python in a resource-limited subprocess sandbox",
      sandbox_tool,
      {"code": S, "timeout_s": N, "memory_mb": I, "allow_network": B,
       "confinement": {"type": "string",
                       "enum": ["auto", "required", "none"]},
       "read_paths": A, "write_paths": A},
      ["code"], perms=("compute", "sandbox"),
      limitations=["Bubblewrap namespace confinement when available "
                   "(confinement=auto); the result always states the "
                   "confinement actually achieved -- process-only "
                   "fallback is reported, never silent",
                   "Network blocked unless explicitly allowed",
                   "Granted read/write paths are fully visible to the code"])
    T("sia.simulation.ode_rk4", "simulation",
      "ODE integration by classic RK4", C.ode_rk4,
      {"expression": S, "y0": N, "x0": N, "x_end": N, "steps": I},
      ["expression", "y0", "x_end"], basis="Runge-Kutta 4th order")
    T("sia.simulation.queue", "simulation",
      "M/M/1 discrete-event queue simulation vs theory", C.queue_simulation,
      {"arrival_rate": N, "service_rate": N, "customers": I, "seed": I},
      ["arrival_rate", "service_rate"])
    T("sia.simulation.sir", "simulation",
      "Stochastic SIR simulation, standard mass action "
      "dS/dt=-beta*S*I/N, dI/dt=beta*S*I/N-gamma*I, dR/dt=gamma*I; "
      "beta/gamma are rates per unit time (one step = one time unit), "
      "R0=beta/gamma -- do NOT pre-scale beta by 1/N",
      C.sir_simulation,
      {"beta": {"type": "number", "minimum": 0,
                "description": "Transmission rate per unit time in "
                               "incidence beta*S*I/N (frequency-"
                               "dependent mass action); R0=beta/gamma. "
                               "Not a probability, may exceed 1, and "
                               "must not be pre-scaled by 1/N."},
       "gamma": {"type": "number", "minimum": 0,
                 "description": "Recovery rate per unit time; mean "
                                "infectious period 1/gamma. Not a "
                                "probability, may exceed 1."},
       "population": {"type": "integer", "minimum": 1},
       "steps": {"type": "integer", "minimum": 0,
                 "description": "Horizon in time units (series holds "
                                "state at each integer time 0..steps, "
                                "stopping early once I=0)."},
       "seed": I,
       "initial_infected": {"type": "integer", "minimum": 0}},
      ["beta", "gamma"],
      limitations=["Complete-graph (homogeneous) mixing assumption; "
                   "network structure changes dynamics",
                   "beta/gamma are rates per unit time, not per-step "
                   "probabilities; pre-2026-12-28 beta was an "
                   "unnormalised per-contact probability, so old "
                   "inputs/results (incl. beta pre-scaled by 1/N) are "
                   "not comparable",
                   "Stochastic: small populations can go extinct even "
                   "when R0 > 1; attack rate is ever_infected_fraction "
                   "only once I reaches 0",
                   "steps * substeps capped at 5,000,000 substeps "
                   "(substeps chosen so max(beta,gamma)*h <= 0.05)"],
      basis="Kermack-McKendrick SIR, frequency-dependent mass action; "
            "final-size equation z=1-exp(-R0*z) for negligible "
            "initial infected fraction")
    T("sia.sensitivity.one_at_a_time", "sensitivity_analysis",
      "One-at-a-time central sensitivity ranking", E.sensitivity_oat,
      {"expression": S, "variables": A, "base": O, "relative_delta": N},
      ["expression", "variables", "base"])
    T("sia.sensitivity.ablation", "sensitivity_analysis",
      "Ablation deltas vs full configuration", E.ablation,
      {"full_score": N, "ablated": O}, ["full_score", "ablated"])
    T("sia.reproducibility.manifest", "reproducibility",
      "Portable experiment manifest with environment and hash",
      E.reproducibility_manifest,
      {"experiment_id": S, "objective": S, "hypothesis": S,
       "parameters": O, "seed": I, "inputs": A}, ["experiment_id"])
    T("sia.reproducibility.environment", "reproducibility",
      "Capture Python/platform/backend environment", E.environment_capture, {})
    # engineering
    T("sia.data.csv_profile", "data_processing",
      "Profile CSV columns (missing, unique, numeric stats)", E.csv_profile,
      {"csv_text": S}, ["csv_text"])
    T("sia.data.csv_clean", "data_processing",
      "Trim whitespace and drop duplicate CSV rows", E.csv_clean,
      {"csv_text": S, "drop_duplicates": B}, ["csv_text"])
    T("sia.code.analyze", "scientific_code",
      "AST analysis: functions, cyclomatic complexity, imports",
      E.code_analysis, {"code": S}, ["code"])
    T("sia.code.evaluate", "scientific_code",
      "Safely evaluate a whitelisted math expression", _evaluate_expression,
      {"expression": S, "variables": O}, ["expression"])
    T("sia.algorithm.complexity_fit", "algorithm_analysis",
      "Empirical complexity exponent from measured runtimes",
      E.complexity_fit, {"sizes": A, "times": A}, ["sizes", "times"],
      limitations=["Empirical fit, not asymptotic proof"])
    T("sia.benchmark.run", "benchmark",
      "Measured timing/memory benchmark of an expression kernel",
      E.benchmark_run, {"expression": S, "sizes": A, "repeats": I},
      ["expression"])
    T("sia.visualization.svg_chart", "scientific_visualization",
      "Dependency-free SVG line chart", E.svg_chart,
      {"xs": A, "ys": A, "title": S}, ["xs", "ys"])
    # innovation
    T("sia.innovation.score", "innovation",
      "Transparent weighted multi-criteria scoring", E.innovation_score,
      {"criteria": O}, ["criteria"],
      limitations=["Scores are agent judgments; novelty not established"])
    T("sia.cross_domain.map", "cross_domain_discovery",
      "Cross-domain concept mapping by keyword Jaccard", R.cross_domain_map,
      {"domain_a": A, "domain_b": A, "top_k": I}, ["domain_a", "domain_b"])
    T("sia.algorithm_discovery.symbolic_regression", "algorithm_discovery",
      "Genetic-programming symbolic regression", C.symbolic_regression,
      {"xs": A, "ys": A, "population": I, "generations": I, "seed": I},
      ["xs", "ys"],
      limitations=["Candidate relationship only; no novelty/causality claim"],
      basis="Genetic programming (Koza); symbolic regression cf. PySR/AI Feynman literature")
    T("sia.technology.compare", "technology_discovery",
      "Weighted technology comparison", E.technology_compare,
      {"technologies": A, "weights": O}, ["technologies", "weights"])
    T("sia.design_space.pareto", "design_space_exploration",
      "Pareto front of multi-objective candidates", C.pareto_front,
      {"points": A}, ["points"])
    # validation / publication
    T("sia.peer_review.checklist", "peer_review",
      "Structured peer-review checklist scoring", E.peer_review_checklist,
      {"checks": O}, ["checks"])
    T("sia.integrity.check", "research_integrity",
      "Detect unverifiable/retracted references and unsupported claims",
      E.integrity_check, {"references": A, "claims": A})
    T("sia.writing.structure_check", "scientific_writing",
      "Manuscript section completeness and word counts",
      E.writing_structure_check,
      {"sections": O, "required_sections": A}, ["sections"])
    T("sia.documentation.generate", "research_documentation",
      "Generate Markdown tool reference from the live registry",
      E.documentation_generate, {})
    T("sia.artifact.hash", "artifact_management",
      "SHA-256 hash of artifact content", E.hash_artifact,
      {"content": S}, ["content"])
    T("sia.artifact.add", "artifact_management",
      "Store an artifact in the attached workspace with hash",
      _artifact_add, {"name": S, "content": S}, ["name", "content"],
      perms=("compute", "filesystem:workspace"))
    T("sia.artifact.verify", "artifact_management",
      "Verify workspace artifact integrity hashes", _artifact_verify, {},
      perms=("compute", "filesystem:workspace"))
    # hardware
    T("sia.hardware.discover", "hardware_intelligence",
      "Discover CPU/RAM/GPU/backends honestly", E.hardware_discovery, {})
    T("sia.hardware.resource_budget", "hardware_intelligence",
      "Assess a resource budget against detected hardware",
      E.resource_budget, {"memory_mb": I, "cpu_cores": I})
    # Phase II extension modules: each exposes register(reg, T, types) and
    # adds its own engines/tools without touching this file. Missing modules
    # are skipped so partial installs degrade gracefully.
    import importlib
    for _mod_name in ("phase2_stats", "phase2_discovery", "phase2_publishing",
                      "phase2_infra", "literature", "provenance"):
        try:
            _mod = importlib.import_module(f".{_mod_name}", __package__)
        except ImportError:
            continue
        _mod.register(reg, T, {"S": S, "I": I, "N": N, "B": B, "A": A, "O": O})
    return reg
