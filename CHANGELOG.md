# Changelog

## 1.0.1 — 2026-12-28

- Fixed IV perfect-first-stage detection on Python 3.10/3.11: a
  perfect first stage leaves floating-point residue (~1e-16) in the
  residuals on those versions, so the first-stage F statistic was
  reported as a huge finite value instead of infinity (null). The
  check now uses a relative tolerance on the residuals. This patch
  does not change any result in the 1.0.0 research paper, which
  remains the 1.0.0 research record.

## 1.0.0 — 2026-12-28 (SRP 1.0 final)

- SRP 1.0 contract frozen and self-describing: 29 operations (six
  additive over the 23-operation draft: protocol.describe, workspace
  checkpoint/restore/branch/checkpoints, execution.checkpoint),
  per-operation params schemas, strict unknown-param and non-finite
  rejection, request_id echo, stable error-code map, generated
  schemas (request/response/operations/OpenAPI/tool-registry) with
  drift tests, and a runnable conformance suite (`sia conformance`,
  18 checks).
- Interface equivalence proven by test: identical result/provenance
  hashes across SDK, CLI subprocess, MCP tools/call, MCP
  sia.srp.dispatch, REST /invoke and REST /srp; MCP gains
  resources/prompts and malformed-input robustness; CLI errors are
  structured JSON with defined exit codes; REST gains status
  mapping, bounded threads, socket timeout and a non-loopback
  token requirement.
- Long-horizon workspaces: immutable hash-manifest checkpoints,
  verified restore (provenance append-only), branching with
  lineage, checkpoint comparison/pruning, atomic+fsynced saves with
  advisory locking; graph checkpoints are hash-verified and
  execution can checkpoint durably after every node.
- Security: fixed in-process code execution via sympify in symbolic
  tools (AST-whitelist parser everywhere); bubblewrap namespace
  confinement for sandboxed code with honest downgrade reporting
  and confinement="required"; SSRF host allowlist with redirect
  re-validation; archive/workspace tamper hardening. Threat model
  and probes: SECURITY_THREAT_MODEL.md,
  evaluation/srp1/SECURITY_PROBE_RESULTS.json (18/19, one documented
  residual: plugins are trusted code).
- Performance (measured, evaluation/srp1/PERFORMANCE_RESULTS.json):
  lazy numpy/scipy/sympy imports cut cold import+registry from
  ~0.86 s/112 MB to ~0.19 s/29 MB; compiled expression evaluation;
  cached tool catalogue; REST keep-alive 24 -> ~2,989 req/s
  (TCP_NODELAY).
- Packaging: wheel ships skills/prompts/schemas/domain-packs under
  sia/data/ (pip-installed discovery previously returned zero
  skills/prompts); clean-venv wheel install + conformance verified;
  sdist built. Zero mandatory dependencies unchanged.

- Literature and provenance (+8 tools, 202 -> 210): PubMed, Europe
  PMC, Unpaywall, federated search, live multi-source retraction
  checking, claim-graph audit, PROV-JSON/RO-Crate export and
  verification. Live 2026-12-28: PubMed/Europe PMC/Crossref/arXiv
  answered; OpenAlex and Semantic Scholar HTTP 429 on shared keyless
  budgets; Unpaywall live unproven (requires caller contact email).
  SSRF allowlist extended to the new hosts. Evidence:
  LITERATURE_PROVENANCE_1_0_REPORT.md,
  evaluation/literature_1_0/LIVE_RESULTS.json.
- Numerical audit (AUDIT_1_0_M1_M3.md): 14 defect classes fixed with
  regression tests (tests/test_audit_regressions.py), including
  QR-based OLS, common-sample AR AIC, signed one-sided power,
  propensity balance SMD, Rosenbaum overflow, change-point
  cancellation at large offsets, and DiD cluster df (G-1).
  Capability matrix regenerated for 210 tools (3 independently
  validated, 16 numerically verified, 180 implemented, 9
  adapter-only, 1 partially implemented, 1 experimental).
- Final evaluation (evaluation/final_1_0/): benchmark v2 (24 harder
  tasks; hidden references and generator withheld from the public
  tree), preregistered A-E pilot reaching ceiling in all conditions
  (25/25; first attempt 22/25 kept) so no behavioural claim is made,
  provenance/sealed/case-study/ablation reruns with negative results
  kept. Confirmatory agent efficacy remains blocked on independent
  agents, replication, blinded judging and an authorised budget.
- Documentation and paper: related-work, onboarding/agent-install
  and interoperability guides in docs/; independent final paper
  (paper/paper.md, paper/paper.tex); 0.3.0 paper archived unchanged
  under paper/archive/0.3.0/ with SHA-256 manifest.
- Authorship/metadata unified at 1.0.0: Yusuf Hany (Yuhan Labs) in
  pyproject.toml, CITATION.cff and .zenodo.json; counts unified at
  50 engines / 210 tools / 29 SRP operations / 37 skills / 29 prompts.

## 0.3.0 — 2026-12-28 (Phase III; Apache-2.0, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0)

Phase III is a validation and hardening release. It did not primarily
add surface area: the inventory remains **50 engines / 202 tools /
23 SRP operations**, and the SRP wire protocol stays at
**protocol_version 1.0**, so 0.1.0/0.2.0 workspaces and execution
graphs remain compatible. Not published to PyPI. Upgrade:
`git pull && python3 -m pip install -e . --upgrade`.

- Capability validation matrix: every one of the 202 tools classified
  in `CAPABILITY_VALIDATION_MATRIX.csv` (3 independently validated,
  16 numerically verified, 176 implemented, 1 partially implemented,
  1 experimental, 4 adapter-only, 1 not yet tested), backed by an
  independent validation harness (149 assertions: 148 pass, 0 fail,
  1 blocked). Most tools are implemented and unit-tested rather than
  independently validated, and are labelled as such.
- Numerical fixes found by that validation: extreme p-values no
  longer collapse to exactly 0.0 through cancellation and underflow
  (computed in log space; maximum error 4.8e-13 against SciPy);
  silent NaN propagation and a Halton sampling collapse fixed, with
  regression tests. SIR parameterisation corrected:
  `sia.simulation.sir` beta/gamma are now textbook rates per unit
  time with standard mass action dS/dt=-beta*S*I/N and
  R0=beta/gamma (one step = one time unit; rates may exceed 1; do
  not pre-scale beta by 1/N). Previously beta was an unnormalised
  per-contact probability, so R0=0.5 inputs infected ~the whole
  population. **Breaking** for anyone who pre-scaled beta by 1/N:
  un-scale it; old SIR inputs and results are not comparable.
  Verified against the final-size equation (R0=3 attack rate ~94.05%;
  R0=0.5 dies out).
- Meta-analysis completion: REML, ML, Paule-Mandel and
  DerSimonian-Laird estimators, Hartung-Knapp adjustment, prediction
  intervals, meta-regression, influence diagnostics,
  publication-bias tests and multilevel models, validated against
  published metafor values for the BCG vaccine data (REML log risk
  ratio -0.7145, tau^2 0.3132, I^2 92.22%). The log-odds-ratio
  analysis retains a prediction interval crossing zero
  ([-2.088, 0.598]); that negative result is kept in full. Sobol
  indices gained confidence intervals and convergence diagnostics,
  checked against the analytic Ishigami indices.
- Scientific benchmark: 41 tasks specified and preregistered before
  agent runs (`BENCHMARK_SPECIFICATION.md`,
  `BENCHMARK_PREREGISTRATION.md`), with hidden ground truth and fixed
  scoring; 25 tasks were tool-solvable, 15 judgement-core, and 1
  check failed on the since-fixed SIR defect. A four-condition
  multi-agent behavioural evaluation (24 trials) was inconclusive
  under its preregistered interpretation rule because of a ceiling
  effect (19 of 24 answers at the maximum score): it establishes
  neither benefit, harm, nor equivalence, and no behavioural
  improvement is claimed.
- Provenance and sealed evaluation: a format-neutral provenance
  benchmark (audit completeness 10/10 for Sia, 5/10 for a competent
  plain-file bundle, 9/10 for plain files plus SHA-256 sums;
  tampering detected with cause identified in 8/8 scenarios for both
  Sia and plain files plus hashes — the active ingredient is hashing
  discipline, not the Sia format). Sealed final evaluation hardened
  with signed manifests, an append-only hash-chained audit log,
  role policy, blinding commitments, leakage scanning, an
  evaluation-count cap and an isolated final-evaluation process;
  15/15 tamper experiments detected. The sandbox remains
  process-level isolation, not a container or VM boundary.
- Eight cross-domain end-to-end studies under `studies/phase3/`
  (meta-analysis, causal inference, time-series forecasting,
  symbolic discovery, algorithm optimization, scientific ML, global
  sensitivity, systematic literature review pilot), each shipped as
  a reproducibility package with config, seeds, environment
  manifest, hashed data, results including negative results,
  evidence records, execution graph, figures/tables, and RO-Crate
  and W3C PROV exports. The packages were generated pre-release and
  correspond to this v0.3.0 release, which is the revision to cite.
  Failed probes (no seasonal forecaster, no tree/kernel/neural model
  class) and pilot bounds are recorded, not edited out.
- Paper rewritten from Phase III evidence only (`paper/paper.md`,
  `paper/paper.tex`, `paper/paper.pdf`), with AI use disclosed and
  inconclusive and negative results reported as results.
- Release integration: version unified at 0.3.0 (package, SDK,
  README badge and citation, engine/tool spec versions in the
  registry and `schemas/tool-registry.json`, OpenAPI);
  `CITATION.cff` and `.zenodo.json` added; social-preview version
  updated to v0.3.0; stale counts and not-yet-implemented markers
  corrected (power/randomization/blocking are implemented);
  `SECURITY.md` private-repository remnant removed. No SRP
  operation or tool id changed; the OpenAlex tool schema now
  declares its existing `mailto` parameter.
- Honest limits carried into 0.3.0: behavioural benefit unproven
  (above); live literature adapters answered through Crossref and
  arXiv, while OpenAlex and Semantic Scholar returned HTTP 429 on
  shared keyless budgets, so their live success in this environment
  remains unproven; no GPU backend is validated; no container,
  HPC-scheduler, multi-node or non-POSIX execution is validated;
  symbolic regression is a small standard-library implementation
  with grammar bounds and partial recovery; review tools are
  checklists, not peer review. See `KNOWN_LIMITATIONS.md` and
  `FINAL_SCIENTIFIC_AUDIT.md` before relying on any capability.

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
