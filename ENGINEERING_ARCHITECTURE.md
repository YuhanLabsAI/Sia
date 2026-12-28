# Engineering Architecture

## Layers (modular monolith, no microservices)

Core infrastructure; SRP protocol layer; capability/tool/engine registries;
execution runtime; agent-controlled orchestrator (execution graphs);
scientific computing; resource management and hardware discovery; sandbox;
workspace management; knowledge/evidence/provenance; experiment and artifact
management; validation; provider and external-tool adapters; plugin
infrastructure; skills and prompt infrastructure; domain packs; security
and permissions; integration interfaces (SDK/CLI/MCP/REST).

## Decisions that shape everything

- **Stdlib-first core.** Mandatory dependencies: none beyond Python >= 3.10
  standard library. NumPy/SciPy/SymPy are detected at runtime and used only
  as optional accelerators; every core tool has a stdlib path or reports
  `capability-unavailable` honestly. See ADR-0001.
- **Agent-operated.** No internal LLM, no autonomous director, no mandatory
  pipeline. The orchestrator executes agent-defined graphs only. ADR-0002.
- **SRP over JSON.** One versioned, machine-readable operation contract
  under SDK/CLI/MCP/REST so every interface exposes identical semantics.
  ADR-0003.
- **Local-first persistence.** Workspaces are portable directories of JSON/
  JSONL + artifacts with SHA-256 hashes; export as RO-Crate with PROV
  provenance. No server or cloud account required.
- **Adapters at the edge.** Scholarly sources, provers, GPU stacks, and
  heavy libraries sit behind explicit-permission adapters with rate-limit,
  licence, and rights handling. ADR-0005.

## Execution model

The host agent builds a DAG of tool nodes (parameters, dependencies,
conditional branches, bounded iteration), executes independent nodes in
parallel within resource budgets, inspects intermediate results, modifies
pending nodes, and may pause/cancel/resume with checkpointing. Artifact
passing is by content hash. Every execution records provenance metadata:
tool id+version, inputs hash, parameters, seed, environment, hardware,
timing, status, and failure information.

## Hardware intelligence

`sia.resources.inspect` reports CPU architecture/cores, memory, GPU devices
(none on the build host — no GPU claim is made), acceleration backends,
storage, OS capabilities, installed scientific libraries, and execution
environments. Scheduling is resource-aware: configurable budgets, caching,
artifact deduplication, incremental computation, checkpoint/recovery.
Optimization follows measurement: bottlenecks first, before/after
benchmarks recorded, correctness never traded for speed.

## Repository layout

Actual 0.2.0 layout (consolidated modules, not one directory per
concern): `src/sia/` contains `catalog.py` (engine/tool registration),
`registry.py`, `lab.py` (SDK + SRP dispatch), `protocol.py`,
`orchestrator.py`, `compute.py`, `research.py`, `experiments.py`,
`workspace.py`, `sandbox.py`, `mcp.py`, `api.py`, `cli.py`, and the
Phase II modules `phase2_stats.py`, `phase2_discovery.py`,
`phase2_publishing.py`, `phase2_infra.py`. Repository root also holds
`skills/` (37), `prompts/` (29), `domain-packs/` (16), `instructions/`,
`scientific-methods/`, `schemas/`, `workflows/`, `benchmarks/`,
`evaluation/`, `demonstrations/`, `datasets/`, `examples/`, `tests/`,
`docs/`, `assets/`, and `.github/`. Empty placeholder modules are
forbidden; a directory exists only with functional content or is
documented as not-yet-created in the backlog.

## Failure handling

Structured errors with codes (invalid-input, capability-unavailable,
permission-required, resource-exhausted, timeout, cancelled, internal),
schema validation on every tool boundary, capability negotiation and
version compatibility in SRP, progress reporting, and safe failure: a
failed node never fabricates a result and never silently skips dependents.

## Phase II modules (0.2.0)

Phase II added four instrument modules behind the same registry/SRP
contract — no new protocol operations, no autonomous pipeline, no
internal LLM:

- `src/sia/phase2_stats.py` — statistics, meta-analysis, causal
  inference, time series, Sobol sensitivity, experiment design.
  Stdlib-first; SciPy used only where strictly more exact
  (noncentral-t power); backend and approximations stated per result.
- `src/sia/phase2_discovery.py` — research-task contracts, evaluators,
  sealed evaluation, candidate trees/UCB, ablation/replication,
  evidence audit, post-hoc analysis, campaigns, inspector. Stateless
  params-in/results-out: registries and campaign state are explicit
  JSON-able objects the host agent owns.
- `src/sia/phase2_publishing.py` — publishing toolkit (BibTeX,
  citation/claim-evidence audits, Markdown/LaTeX/HTML/PDF export) and
  deterministic review checklists (never expert peer review, no
  editorial decision).
- `src/sia/phase2_infra.py` — retrieval adapters with Retry-After/
  backoff and provenance, formal/symbolic adapters (SMT-LIB, Lean;
  structured `unavailable` when solvers are absent), hardware
  intelligence, security hardening tools.

Packaging (0.2.0): sdist/wheel built locally from `pyproject.toml`
(setuptools; distribution `sia-research`), optional dependency groups
`numeric`/`symbolic`/`all`, optional CPU-only `Dockerfile` (Docker
never required). Not published to PyPI.
