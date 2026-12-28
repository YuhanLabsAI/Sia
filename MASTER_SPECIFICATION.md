# Sia Research Lab — Master Specification (delivery mapping)

Mission: universal scientific research, discovery, experimentation,
computing, and innovation infrastructure for AI agents. Sia is the
laboratory; the agent is the scientist. This file maps each specification
section to its delivery surface. Requirement-level status lives in
`REQUIREMENTS_TRACEABILITY.json`; nothing here upgrades a status by itself.

| § | Specification section | Delivery surface |
|---|---|---|
| 1 | Project identity | README.md; distribution `sia-research`, package `sia`, SRP |
| 2 | Philosophy / non-negotiables | AGENTS.md, SKILL.md, ADR-0001/0002 |
| 3 | Repository & governance | Public https://github.com/YuhanLabsAI/Sia (YuhanLabsAI org); Apache-2.0; semver; ADRs; traceability |
| 4 | Scientific investigation | SCIENTIFIC_RESEARCH_REGISTRY.json, COMPETITIVE_ANALYSIS.md, RESEARCH_GAPS.md |
| 5 | Technology/algorithm evaluation | TECHNOLOGY_REGISTRY.json, ALGORITHM_REGISTRY.json, TECHNOLOGY_SELECTION_REPORT.md, LICENSE_AUDIT.md |
| 6 | Engineering architecture | ENGINEERING_ARCHITECTURE.md |
| 7 | 41 engines in 0.1.0; **50 engines / 202 tools in 0.2.0 (Phase II)** | ENGINE_SPECIFICATIONS.md; src/sia/catalog.py; schemas/tool-registry.json |
| 8 | SRP protocol | PROTOCOL_SPECIFICATION.md (23 operations) |
| 9 | Agent-controlled execution | ENGINEERING_ARCHITECTURE.md (execution graph); SRP graph/execution ops |
| 10 | Discovery & retrieval | ENGINE_SPECIFICATIONS.md E01-E05; source adapters in TECHNOLOGY_REGISTRY.json |
| 11 | Knowledge/evidence/provenance | DATA_ARCHITECTURE.md |
| 12 | Math & scientific computing | MATHEMATICAL_FOUNDATIONS.md; E16-E20 |
| 13 | Experiments & simulation | E21-E25; DATA_ARCHITECTURE.md experiment records |
| 14 | Innovation & algorithm discovery | E31-E35; RESEARCH_TO_IMPLEMENTATION_MAP.json |
| 15 | Workspaces | DATA_ARCHITECTURE.md; SRP workspace ops |
| 16 | Hardware intelligence | ENGINEERING_ARCHITECTURE.md; `sia.resources.inspect` |
| 17 | Zero mandatory expenditure | README.md; TECHNOLOGY_SELECTION_REPORT.md; ADR-0001 |
| 18 | Skills library | skills/ (37 skills in 0.2.0); SKILL.md progressive discovery |
| 19 | Prompt library | prompts/ (29 prompts in 0.2.0) |
| 20 | Master agent instructions | AGENTS.md, SKILL.md |
| 21 | Universal integration | INTEGRATION_ARCHITECTURE.md, AGENT_INTEGRATION.md |
| 22 | Domain packs | domain-packs/ (16 packs in 0.2.0); extensible manifest model |
| 23 | Reproducibility | DATA_ARCHITECTURE.md; manifests, hashing, PROV/RO-Crate export |
| 24 | Security/ethics/integrity | SECURITY.md, SECURITY_ARCHITECTURE.md |
| 25 | Quality assurance | QUALITY_AND_BENCHMARKS.md |
| 26 | Testing & benchmarking | QUALITY_AND_BENCHMARKS.md (30 defined tasks; baselines A/B/C, measured subsets stated there) |
| 27 | Repository architecture | ENGINEERING_ARCHITECTURE.md layout |
| 28 | Mandatory deliverables | This documentation set + registries; BENCHMARK_RESULTS.json measured |
| 29 | Roadmap phases 00-11 | IMPLEMENTATION_BACKLOG.json |
| 30 | Implementation integrity | Traceability statuses; KNOWN_LIMITATIONS.md |
| 31 | Release acceptance | QUALITY_AND_BENCHMARKS.md acceptance checklist |
| 32 | Execution order | Executed locally first, then published public Apache-2.0 under YuhanLabsAI (2026-12-28) |

## Phase II (0.2.0, 2026-12-28)

Phase II executed Yusuf's 37-section Phase II directive (provenance:
`the project specification`). Research-task contracts, evaluators,
sealed evaluation, ablations, campaigns and run inspection are native
Sia instruments under host-agent control, implementing concepts also
described in prior published work; no third-party code is copied or
bundled (see `NOTICE` for attribution).
Delivery: 50 engines / 202 tools (was 41/73), SRP unchanged at 23
operations / protocol_version 1.0, backward compatible with 0.1.0.
Evidence: full unittest suite, `LIVE_NETWORK_VALIDATION.json`,
`SECURITY_VALIDATION_REPORT.md`, `REPRODUCIBILITY_REPORT.md`,
`the release documentation`. Honest blockers: GPU validation
(no GPU host), behavioural skills evaluation with a host agent,
successful live OpenAlex call (persistent HTTP 429; polite-pool +
Retry-After/backoff now implemented and unit-tested with a mocked
opener).

## 1.0.0 (2026-12-28)

Delivery: **50 engines / 210 tools / 29 SRP operations / 37 skills /
29 prompts**. SRP 1.0 final (additive long-horizon and
self-description operations), literature adapters (PubMed, Europe
PMC, Unpaywall, federated search, live retraction checking),
claim-graph/PROV/RO-Crate provenance tools, numerical audit fixes
with regression tests, security hardening (expression AST whitelist,
bubblewrap confinement, SSRF allowlist), generated schemas with
drift tests, final evaluation with hidden references withheld from
the public tree, and an independent final paper with the 0.3.0 paper
archived unchanged. Evidence: `AUDIT_1_0_M1_M3.md`,
`LITERATURE_PROVENANCE_1_0_REPORT.md`,
`evaluation/final_1_0/FINAL_EVALUATION_REPORT.md`,
`RELEASE_NOTES_1.0.0.md`, `KNOWN_LIMITATIONS.md`. No behavioural
improvement is claimed (ceiling pilot); no GPU claim is made.
