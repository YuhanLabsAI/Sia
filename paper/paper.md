# Sia Research Lab 1.0: An Agent-Operated Scientific Laboratory with a Frozen Protocol, Audited Instruments, and Honest Evaluation Limits

**Yusuf Hany**

*Yuhan Labs*

28 December 2026 · Sia version 1.0.0 · Sia Research Protocol (SRP) 1.0

Repository: https://github.com/YuhanLabsAI/Sia · Licence: Apache-2.0

## Abstract

Sia Research Lab is a scientific laboratory that a host agent installs, understands, controls, operates, and extends. The host agent remains the researcher and decision-maker; Sia provides the instruments and the record-keeping. This paper describes Sia 1.0.0 as an independent document: Phase III (0.3.0) evidence is cited to the archived 0.3.0 paper [1], preserved unchanged under `paper/archive/0.3.0/`, and new 1.0.0 evidence is reported separately with its own methods. The frozen inventory is 50 logical research engines, 210 executable tools, 29 SRP operations at wire protocol_version 1.0, 37 skills, 29 prompts, and 16 domain packs, behind four equivalent interfaces (Python SDK, CLI, MCP server, REST/OpenAPI) with generated machine-readable contracts. The core is Python standard library only, contains no internal language model, and requires zero paid services; NumPy, SciPy, and SymPy are optional accelerators. "Zero cost" means zero direct monetary cost and zero mandatory paid services for Sia itself, never zero compute, time, electricity, hardware, or host-agent cost. Capability classification over all 210 tools is 3 independently validated, 16 numerically verified, 180 implemented, 9 adapter-only, 1 partially implemented, and 1 experimental: most tools are implemented and unit-tested rather than independently validated, and are labelled as such. New 1.0.0 work comprises a frozen, self-describing SRP contract with long-horizon workspace checkpointing; five literature tools (PubMed, Europe PMC, Unpaywall, federated search, live multi-source retraction checking) and three provenance tools (claim-graph audit, PROV-JSON/RO-Crate export, structural verification); a numerical audit that found and fixed 14 defect classes, each with a regression test; security hardening (expression AST whitelist, bubblewrap sandbox confinement where the OS allows it, SSRF host allowlist with redirect re-validation); and a preregistered final evaluation. That evaluation is deliberately unflattering where the evidence requires it: a harder benchmark suite v2 was built with hidden references withheld from the public tree, but the A-E behavioural pilot reached ceiling in every condition (25/25 after a recorded first attempt at 22/25), so no behavioural improvement, harm, or equivalence is claimed. Live literature checks answered through PubMed, Europe PMC, Crossref, and arXiv; OpenAlex and Semantic Scholar returned HTTP 429 on shared keyless budgets, and Unpaywall live behaviour is unproven because it requires a caller contact email that is neither configured nor invented. No GPU backend is validated: the build host has no GPU, and no accelerator compatibility is claimed. The contribution claimed is verifiable laboratory infrastructure whose own defects, ceilings, and rate limits are part of the published record.

**Keywords:** scientific computing; AI agents; agent-native infrastructure; research protocol; provenance; reproducibility; meta-analysis; sealed evaluation; research integrity; negative results

## 1. Introduction

Two ideas compete under the label "AI for science". The first is autonomy: a system that generates ideas, writes and executes code, evaluates outcomes, and drafts a manuscript with minimal human involvement, as in prior autonomous research systems progressing from template-based pipelines to agentic tree search and orchestration of coding agents. The second idea, defended here, is instrumentation: give an already-capable host agent a laboratory — typed instruments, a protocol for invoking them, workspaces that remember what was done, evidence structures that link claims to artifacts, and evaluation machinery that can seal a holdout and detect tampering — while leaving scientific judgement with the agent and its human principal.

Sia 0.3.0 (Phase III) audited a 202-tool laboratory and reported its evidence, including an inconclusive ceiling-bound behavioural evaluation, in the paper now archived unchanged at `paper/archive/0.3.0/` [1]. Sia 1.0.0 does not edit that record. It freezes the protocol contract, adds literature and provenance instruments, fixes defects found by a further audit, hardens the security boundary, and runs a final preregistered evaluation whose headline behavioural result is again a ceiling. No external submission of this paper is claimed, no package-index publication is claimed, and no DOI is claimed.

## 2. Research Questions

The six Phase III questions are carried unchanged, each answered only to the extent its evidence class allows: correctness of instruments (RQ1), behavioural effect on a host agent (RQ2), provenance value over competent plain-file practice (RQ3), cross-domain generality (RQ4), positioning against shared-capability systems (RQ5), and cost and operability limits (RQ6). Section 9 summarises the 1.0.0 answer to each, separating archived evidence from new measurements.

## 3. Contributions

1. A frozen, self-describing research protocol (SRP 1.0, 29 operations) with per-operation schemas, strict parameter validation, generated contracts with drift tests, a runnable conformance suite, and test-proven equivalence across SDK, CLI, MCP, and REST interfaces.
2. Long-horizon workspace mechanics: immutable hash-manifest checkpoints, verified restore with append-only provenance, branching with lineage, and durable per-node execution checkpointing, backward compatible with 0.1.0-0.3.0 workspaces.
3. Eight new instruments (210 tools total): PubMed, Europe PMC, Unpaywall, federated literature search with per-source honest errors, live multi-source retraction checking, claim-graph audit, W3C PROV-JSON / RO-Crate 1.1 export, and structural provenance verification.
4. A defect register with root causes: 14 numerical and validation defect classes found by running the code against adversarial cases, fixed with regression tests, plus the security defects closed in the same release.
5. A preregistered final evaluation — benchmark v2 with hidden references physically separated and withheld from the public tree, an A-E pilot reported with both attempts, and provenance, sealed, case-study, and ablation reruns — whose negative and ceiling results bound every behavioural claim in this paper.

Each contribution is bounded by its evidence class in Section 8. Nothing here claims behavioural improvement, GPU compatibility, novelty from search failure, or superiority over workflow, tracking, provenance, notebook, or autonomous-research systems.

## 4. Related Work

Prior autonomous research systems are described generically in this paper. Their design centre is a pipeline that acts as the scientist; Sia's design centre is instrumentation for a scientist that already exists (the host agent and its principal). Evaluator-guided discovery and symbolic regression contribute the sealed-evaluation and candidate-search instruments, implemented here as agent-controlled tools rather than an autonomous loop. Workflow, tracking, provenance, and notebook infrastructure (experiment trackers, data-versioning and workflow engines, PROV/RO-Crate packaging standards [2,3,4], notebook formats) overlaps Sia on recording and packaging; Sia differs in shipping the scientific instruments themselves behind one protocol, and the format-neutral provenance benchmark in the archived paper showed plain files plus SHA-256 sums matching Sia on tamper detection: hashing discipline, not format, is the active ingredient. Statistical foundations follow the primary literature (meta-analysis estimators and heterogeneity [5,6,7], Sobol sensitivity indices [8,9], PRISMA 2020 reporting structure [10], FAIR principles [11]). The repository guide `docs/related-work.md` carries the full positioning table with its evidence discipline; comparison is on shared capabilities only, and documentation-based comparison is never presented as tested evidence.

## 5. Architecture

The host agent sits outside and above the laboratory. Five decisions shape the system: a standard-library-first core with optional accelerators; agent-operated execution with no autonomous pipeline and no internal model; one versioned protocol (SRP) over JSON carried identically by every interface; local-first persistence (workspaces, execution graphs, evidence store, opt-in literature cache); and adapters at the edge, so every network source is replaceable, requires explicit network permission, and returns retrieved text as untrusted data with provenance. Skills, prompts, workflows, and domain packs are optional, composable guidance the host agent may modify or ignore; they are never mandatory reasoning paths. Plugins extend the registry under the same schema and permission contract, and are trusted code — a documented residual risk, not a sandbox claim.

## 6. Protocol: SRP 1.0 Final

SRP 1.0 defines 29 operations: the 23-operation draft plus protocol self-description (`sia.protocol.describe`), workspace checkpoint, restore, branch, and checkpoint listing, and execution checkpointing. All six additions are additive; wire protocol_version remains 1.0 and 0.1.0-0.3.0 workspaces and execution graphs remain compatible. Requests carry an operation, a parameter object validated against the per-operation schema (unknown parameters and non-finite numbers are rejected), an optional protocol_version (same major accepted, different major rejected with a structured version-mismatch error), and a request_id echoed in the response envelope. Errors use a stable code map. Contracts are generated from the live registry (`scripts/regenerate_schemas.py`) into request/response schemas, an operations catalogue, a tool-registry snapshot, and OpenAPI; drift tests fail if committed schemas diverge from the registry. A conformance suite (`sia conformance`, 18 checks) is runnable by any host. Interface equivalence is test-proven: identical result and provenance hashes across SDK, CLI subprocess, MCP tools/call, MCP SRP dispatch, REST invoke, and REST SRP routes. Permissions are a cooperative contract enforced at the laboratory boundary (network, filesystem, and code-execution grants are explicit); they do not make untrusted plugin code safe.

## 7. Methods: Instruments

The classification is stated first because it bounds every method claim: of 210 tools, 3 are independently validated, 16 numerically verified, 180 implemented, 9 adapter-only, 1 partially implemented, and 1 experimental (`CAPABILITY_VALIDATION_MATRIX.csv`). Instrument families cover statistics and inference (meta-analysis pooling, heterogeneity, meta-regression, leave-one-out and subgroup analysis; power and sample size; effect sizes; multiplicity correction; calibration), causal inference (DAG d-separation, adjustment sets, propensity, AIPW, instrumental variables, difference-in-differences, sensitivity bounds), time series (decomposition, stationarity, autocorrelation, forecasting, change-points; no seasonal forecaster), Sobol global sensitivity, discovery and sealed evaluation (research-task contracts, rubric evaluators, candidate trees, ablations, campaigns), literature retrieval, publishing and review checklists (explicitly not expert peer review), formal methods via optional external solvers with structured unavailable results, and hardware and security instruments.

New in 1.0.0, the literature family gains PubMed (NCBI E-utilities with structured abstracts, MeSH, and retraction signals; keyless rate limit enforced in-process), Europe PMC (core search with cursor pagination and open-access links), Unpaywall (open-access status for a DOI; refuses to run without a caller contact email rather than inventing an identity), federated search over any subset of six sources with per-source honest status and deduplication that preserves merged-from provenance and retraction signals, and live multi-source retraction checking in which the strongest signal wins, errored sources are listed rather than dropped, and no signal found is explicitly not proof of no retraction. Existing adapters were hardened in the same release: cache entries carry a body SHA-256 verified on read (a tampered entry is a miss, never replayed), identity parameters are stripped from cache keys, 429/5xx retry honours Retry-After in both delta and HTTP-date forms with long waits surfaced as structured rate-limited errors, and records gained abstracts, venues, licences, and PubMed identifiers where the source provides them.

The provenance family gains a claim-evidence-source graph audit (unsupported or only-contradicted claims, contradictory evidence, orphan evidence, unknown sources, missing locators, retracted or corrected sources cited as support, classification stronger than the evidence, support cycles, canonical graph hash), export to W3C PROV-JSON [4] or RO-Crate 1.1 [2,3] including the knowledge-store graph and artifact generation activities, and structural verification of either format (reference resolution, descriptor and context checks, artifact hash and size agreement). Verification is integrity only: it does not judge evidence soundness, authorship, or truth.

## 8. Evaluation Methodology

Evidence classes are never blended: independent validation, integration checks, property and calibration checks, tool-level solvability, behavioural evaluation, documentation-based comparison, registry state, and audit are reported as what they are. Scripted proxies are never presented as real agents. Blocked items are labelled blocked with reasons; untested means not validated. The 1.0.0 final evaluation was preregistered before its runs (`evaluation/final_1_0/PREREGISTRATION.md`), cost zero direct money, and kept negative results. Hidden benchmark references, the task generator containing planted truths, and pilot hidden references are withheld from the public tree so future evaluated agents cannot read the answers from the repository; the retained SHA-256 manifest records the pre-run seal, and withheld entries are unverifiable from the public tree by design. Sealing proves references were fixed before a run; isolation from an evaluated agent remains the evaluator's responsibility.

## 9. Results

### 9.1 Correctness and the defect register (RQ1)

Archived Phase III evidence stands as reported in [1]: an independent harness of 149 assertions (148 pass, 0 fail, 1 blocked) and meta-analysis agreement with published metafor values for the BCG data under REML (log risk ratio -0.7145, tau^2 0.3132, I^2 92.22%), with the log-odds-ratio prediction interval crossing zero ([-2.088, 0.598]) kept in full. The 1.0.0 audit then ran the code against adversarial cases and found 14 defect classes, each fixed with a regression test: skills/prompts discovery overcounting index documents (38/30 reported for 37/29); OLS through normal equations misjudging identified designs at extreme offsets and scales and missing exact collinearity (now Householder QR on the weighted, column-scaled design); AR order selection comparing AIC across different estimation samples (now a common sample, winner refit, sample size reported); one-sided power using the absolute noncentrality parameter, reporting power 0.81 for an effect opposite the alternative (now signed, approximately 0); propensity balance reporting perfect balance for a covariate constant within arms but differing between them (now infinite with an explicit warning); Rosenbaum bounds overflowing at 2000 pairs (now incomplete beta form, matching SciPy); change-point prefix sums cancelling at mean offset 1e9 (series now centred); DiD cluster-robust inference using n-p instead of G-1 degrees of freedom and silently accepting a wrong-length cluster list; instrumental-variable crashes and a perfect first stage misread as a weak instrument; effect-size tables inventing an empty arm through continuity correction; beta MAP returning null at the boundary; perfect-fit regression returning null p-values; and unbounded Monte Carlo and bootstrap sizes. What was not fixed is also recorded: propensity matching remains greedy and order-dependent with a paired standard error that ignores propensity estimation, which is why that tool stays partially implemented.

### 9.2 Behavioural evaluation: ceiling again (RQ2)

Benchmark suite v2 contains 24 harder tasks (16 at designer-rated difficulty 5, 8 at difficulty 4; every task combines at least two traps such as Simpson with collider and mediator structure, or multiplicity with winner's curse), 7 data files, 29 hidden numeric references computed by closed forms and planted truth, never by Sia, and 93 rubric criteria. Designer-rated difficulty is uncalibrated. The preregistered A-E pilot (native, guidance-only, tools-only, full Sia, full plus verification) ran one host agent, the same agent in all conditions, over 5 task families with isomorphic variants, one trial per cell, designer equal to solver, scored deterministically against hidden references after answer hashing. Attempt 1 scored 22/25 within tolerance, with three Sobol parser failures caused by tool result shapes that a competent agent must diagnose; the recovery was recorded. Attempt 2 scored 25/25: ceiling in every condition, no discrimination, and therefore no efficacy claim. Utility measurement found tools slower on easy tasks (6.2-7.4 s solver time with tools versus approximately 0.001 s without) and artifact completeness higher with full Sia by construction; token cost was not estimable in this setup and is reported as missing, never as zero. Verification in the fullest condition flagged a genuine 0.053 AIPW-versus-OLS disagreement. Together with the archived 24-trial ceiling result [1], the behavioural question remains open: confirmatory evidence requires independent agents, at least three trials per task per condition, fresh contexts, blinded double scoring, and an authorised budget. Until then, neither benefit, harm, nor equivalence is established.

### 9.3 Provenance and sealed evaluation (RQ3)

Reruns reproduced the archived pattern: audit completeness 10/10 for Sia, 5/10 for conventional plain files, 9/10 for plain files plus SHA-256 sums, with tampering detected and cause identified 8/8 for both Sia and plain-plus-hashes. Hashes are the active ingredient; the Sia format adds structure and completeness, not detection magic. Sealed evaluation passed 15/15 tamper scenarios as expected and 17/17 unit tests. The five-property threat model (tamper-evidence, authenticity among key holders, access control, isolation, blinding) keeps its unaddressed threats stated: sealing does not isolate an evaluated agent, and timestamps in bundles are self-reported.

### 9.4 Generality, case studies, ablations (RQ4)

Ten case studies reran with exit status 0 in 43.21 s; 7 were hash-identical to the prior snapshot and 3 differed for diagnosed reasons (timings, timestamps, and BCG version drift from 0.2 to 0.3 with small numeric drift), kept rather than normalised away. Ablation reruns were hash-identical to the snapshot; a 20-seed extension gave full -0.069, naive -1.367, and mediator -0.351 on its estimand scale. The eight archived cross-domain studies [1] remain the generality evidence, negative results included; no new domain claim is added.

### 9.5 Live adapters, performance, hardware (RQ5, RQ6)

Live checks on 2026-12-28, one attempt per source, no retry hammering: PubMed answered (11,699 total reported, 1.69 s), Europe PMC answered (38,904 total, 3.29 s), Crossref answered (1,420,138 total, 6.48 s; cache replay identical), arXiv answered (739,113 total, 3.99 s), and a federated default search returned 8 deduplicated works with all four sources successful (5.46 s). A live retraction check on a known retracted DOI returned the aggregate verdict retracted because Europe PMC reported the retraction while Crossref reported no signal for the same DOI — the reason the check is multi-source. OpenAlex returned HTTP 429 with a Retry-After of about 37,407 s on the exhausted shared keyless budget, and Semantic Scholar returned HTTP 429 on its shared pool; both failures are structured, honest errors with no fabricated results, and live success with an operator free key remains unproven for both. Unpaywall was not run live: it requires a caller contact email, none is configured, and none was invented, so its live behaviour is unproven and its evidence is mocked unit tests only. Performance work cut cold import plus registry construction from approximately 0.86 s and 112 MB to approximately 0.19 s and 29 MB through lazy optional backends, and REST keep-alive throughput rose from 24 to approximately 2,989 requests per second on the build host. The build host has no GPU. GPU backends are not validated, and Sia makes no CUDA, ROCm, or Metal compatibility claim. No container, HPC scheduler, multi-node, or non-POSIX execution is validated.

### 9.6 Security

The 1.0.0 security work closed an in-process code-execution path through symbolic-expression parsing (an AST-whitelist parser is now used everywhere), added bubblewrap namespace confinement for sandboxed code with honest downgrade reporting and a confinement-required mode, enforced an SSRF host allowlist with redirect re-validation (extended to the new literature hosts during integration, after mocked tests exposed the gap), and hardened archive and workspace tamper handling. Adversarial probes pass 18/19; the documented residual is that plugins are trusted code. Sandbox confinement depends on OS support and is process isolation, not a container or virtual-machine boundary. DNS rebinding between validation and connect remains a stated residual risk. Retrieved literature text is untrusted data, never instructions; secret scanning, dependency audit, and prompt-injection screening are instruments the host agent operates, not guarantees.

## 10. Threats to Validity

Construct validity: designer-rated benchmark difficulty is uncalibrated, and rubric scores measure the rubric, not scientific quality in full. Internal validity: the pilot has one agent, one trial per cell, designer equal to solver, no blinding, and sequential conditions; its ceiling makes it a feasibility demonstration only. External validity: live adapter results are dated observations of shared-budget public APIs and will drift; performance numbers are single-host measurements. Conclusion validity: non-significance and ceiling scores are never reported as equivalence. Reproducibility: public release of benchmark tasks contaminates them for future agents, which is why hidden references are withheld and seed rotation plus a private holdout are required for future versions; floating-point identity across environments is not guaranteed, and environment manifests record dependency versions actually present so differences surface as manifest diffs.

## 11. Limitations

Most tools (180 of 210) are implemented and unit-tested rather than independently validated, and matrix evidence is generic for most rows. Behavioural benefit is unproven. OpenAlex and Semantic Scholar live success, keyed or keyless, and Unpaywall live behaviour are unproven in this environment. There is no GPU, container, HPC, multi-node, or non-POSIX validation; no seasonal forecaster; no tree, kernel, or neural model class in the cross-validation instrument; no notebook user interface; no streaming interface. Symbolic regression is grammar-bounded with partial recovery and remains experimental. Propensity matching is greedy with standard errors that ignore propensity estimation and remains partially implemented. Review tools are deterministic checklists, not expert peer review, and make no editorial decision. Provenance verification is structural only. Metadata and abstracts are retrieved, not full text. Sia is not published to a package index; installation is from the repository.

## 12. Ethics and Security

Sia refuses authority manufacture: review checklists do not become peer review, structural verification does not become truth, a missing retraction signal does not become proof of no retraction, and a ceiling pilot does not become evidence of benefit. Network access, filesystem grants, code execution, and any expenditure require explicit authorisation from the host agent's principal; the laboratory ships no identity, invents no contact email, and stores no caller secrets in cache keys, provenance, or logs. Isolation ranks honestly: process sandbox below operator container below operator virtual machine, with the achieved level reported rather than assumed.

## 13. Reproducibility

The repository ships the full instrument source, generated contracts, skills, prompts, domain packs, study packages with manifests and PROV/RO-Crate exports, evaluation code and public data, and this paper's sources. Determinism holds where seeds and inputs are fixed, with the stated exceptions of timestamps, live upstream index drift (the opt-in cache is the reproducibility mechanism, and hits say so), and environment-dependent floating point. The archived 0.3.0 paper and its SHA-256 manifest make the Phase III record independently checkable; the v0.3.0 release tag remains its primary public record.

## 14. Conclusion

Sia 1.0.0 freezes the laboratory contract, widens the literature and provenance instruments, fixes the defects its own audit found, and publishes an evaluation whose behavioural headline is a ceiling. That combination is the claim: not that the agent became smarter, which the evidence cannot show, but that every number the laboratory produces — including 429 responses, parser failures, drifted reruns, and perfect scores that prove nothing — can be traced, checked, challenged, and reproduced. The next evidence obligations are a discriminating, replicated, blinded behavioural evaluation; per-tool evidence links in the capability matrix; live adapter success with operator keys; and validation on GPU and non-POSIX hosts before any such claim is made.

## Author Note

Authorship is **Yusuf Hany** (Yuhan Labs).

## References

[1] Hany, Y. (2026). Sia Research Lab: Agent-Native Scientific Infrastructure for Verifiable Research, Reproducibility, and Evidence-Grounded Discovery. Sia version 0.3.0 paper, archived unchanged at `paper/archive/0.3.0/` in https://github.com/YuhanLabsAI/Sia and released as https://github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0

[2] Soiland-Reyes, S., et al. (2022). Packaging research artefacts with RO-Crate. Data Science, 5(2), 97-138. doi:10.3233/DS-210053.

[3] RO-Crate. Specification 1.1: structure. Accessed 2026-12-28. https://www.researchobject.org/ro-crate/specification/1.1/structure.html

[4] W3C Provenance Working Group (2013). PROV-Overview: An Overview of the PROV Family of Documents. W3C Recommendation. https://www.w3.org/TR/prov-overview/

[5] DerSimonian, R., & Laird, N. (1986). Meta-analysis in clinical trials. Controlled Clinical Trials, 7(3), 177-188. doi:10.1016/0197-2456(86)90046-2.

[6] Viechtbauer, W. (2010). Conducting meta-analyses in R with the metafor package. Journal of Statistical Software, 36(3), 1-48. doi:10.18637/jss.v036.i03.

[7] Colditz, G. A., et al. (1994). Efficacy of BCG vaccine in the prevention of tuberculosis: Meta-analysis of the published literature. JAMA, 271(9), 698-702. doi:10.1001/jama.1994.03510330076038.

[8] Saltelli, A., et al. (2010). Variance based sensitivity analysis of model output: Design and estimator for the total sensitivity index. Computer Physics Communications, 181(2), 259-270. doi:10.1016/j.cpc.2009.09.018.

[9] Ishigami, T., & Homma, T. (1990). An importance quantification technique in uncertainty analysis for computer models. Proceedings of ISUMA. doi:10.1109/ISUMA.1990.151285.

[10] Page, M. J., et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. BMJ, 372, n71. doi:10.1136/bmj.n71.

[11] Wilkinson, M. D., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, 3, 160018. doi:10.1038/sdata.2016.18.

## Supplementary Material

### S1. Claim-to-evidence map

| Claim | Evidence class | Location |
|---|---|---|
| 50 engines / 210 tools / 29 SRP ops / 37 skills / 29 prompts | registry state, runtime-verified | `schemas/tool-registry.json`, `sia capabilities` |
| Capability classification 3/16/180/9/1/1 | audit | `CAPABILITY_VALIDATION_MATRIX.csv` |
| 14 defect classes fixed with regression tests | audit + unit tests | `AUDIT_1_0_M1_M3.md`, `tests/test_audit_regressions.py` |
| Literature live results incl. 429s; Unpaywall unproven | live adapter observation, dated | `LITERATURE_PROVENANCE_1_0_REPORT.md`, `evaluation/literature_1_0/LIVE_RESULTS.json` |
| Pilot ceiling 25/25, attempt 1 22/25; no behavioural claim | behavioural pilot, feasibility only | `evaluation/final_1_0/FINAL_EVALUATION_REPORT.md` |
| Provenance 10/10 vs 5/10 vs 9/10; sealed 15/15 | rerun of format-neutral benchmark | `evaluation/final_1_0/` |
| Interface equivalence; conformance 18 checks | integration tests | `INTERFACE_EQUIVALENCE_REPORT.md`, `tests/test_srp1_interfaces.py` |
| Cold import ~0.19 s; REST ~2,989 req/s | single-host measurement | `PERFORMANCE_REPORT.md`, `evaluation/srp1/PERFORMANCE_RESULTS.json` |
| Security probes 18/19, plugins trusted | adversarial probes | `SECURITY_THREAT_MODEL.md`, `evaluation/srp1/SECURITY_PROBE_RESULTS.json` |
| Phase III results (harness, BCG, 24-trial ceiling) | archived evidence | `paper/archive/0.3.0/paper.md` [1] |
| No GPU claim | absence of hardware, stated | `KNOWN_LIMITATIONS.md` |

### S2. Verification log

The final paper is a new document; it does not edit the archived 0.3.0 paper. Archived figures are not reused; this paper carries tables only. `paper/paper.tex` and `paper/paper.html` are generated from `paper/paper.md` by `paper/build_paper.py`; `paper/paper.pdf` is compiled locally from the HTML rendering with LibreOffice headless because no TeX distribution is installed on the build host. The LaTeX source is complete for hosts with a TeX distribution. Rerun commands: `python3 -m unittest discover -s tests` for the test suite, `sia conformance` for the protocol suite, and `sha256sum -c MANIFEST.sha256` from inside `paper/archive/0.3.0/` for archive integrity.
