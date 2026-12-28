# Known Limitations

Read before relying on Sia. Updated 2026-12-28, release **1.0.0**
(Apache-2.0, github.com/YuhanLabsAI/Sia; not on PyPI).
Inventory: 50 engines / 210 tools / 29 SRP operations
(protocol_version 1.0) / 37 skills / 29 prompts.

## 1.0.0 limits (current)

- **Validation depth:** 3 tools independently validated, 16
  numerically verified, 180 implemented, 9 adapter-only,
  1 partially implemented (propensity matching: greedy,
  order-dependent; paired SE ignores propensity estimation), 1
  experimental (symbolic regression). Most tools are unit-tested,
  not independently validated. Matrix evidence is generic for most
  rows; per-tool evidence links remain future work.
- **Behavioural benefit unproven:** the 1.0 A-E pilot reached
  ceiling in every condition (25/25, n=1 per cell, designer=solver,
  no blinding). No improvement, harm, or equivalence claim is made.
  Confirmatory evaluation needs independent agents, replication,
  blinded judging and an authorised budget.
- **Live adapters:** OpenAlex and Semantic Scholar returned HTTP
  429 on shared keyless budgets on 2026-12-28; live success with an
  operator free key is unproven for both. Unpaywall live behaviour
  is unproven (requires a caller contact email; none configured or
  invented). PubMed, Europe PMC, Crossref and arXiv answered live.
  Metadata/abstracts only; no full-text retrieval. A retraction
  check finding no signal is not proof of no retraction.
- **Provenance verification is structural:** claim-graph,
  PROV-JSON and RO-Crate checks verify structure, reference
  resolution and hash agreement, not evidence soundness, authorship
  or truth. Sealing proves references were fixed before a run;
  isolation from an evaluated agent is the evaluator's job. Hidden
  benchmark references are withheld from the public tree.
- **No GPU validation:** the build host has no GPU; no CUDA/ROCm/
  Metal compatibility is claimed. No container/HPC/multi-node/
  non-POSIX validation. Sandbox confinement (bubblewrap) depends on
  OS support, downgrades honestly, and is not a VM boundary;
  plugins are trusted code.
- **Method gaps kept from earlier releases:** no seasonal
  forecaster; no tree/kernel/neural CV model class; review tools
  are deterministic checklists, not expert peer review; formal
  methods are size-capped with optional external solvers.

Historical sections below are the record as written for their
release; where they conflict with this section, this section wins.

## Phase II state (0.2.0)

- **Counts:** 50 engines / 202 tools / 23 SRP operations, verified
  consistent across SDK, CLI, MCP, REST/OpenAPI and
  `schemas/tool-registry.json` (`tests/test_phase2_integration.py`).
  Full unittest suite green at integration — exact count in
  `the release documentation`.
- **GPU: not validated.** Build host has no GPU; no CUDA/ROCm/Metal
  compatibility claim. Hardware tools report what they detect; they do
  not prove accelerator execution.
- **Behavioural skills evaluation: blocked, not run.** No paid model
  is authorized, so a true host-agent LLM trial cannot be run; only a
  scripted-solver proxy exists (`evaluation/`). Skills/prompts (37/29)
  are defined and example-checked; whether a host agent using them produces
  better research (Baseline B) is unmeasured and unclaimed.
- **OpenAlex live success: unproven.** Live validation 2026-12-28
  (`LIVE_NETWORK_VALIDATION.json`): Crossref, arXiv and Semantic
  Scholar answered; OpenAlex returned persistent HTTP 429 (including a
  retry after 45s), and Semantic Scholar rate-limited the nonsense
  query. The OpenAlex adapter now supports the polite pool (`mailto`
  parameter or `SIA_OPENALEX_MAILTO`; no default identity is shipped or
  invented) and Retry-After/exponential-backoff retries — unit-tested
  with a mocked opener, not yet proven live.
- **Formal verification:** propositional core is size-capped;
  SMT-LIB/Lean tools are adapters — absent solvers return structured
  `unavailable`, never a fabricated proof.
- **Review tools are deterministic checklists**, not expert peer
  review; they issue no editorial decision and cannot judge novelty or
  correctness.
- **Causal/time-series/meta-analysis estimators** return their
  identification/modelling assumptions; they do not create
  identification or fix publication/within-study bias.
- **Sandbox** is hardened process isolation (see
  `SECURITY_VALIDATION_REPORT.md`), not a container/VM boundary against
  hostile code.
- **Retrieval** core is lexical (TF-IDF/BM25) plus hybrid ranking;
  embedding semantics require optional user-configured adapters/models.
- **Symbolic math** needs optional SymPy; without it,
  capability-unavailable is returned — never numeric impersonation.
- **Single-host** execution; distributed scale-out is designed, not
  validated. Resource budgets are enforced cooperatively.
- **SIR semantics corrected 2026-12-28 (unreleased):**
  `sia.simulation.sir` now uses standard mass action
  (dS/dt = −β·S·I/N, R0 = β/γ; β/γ are rates per unit time, one step =
  one time unit, and may exceed 1). Previously β was an unnormalised
  per-contact probability, so textbook inputs infected ~the whole
  population even at R0 = 0.5, and callers had to pre-scale β by 1/N.
  Old inputs/results are not comparable: un-scale any β that was
  divided by N. Homogeneous (complete-graph) mixing only; stochastic
  extinction can occur at small N even when R0 > 1; horizon is capped
  at 5,000,000 substeps.
- **Versions:** package 0.2.0; SRP protocol_version 1.0; engine/tool
  spec versions reported by the registry are 0.2.0 at this release.
  Domain-pack/skill/prompt registry files carry their own component
  versions (0.2.0). Historical audit artifacts that still show 0.1.0
  say so explicitly (see their `version_note` fields).
- **Novelty** is never established by search failure; domain packs do
  not confer professional capability beyond implemented, validated
  tools; sensitive domains need ethics/safety review per pack.
- **Benchmark scope is narrow:** `BENCHMARK_RESULTS.json` measured
  7 locally measurable legacy tasks (Baselines A/C; B qualitative) and
  10 Phase II tasks against pre-stated references/tolerances (10/10
  passed, 5 repeats). Host-agent behavioural evaluation is a
  scripted-solver proxy only (8 matched tasks); true LLM Baselines
  A/B/C and Baseline D are blocked — no paid model is authorized
  (see `HOST_AGENT_EVALUATION_REPORT.md`). No improvement over any
  external system is claimed.

## Phase III limits (2026-12-28, unreleased; no version bump yet)

- **OpenAlex / Semantic Scholar keys:** both adapters now accept an
  optional caller-provided free API key (`SIA_OPENALEX_API_KEY`,
  `SIA_SEMANTIC_SCHOLAR_API_KEY`; sent as headers, never in URLs,
  provenance or cache keys). No key is configured in this environment,
  so live success *with a key* is unproven for both; keyless use is
  rate-limited here (OpenAlex persistent HTTP 429, Semantic Scholar
  429 on the shared pool in the Phase III live check). Sia ships no
  identity/key and invents none. See `LITERATURE_ADAPTERS_REPORT.md`.
- **Sandbox is process-only isolation:** hardened subprocess isolation
  (timeouts, resource limits, permission boundaries), not a
  container/VM security boundary against hostile code. See
  `SECURITY_VALIDATION_REPORT.md`.
- **No GPU:** the build/validation host has no GPU; no CUDA/ROCm/Metal
  execution is validated and no accelerator claim is made. See
  `HARDWARE_VALIDATION_REPORT.md`.
- **No seasonal forecaster:** there is no Holt-Winters/SARIMA (or other
  seasonal) forecasting method in Sia; on seasonal data every
  available forecaster is misspecified. Study 03 quantifies this gap
  instead of hiding it (`CROSS_DOMAIN_STUDIES_REPORT.md`).
- **Systematic literature review is a pilot only:** Study 08 is a
  pilot-bounded review over a frozen real search corpus; a definitive
  SLR is blocked on bibliographic-database access, full texts and
  dual screening.
- **Behavioural evaluation n is small:** agent-level behavioural
  evidence is limited (free-agent A/B/C, n = 1 per cell, 8 tasks,
  ceiling effect; agent-level skill/prompt ablation Not Yet Tested).
  No behavioural improvement claim is made; a publishable claim needs
  more agents/trials, harder tasks and blinding, and paid-model
  evaluation is not authorized (zero-paid constraint).
- **SIR breaking change (unreleased):** `sia.simulation.sir` beta/gamma
  semantics changed to textbook mass-action rates (see the SIR bullet
  above and `CHANGELOG.md` Unreleased). Old pre-scaled inputs/results
  are not comparable; un-scale any beta previously divided by N. No
  version bump has been made for this change yet.

## Integration findings (2026-12-28, 0.1.0 — historical; superseded above where Phase II changed the state)

> Historical record only. Statements below (73 tools, one causal
> estimator, adapters not live-tested, and similar) describe 0.1.0 and
> must not be cited as the current 0.2.0 state.

- **Release version is 0.1.0 everywhere** (package, registry, schemas,
  skills/prompts registries, domain packs). The SRP protocol version remains
  `1.0` as the wire-contract version. 1.0.0 as a *release* claim would be
  unearned while skills are not behaviourally evaluated and network
  adapters are not live-tested.
- **Licence resolved:** Apache-2.0, Copyright 2026 Yusuf Hany / Yuhan
  Labs. (Historical: all-rights-reserved pending decision, earlier
  2026-12-28.)
- **the project specification is present** verbatim (32 sections).
  (Historical: it was the one absent mandatory deliverable earlier
  2026-12-28, pending maintainer approval.)
- **Tool-name honesty:** every `sia.*.*` reference in the repository is now
  either one of the 73 real tools or one of the 23 SRP protocol operations
  (verified programmatically). Capabilities without tools — causal DAG /
  propensity / sensitivity bounds, meta-analysis pooling / heterogeneity /
  forest plots, power/sample-size analysis, time-series analysis, model
  calibration, posterior predictive checks, holdout evaluation,
  randomization/blocking, dedicated convergence studies — are labelled
  **not-yet-implemented** in the skills, domain packs, workflows, and
  registries that mention them.
- **Retrieval is TF-IDF lexical ranking**, not embedding semantics; the
  "semantic search" engine name must not be read as vector search.
- **SAT / formal verification are bounded propositional** (truth table
  <=12 variables, SAT <=22, proof check <=20); Lean/Z3/cvc5 are adapter
  paths, not integrated.
- **Causal inference has exactly one estimator** (difference-in-means with
  bootstrap CI and an identification warning). No propensity, DAG, IV, or
  sensitivity-bounds tool exists yet.
- **Sensitivity is one-at-a-time / ablation only**; no Sobol indices.
- **Sandbox is process isolation** (subprocess + timeout + resource limits,
  network off unless explicitly allowed), not a container/VM security
  boundary against hostile code.
- **Network adapters (OpenAlex/Crossref/arXiv) are not live-tested**; only
  the permission-refusal path is verified. Live use needs explicit
  permission and must respect provider terms/rate limits.
- **Skills/prompts are not behaviourally evaluated.** Worked examples run;
  whether a host agent using them produces better research (Baseline B) is
  unmeasured and unclaimed.
- **Benchmark scope is narrow:** 7 locally measurable tasks of the 20 in
  `benchmarks/tasks.json`; the rest need live sources, expert judgment, or
  host-agent trials. Sia overhead vs native code is visible in the measured
  timings and is not hidden.

### Semantic Scholar / OpenAlex key status

Semantic Scholar key status (2026-12-28): an operator API key was approved (approved limit 1 request/second). The adapter sends it only as the `x-api-key` header from `$SIA_SEMANTIC_SCHOLAR_API_KEY` (never in URLs, provenance, cache keys, or logs) with 429/5xx retry and Retry-After/backoff. A live test with the key still returned HTTP 429 on search/paper endpoints and HTTP 404 on a DOI lookup, so **live Semantic Scholar success is not claimed**. OpenAlex key approval is still pending an operator action; its live success is likewise unproven (HTTP 429 keyless).
