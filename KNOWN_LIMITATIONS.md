# Known Limitations

Read before relying on Sia. Updated 2026-12-28, release **0.2.0**
(Phase II; public, Apache-2.0, github.com/YuhanLabsAI/Sia; not on PyPI).
SRP wire protocol_version remains 1.0 (23 operations).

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
