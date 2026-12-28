# Changelog

## Unreleased

- SIR parameterisation fix (2026-12-28, local; not yet released):
  `sia.simulation.sir` beta/gamma are now textbook rates per unit
  time with standard mass action dS/dt=-beta*S*I/N and R0=beta/gamma
  (one step = one time unit; rates may exceed 1; do not pre-scale
  beta by 1/N). Previously beta was an unnormalised per-contact
  probability, so R0=0.5 inputs infected ~the whole population
  (Phase III phys-02 finding). Breaking for anyone who pre-scaled
  beta by 1/N: un-scale it. Regression test vs the final-size
  equation (R0=3 attack rate ~94.05%; R0=0.5 dies out) in
  `tests/test_sia.py`; schema snapshot regenerated from the live
  registry (also syncing previously stale OpenAlex/dedup/meta
  entries). No version bump, no tool id or SRP change.
- Professional-cleanliness audit (2026-12-28, local; not yet released):
  engine/tool spec versions unified at 0.2.0 in the registry and
  `schemas/tool-registry.json`; stale counts and not-yet-implemented
  markers corrected (power/randomization/blocking are implemented);
  `SECURITY.md` private-repository remnant removed; `CITATION.cff` and
  `.zenodo.json` added; social-preview version updated to v0.2.0.
  No SRP operation, tool id, or behaviour change except the OpenAlex
  tool schema now declaring its existing `mailto` parameter.

## 0.2.0 — 2026-12-28 (Phase II; Apache-2.0, github.com/YuhanLabsAI/Sia)

Phase II: 41 engines / 73 tools -> **50 engines / 202 tools**. Backward
compatible: SRP wire protocol stays at **23 operations /
protocol_version 1.0**; new capabilities are tools, not operations.
Not published to PyPI. Upgrade: `git pull && python3 -m pip install -e . --upgrade`
(see README "Upgrading from 0.1.0").

- Statistics/inference: meta-analysis (pooling, heterogeneity, forest/
  funnel plots, meta-regression, leave-one-out, subgroups), power and
  sample-size, effect sizes, multiple comparisons, calibration,
  posterior predictive checks; causal DAG d-separation, adjustment sets,
  propensity, AIPW, IV, difference-in-differences, sensitivity bounds;
  time-series decomposition/stationarity/autocorrelation/forecast/
  change-points; Sobol global sensitivity.
- Discovery/investigation instruments (agent-controlled, no autonomous
  pipeline): research-task contracts/rubrics, evaluators, sealed final
  evaluation, candidate trees/UCB ranking, novelty checks, negative
  results, research memory, ablation/factorial/replication analysis,
  campaigns, run inspector.
- Publishing/review toolkit: manuscript scaffold, BibTeX, citation and
  claim-evidence audits, tables/figures, Markdown/LaTeX/HTML/PDF export,
  reproducibility appendix; deterministic review checklists that are
  explicitly not expert peer review and issue no editorial decision.
- Retrieval/formal: Semantic Scholar adapter, hybrid ranking,
  citation-graph exploration, retraction checks, rate-limit policy;
  SMT-LIB and Lean adapters with structured `unavailable` results when
  the external solver is absent.
- Hardware/security: extended discovery, workload/fit/budget/parallel
  planning, sandbox profiling; secret scan, dependency audit,
  prompt-injection screen, artifact integrity, sandbox audit. Sandbox
  hardened: `_socket` bypass closed, network requires explicit network
  permission, per-limit rlimits, validated timeout/memory bounds
  (`SECURITY_VALIDATION_REPORT.md`).
- OpenAlex adapter: polite-pool `mailto` support (parameter or
  `SIA_OPENALEX_MAILTO`) and Retry-After/exponential-backoff retries on
  HTTP 429/5xx, after live validation found persistent 429
  (`LIVE_NETWORK_VALIDATION.json`; a successful live OpenAlex call
  remains unproven). Crossref/arXiv/Semantic Scholar answered live.
- Release integration: version unified at 0.2.0 (package, SDK, README,
  schemas; engine/tool spec versions remain per-component registry
  values); stale `yusufhanyy/sia` URLs fixed to `YuhanLabsAI/Sia`;
  `schemas/tool-registry.json` and OpenAPI regenerated from the registry
  (all 202 tool ids); optional dependency groups documented; optional
  CPU-only `Dockerfile` (Docker never required); reports added:
  `SECURITY_VALIDATION_REPORT.md`, `REPRODUCIBILITY_REPORT.md`,
  `the release documentation`.
- Native instruments: research-task contracts, evaluators, sealed
  evaluation, ablations, campaigns and run inspection are part of Sia,
  implementing concepts also described in prior published work; no
  third-party code copied; see `NOTICE` for attribution.
- Known blockers carried honestly: no GPU validation, skills not
  behaviourally evaluated with a host agent, OpenAlex live success
  unproven (`KNOWN_LIMITATIONS.md`).

### Phase II Track A (2026-12-28, included in 0.2.0)
- Design-evidence records for the native discovery instruments:
  `the design documentation`,
  `the capability documentation`,
  `SCIENTIFIC_ENGINEERING_GAP_ANALYSIS.json`,
  `the design documentation`, `the baseline documentation`.
  Instruments integrated as native Sia tools; autonomous pipeline,
  agent launching, internal LLM, mandatory Docker/Slurm rejected.
- Documentation reconciled to published state (Apache-2.0, public
  YuhanLabsAI/Sia, the project specification present).

## 0.1.0 — 2026-12-28 (published, Apache-2.0, github.com/YuhanLabsAI/Sia)

- Initial Sia Research Lab build: agent-operated laboratory model, SRP
  protocol design, 40 logical engines, stdlib-first core with optional
  NumPy/SciPy/SymPy, CLI/SDK/MCP/REST interfaces, skills/prompt libraries,
  domain packs, workspaces with evidence/provenance, sandbox execution,
  hardware discovery.
- Research and governance deliverables: scientific/technology/algorithm
  registries, architecture and protocol specifications, licence audit,
  traceability and backlog, quality/benchmark plan, known limitations, ADRs.
- Repository published public at https://github.com/YuhanLabsAI/Sia
  under Apache-2.0. (Historical: earlier that day a private
  `yusufhanyy/sia` repo existed and the licence was pending.)
- Integration verification (2026-12-28): all hypothetical tool names in
  skills/examples/workflows/domain packs/registries replaced with the 73
  real tools or explicit not-yet-implemented labels (programmatically
  verified: every `sia.*.*` reference is a real tool or an SRP operation);
  7/7 examples run; 29/30 skill worked examples executed (1 network example
  skipped without permission); 28 unittest tests pass;
  `BENCHMARK_RESULTS.json` measured (Baselines A/C, 7 tasks x 5 repeats,
  B qualitative). Release version unified at 0.1.0 (SRP protocol version
  remains 1.0). `LICENSE`/`NOTICE`: Apache-2.0, Copyright 2026 Yusuf
  Hany / Yuhan Labs. `the project specification` included verbatim
  (32 sections). (Historical: both were pending earlier on 2026-12-28.)
