<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo/sia-logo-on-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/logo/sia-logo-on-light.svg">
  <img src="assets/logo/sia-logo-on-light.svg" alt="Sia Research Lab logo" width="160" height="160">
</picture>

<h1>Sia Research Lab</h1>

**Sia is the laboratory. The agent is the scientist.**

[![CI](https://github.com/YuhanLabsAI/Sia/actions/workflows/ci.yml/badge.svg)](https://github.com/YuhanLabsAI/Sia/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-black.svg)](LICENSE)
[![Version: 0.3.0](https://img.shields.io/badge/version-0.3.0-black.svg)](CHANGELOG.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-black.svg)](pyproject.toml)

[Documentation](docs/index.md) · [Getting started](docs/getting-started.md) · [Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

</div>

Sia is a comprehensive scientific laboratory that any compatible AI agent
can install, understand, control, operate, and extend: 50 logical research
engines, 202 real executable tools, the versioned Sia Research Protocol (SRP,
23 operations), 37 skills, 29 prompts, 16 domain packs, persistent research
workspaces,
evidence and provenance infrastructure, and universal interfaces (Python
SDK, CLI, MCP server, REST/OpenAPI, JSON Schema contracts).

Sia is **not** an autonomous agent, chatbot, multi-agent framework, model
wrapper, conventional RAG application, or predefined research pipeline. The
host agent remains the researcher and decision-maker; Sia provides the
instruments. No internal language model is required, and core functionality
requires **zero paid services**: the core is Python standard library only,
with NumPy/SciPy/SymPy as optional accelerators when already available.

## Architecture

<div align="center">
<img src="assets/architecture.svg" alt="Sia architecture: host agent over universal interfaces and the Sia Research Protocol, above engines, tools, skills, workspaces, and provenance" width="900">
</div>

## Status (honest)

- Release **0.3.0** (Phase III), 2026-12-28:
  https://github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0. Not published
  to PyPI; install from this repository (below). The SRP wire protocol
  version remains **1.0** — Phase II added tools, not protocol
  operations, Phase III validated and hardened them, and 0.1.0/0.2.0
  workspaces/graphs remain compatible.
- Repository: https://github.com/YuhanLabsAI/Sia — public, under the
  Yuhan Labs organization.
- **License: Apache-2.0** (Yusuf Hany / Yuhan Labs), decided 2026-12-28.
  See `LICENSE`, `NOTICE`, and `LICENSE_AUDIT.md`.
- Verified at Phase II integration (2026-12-28): 50 engines / 202 tools /
  23 SRP operations, consistent across SDK, CLI, MCP, REST/OpenAPI and
  `schemas/tool-registry.json`; full unittest suite green (see
  `the release documentation` for the exact count and evidence);
  live network validation in `LIVE_NETWORK_VALIDATION.json` (Crossref,
  arXiv and Semantic Scholar answered; OpenAlex returned persistent
  HTTP 429 — the adapter now supports the polite pool and
  Retry-After/backoff, but a successful live OpenAlex call is still
  unproven). Status detail: `REQUIREMENTS_TRACEABILITY.json`,
  `IMPLEMENTATION_BACKLOG.json`, and `KNOWN_LIMITATIONS.md` — read the
  limitations before relying on any capability. Skills are not yet
  behaviourally evaluated with a host agent.
- GPU backends are **not validated**: the build host has no GPU, and Sia
  makes no CUDA/ROCm/Metal compatibility claim.

## Phase II capabilities (0.2.0)

Phase II grew Sia from 41 engines / 73 tools to **50 engines / 202 tools**
as agent-controlled instruments (no autonomous pipeline, no internal LLM):

- **Statistics & inference:** meta-analysis pooling/heterogeneity/forest
  and funnel plots, meta-regression, leave-one-out, subgroup analysis;
  power/sample-size, effect sizes, multiple-comparison correction,
  calibration, posterior predictive checks; causal DAG d-separation,
  adjustment sets, propensity, AIPW, instrumental variables,
  difference-in-differences, sensitivity bounds; time-series
  decomposition, stationarity, autocorrelation, forecasting,
  change-points; Sobol global sensitivity.
- **Discovery & investigation:** research-task contracts and rubrics,
  evaluator registration/validation, sealed final evaluation, candidate
  trees with UCB ranking, novelty checks, negative-results and
  research-memory bookkeeping, ablation/factorial analysis, replication,
  campaign manifests/checkpoints/budgets, run inspector.
- **Publishing & review:** manuscript scaffolding, BibTeX
  parse/generate, bibliography and citation audits, claim-evidence
  audits, tables/figures, Markdown/LaTeX/HTML/PDF export,
  reproducibility appendix; deterministic review checklists (statistical,
  methodological, reporting-guideline, limitation, reproducibility) —
  explicitly not expert peer review, no editorial decision.
- **Retrieval & formal:** Semantic Scholar adapter, hybrid ranking,
  citation-graph exploration, retraction checks, rate-limit policy;
  SMT-LIB generate/validate/solve and Lean checking via optional
  external solvers (structured `unavailable` when absent).
- **Hardware & security:** extended hardware discovery, workload/fit/
  budget/parallel planning, sandbox profiling; secret scan, dependency
  audit, prompt-injection screen, artifact integrity, sandbox audit —
  plus a hardened sandbox (see `SECURITY_VALIDATION_REPORT.md`).

Research-task contracts, rubric evaluators, sealed final evaluation,
ablations, campaigns, ledgers and run inspection are native Sia
instruments, operated by the host agent under its control; Sia has no
autonomous pipeline and no internal model. These instruments implement
concepts also described in prior published work (see `NOTICE` for
attribution); no third-party code is copied or bundled.

## Install (local)

```bash
git clone https://github.com/YuhanLabsAI/Sia.git
cd Sia
python3 -m pip install -e .          # core: stdlib only, zero paid services
python3 -m pip install -e ".[all]"   # optional: numpy, scipy, sympy
sia capabilities                     # verify: 50 engines, 202 tools
```

Requires Python >= 3.10 (see `pyproject.toml`; distribution name
`sia-research`, import package `sia`, CLI command `sia`). Optional
dependency groups: `numeric` (NumPy/SciPy), `symbolic` (SymPy), `all`.
Not on PyPI — do not `pip install sia-research` expecting this project.
An optional CPU-only `Dockerfile` is provided for hosts that prefer a
container; Docker is never required.

### Upgrading from 0.1.0 or 0.2.0

```bash
git pull
python3 -m pip install -e . --upgrade
sia capabilities   # version 0.3.0, protocol_version still 1.0
```

Backward compatible: SRP stays at 23 operations / protocol_version 1.0,
existing tool ids, workspaces and execution graphs keep working; Phase II
capabilities arrive as new tools. One behaviour change: the OpenAlex
adapter now retries HTTP 429/5xx with Retry-After/backoff and accepts a
polite-pool contact email (`mailto` parameter or `SIA_OPENALEX_MAILTO`
environment variable). See `CHANGELOG.md`.

## Use

CLI (discover first, then invoke; exact subcommands via `sia --help`):

```bash
sia --help
sia capabilities        # discover engines/tools/skills/prompts/resources
sia engines
sia tools
sia invoke <tool-id> --params '{"...": "..."}'
```

Python SDK:

```python
from sia import SiaLab
lab = SiaLab()
print(lab.capabilities())
envelope = lab.invoke("<tool-id>", {...})  # envelope["result"] + provenance
```

MCP server (stdio, JSON-RPC; tools/resources/prompts for MCP hosts):

```bash
sia mcp
```

REST API (local only by default; see OpenAPI contract in the package):

```bash
sia serve --host 127.0.0.1 --port 8765
```

SRP operations (`sia.capabilities.list`, `sia.tools.invoke`,
`sia.graph.execute`, `sia.evidence.query`, ...) are specified in
`PROTOCOL_SPECIFICATION.md` and are the stable machine-readable contract
under every interface.

## Documentation map

- `AGENTS.md` / `SKILL.md` — host-agent operating model (read first).
- `MASTER_SPECIFICATION.md` — the 32-section directive mapped to delivery.
- `ENGINEERING_ARCHITECTURE.md`, `ENGINE_SPECIFICATIONS.md`,
  `PROTOCOL_SPECIFICATION.md`, `DATA_ARCHITECTURE.md`,
  `SECURITY_ARCHITECTURE.md`, `INTEGRATION_ARCHITECTURE.md`,
  `AGENT_INTEGRATION.md`.
- `SCIENTIFIC_RESEARCH_REGISTRY.json`, `TECHNOLOGY_REGISTRY.json`,
  `ALGORITHM_REGISTRY.json`, `MATHEMATICAL_FOUNDATIONS.md`,
  `COMPETITIVE_ANALYSIS.md`, `TECHNOLOGY_SELECTION_REPORT.md`,
  `LICENSE_AUDIT.md`, `RESEARCH_GAPS.md`.
- `QUALITY_AND_BENCHMARKS.md`, `KNOWN_LIMITATIONS.md`,
  `REQUIREMENTS_TRACEABILITY.json`, `IMPLEMENTATION_BACKLOG.json`,
  `ARCHITECTURAL_DECISION_RECORDS/`, `docs/`.
- Phase II: `the project specification` (provenance),
  `the design documentation`, `the design documentation`,
  `LIVE_NETWORK_VALIDATION.json`, `SECURITY_VALIDATION_REPORT.md`,
  `REPRODUCIBILITY_REPORT.md`, `the release documentation`.

## Principles

Agent-agnostic, model-agnostic, provider-agnostic, domain-agnostic,
modular, composable, local-first, evidence-driven, reproducible,
resource-aware, secure, interoperable, independently installable. Workflows
are optional templates; the host agent's judgment is never overridden.

## Community

- [Contributing](CONTRIBUTING.md) — how to propose changes.
- [Code of Conduct](CODE_OF_CONDUCT.md) — how we treat each other.
- [Security](SECURITY.md) — how to report a vulnerability.
- Issues and pull requests use the templates in `.github/`; please fill
  them in so reports are reproducible.

Licensed under [Apache-2.0](LICENSE). Copyright Yusuf Hany / Yuhan Labs;
see `NOTICE`.

## Citation

If you use Sia in research, please cite it using the metadata in
[`CITATION.cff`](CITATION.cff) (GitHub renders a "Cite this repository"
button from that file):

> Yuhan Labs (2026). *Sia Research Lab* (Version 0.3.0) [Computer
> software]. https://github.com/YuhanLabsAI/Sia
