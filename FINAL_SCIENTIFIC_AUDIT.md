# Final Scientific Audit — Sia Research Lab, Phase III

Date: 2026-12-28. Package version: **0.2.0 (unchanged)**. SRP
protocol_version 1.0, 23 operations, 50 engines, 202 tools.
Base: `YuhanLabsAI/Sia` main `8b5a417`. Zero paid services, models or
keys were used. No merge and no external publication are claimed.

## Verdict

**Partial — scientifically stronger and honestly bounded, not ready for
a 0.3.0 release claim.** Phase III validated and fixed real defects,
completed core estimators, preregistered a benchmark, and measured
behaviour, provenance, interfaces, security and performance. It did
not establish a behavioural improvement, live success for two
literature adapters, GPU execution, container-grade sandboxing, or a
clean install from a built wheel. Version therefore stays **0.2.0**;
0.3.0 requires Yusuf's decision after the blocked items below are
resolved or explicitly accepted.

Test state reported for the full suite:
**181 tests OK, 1 skipped.** A separate PYTHONPATH smoke test (wheel
deliberately not installed) passed: `import sia` reports version
0.2.0 and the CLI `--help` lists the expected subcommands
(capabilities, engines, tools, invoke, workspace, hardware, validate,
serve, mcp, srp, skills, prompts). See `RELEASE_READINESS_REPORT.md`.

## Acceptance criteria by directive section

Status key: **Met** = evidence in repo; **Partial** = done with stated
gaps; **Blocked** = cannot complete under current constraints, reason
given. Section titles follow `the project specification`
(faithful summary; verbatim directive held by Yusuf).

| # | Section | Status | Evidence / gap |
|---|---|---|---|
| 1 | Philosophy and scope | Met | Host agent is the scientist; Sia is the laboratory; no internal LLM, no mandatory pipeline. Research-task contracts, evaluators, sealed evaluation, ablations, campaigns, ledgers and run inspection are native Sia instruments under host-agent control, implementing concepts also described in prior published work (attribution in `NOTICE`); Sia does not claim to have invented those concepts. |
| 2 | Full audit and capability validation matrix | Met | `CAPABILITY_VALIDATION_MATRIX.csv`: 202 tools — 3 Independently Validated, 16 Numerically Verified, 176 Implemented, 1 Partially Implemented, 1 Experimental, 4 Adapter Only, 1 Not Yet Tested. Most tools are implemented/unit-tested, not independently validated, and are labelled so. |
| 3 | Scientific validation | Met | `SCIENTIFIC_VALIDATION_REPORT.md`; validation harness **148 pass / 0 fail / 1 blocked**. Meta-analysis validated against published reference values (below); Sobol against analytic Ishigami indices. |
| 4 | Numerical stability | Met | `NUMERICAL_STABILITY_REPORT.md`. Extreme p-values fixed in log space: maximum error **4.8e-13 vs SciPy**; previous cancellation to 0.0 eliminated. |
| 5 | Independent algorithm verification | Met | `INDEPENDENT_ALGORITHM_VERIFICATION.md`; checks re-derived independently of the production code path. |
| 6 | Core science completion | Met | Meta-analysis now implements REML, ML, Paule–Mandel, DerSimonian–Laird, Hartung–Knapp, prediction intervals, meta-regression, influence diagnostics, publication-bias tests and multilevel models, validated against published metafor BCG results (REML tau² = 0.3132, estimate = −0.7145). Sobol indices gained confidence intervals and convergence diagnostics (Ishigami). SIR defect fixed: standard mass action, R0 = 3 attack rate **94.07% vs 94.05%** final-size theory (breaking parameterisation change, documented in `CHANGELOG.md` Unreleased). |
| 7 | Scientific benchmark and preregistration | Partial | **41 tasks** specified and preregistered before agent runs (`BENCHMARK_SPECIFICATION.md`, `BENCHMARK_PREREGISTRATION.md`), hidden ground truth, fixed scoring. Hidden reference answers are **excluded from the public branch push** (see Exclusions) so the benchmark is not leaked. Executed behavioural run deviated from registration (section 19). |
| 8 | Scientific discovery evaluation | Partial | `SCIENTIFIC_DISCOVERY_REPORT.md`: **9 pass / 1 partial / 0 novel claimed**. No discovery/novelty claim is made; out-of-grammar negative arms preserved. |
| 9 | Provenance and research-integrity benchmark | Met | `PROVENANCE_BENCHMARK_REPORT.md`: audit completeness **Sia 10/10 vs plain files 5/10 vs plain files + hashes 9/10**; tamper detection **8/8**. Sealed evaluation: **15/15 tamper experiments** detected, **+17 tests**. Credit belongs largely to hashing, not branding — stated in the report. |
| 10 | Comparative evaluation | Partial | `COMPARATIVE_EVALUATION_REPORT.md`: **12 systems** compared on shared capabilities only, documentation-based vs actually-tested evidence kept separate; no superiority or ranking claim; no head-to-head benchmark was run against other systems. Prior autonomous research systems are described generically, without external-project branding. |
| 11 | Literature adapters | Partial / Blocked (live) | `LITERATURE_ADAPTERS_REPORT.md`. Crossref and arXiv live checks **OK**. OpenAlex and Semantic Scholar live checks returned **HTTP 429** on free/keyless access; optional caller-provided free-key support, retry/backoff, caching and provenance implemented and unit-tested with mocked openers. **Live success with a key is Blocked** — no key is configured and none may be invented; unblocking needs an operator-registered free key. |
| 12 | Security validation | Partial | `SECURITY_VALIDATION_REPORT.md`: **15/20 adversarial probes** passed as specified; remaining limits stated. Sandbox is **process-only isolation**, not a container/VM boundary against hostile code. |
| 13 | Hardware validation | Blocked (GPU) | `HARDWARE_VALIDATION_REPORT.md`: performance/hardware measured on this host; **no GPU present, none validated**, no accelerator claim. |
| 14 | Interface equivalence | Met | `INTERFACE_EQUIVALENCE_REPORT.md`: identical BCG result hash across SDK, CLI, MCP and REST; **19/19 checks** passed. Caveat: all interfaces share one in-process registry, so this proves transport/schema/error/provenance equivalence, not independent reimplementation. |
| 15 | Performance | Met | `PERFORMANCE_REPORT.md`: measured timings/scaling on this host with stated method, overhead shown. GPU: none (section 13). |
| 16 | Cross-domain end-to-end studies | Met | `CROSS_DOMAIN_STUDIES_REPORT.md`: **8 studies** (meta-analysis, causal inference, time-series forecasting, symbolic discovery, algorithm optimization, scientific ML, global sensitivity, systematic literature review pilot) with per-study packages under `studies/phase3/`; synthetic data labelled with ground truth; negative results kept (e.g. no seasonal forecaster; SLR is pilot-only). |
| 17 | Skills/prompts evaluation and ablation | Partial | `ABLATION_STUDY_REPORT.md`: structural audit plus executed tool/document-level ablations. Agent-level skill/prompt ablation remains **Not Yet Tested**; no behavioural improvement claim. |
| 18 | Reproducibility | Met | `REPRODUCIBILITY_GUIDE.md`; study packages carry config, seeds, environment, data, results, evidence, execution graph, hashes, RO-Crate + W3C PROV exports, rerun/validation commands. |
| 19 | Behavioural and multi-agent evaluation | Partial (inconclusive) | `MULTI_AGENT_EVALUATION_REPORT.md`: **24 real trials** (conditions A/B/C/D, means **A 0.967, B 0.950, C 0.983, D 0.983**). Ceiling effect, small n, deviation from preregistered size: result is **inconclusive**, not evidence of improvement or of no effect. |
| 20 | Paper | Partial | Paper rewritten from Phase III evidence only: **35 pages**, Markdown/LaTeX/PDF (`paper/paper.md`, `paper/paper.tex`, `paper/paper.pdf`), AI use disclosed, no unsupported claim, native-instrument framing without external-project names/branding. **Gap:** the PDF/figure binaries predate the final naming/framing pass and are excluded from the text-only branch push; the PDF must be rebuilt from the updated sources before any submission or public release. |
| 21 | Deliverables | Met | Named root reports, matrix, benchmark/discovery/provenance/comparative/security/hardware/interface/performance/cross-domain/ablation/multi-agent reports, reproducibility guide, known limitations, release readiness and this audit are present. |
| 22 | Release readiness | Partial / Blocked | `RELEASE_READINESS_REPORT.md`: wheel built locally (**196,771 bytes**), **not installed and not published** (by instruction); PYTHONPATH smoke passed instead. Fresh sdist, `twine check`, clean-venv wheel install smoke, PyPI name check and Yusuf's upload approval remain outstanding. No submission, upload or DOI is claimed. |
| 23 | Versioning and acceptance | Met (no bump) | Acceptance criteria are not fully met (sections 7, 10–13, 17, 19, 20, 22 partial/blocked), so version **stays 0.2.0** with Unreleased changes documented, including the SIR breaking change. |
| 24 | Integrity, constraints and reporting | Met | Zero paid resources; no fabricated results, references or agent logs; scripted proxies never presented as real agents; blocked items labelled with reasons; negative results preserved; no deletions of prior work (two historical audit files renamed to generic names with content preserved and references updated — see Naming); no merge to main and no external publication without Yusuf's approval. |

## Implemented summary (Phase III)

- Numerical core: log-space extreme p-values (max error 4.8e-13 vs
  SciPy); SIR standard mass-action fix (R0 = 3: 94.07% vs 94.05%
  theory).
- Meta-analysis: REML/ML/Paule–Mandel/DL estimators, Hartung–Knapp,
  prediction intervals, meta-regression, influence, publication-bias
  and multilevel models; BCG/metafor agreement (REML tau² 0.3132,
  estimate −0.7145).
- Sensitivity: Sobol confidence intervals and convergence diagnostics,
  Ishigami recovery.
- Validation harness 148 pass / 0 fail / 1 blocked; capability matrix
  for all 202 tools (3 Independently Validated, 16 Numerically
  Verified, 176 Implemented, 1 Partial, 1 Experimental, 4 Adapter,
  1 Not Yet Tested).
- Benchmark: 41 preregistered tasks, hidden references withheld from
  the public push; discovery evaluation 9 pass / 1 partial / 0 novel
  claimed; provenance 10/10 vs 5/10 vs 9/10, tamper 8/8; sealed
  evaluation 15/15 tamper, +17 tests.
- Behavioural: 24 real trials, A 0.967 / B 0.950 / C 0.983 / D 0.983,
  inconclusive (ceiling).
- Interfaces: identical BCG hash across SDK/CLI/MCP/REST, 19/19.
- Literature: Crossref/arXiv live OK; OpenAlex/Semantic Scholar 429
  blocked on free keys, key support unit-tested.
- Security 15/20 probes with process-only sandbox limit; performance
  measured on this host, GPU none; 8 cross-domain studies;
  comparative study of 12 systems (documentation vs tested separated);
  paper rewritten, 35 pages, MD/LaTeX/PDF.
- Tests: 181 OK, 1 skipped (full-suite run).

## Negative results (preserved, not hidden)

- Behavioural evaluation inconclusive: ceiling effect at n = 24; no
  improvement claim for skills/prompts/tools/provenance conditions.
- Discovery: 1 partial, **0 novel** results claimed.
- OpenAlex and Semantic Scholar live calls rate-limited (HTTP 429);
  live-with-key success unproven.
- Security: 5/20 probes expose stated limits; sandbox is process-only.
- No seasonal (Holt-Winters/SARIMA) forecaster; seasonal study data is
  misspecified for every available forecaster, quantified in Study 03.
- Systematic literature review is a pilot only, not a definitive SLR.
- Provenance advantage is mostly hashing: plain files + hashes score
  9/10 against Sia's 10/10.
- Defects found and fixed are recorded with root causes (p-value
  cancellation, SIR mis-parameterisation, and others in the validation
  reports); old SIR inputs/results are not comparable with new ones.

## Naming and attribution

Per Yusuf's instruction, external-project names/branding appear
exactly once in the repository: a single professional
attribution/acknowledgement in `NOTICE`. Everywhere else — Phase III
deliverables, paper, comparative report, README and public docs — the
capabilities are presented as native Sia instruments, with generic
wording (prior autonomous research systems) where a comparison is
needed and no external framing or repeated naming. Two historical audit files
were renamed with content preserved and all references updated:
`the design documentation` and
`the capability documentation`. A case-insensitive grep
of repo text files finds exactly that single `NOTICE` mention and no
other occurrence, except build artifacts excluded from the push
(`src/*.egg-info/`, `build/`, `dist/`, `__pycache__/`).

**Flagged for Yusuf before merge/release:** the single `NOTICE`
attribution is the minimal legally oriented acknowledgement (project,
organisation, authors, arXiv identifier, Apache-2.0, no copied/bundled
code, no endorsement). Whether Apache-2.0 requires anything further
(e.g. reproducing an upstream NOTICE file, if a derivative-work
obligation were determined to apply) is a legal decision for Yusuf
(and, if needed, counsel); this audit does not claim legal advice.
No other public surface names the external project. Citation titles in the paper/registries were
genericised likewise; authors and arXiv identifiers were retained so
the sources remain identifiable without claiming them as Sia
inventions.

## Exclusions from the public branch push

- `evaluation/phase3/benchmark/hidden/` (including
  `hidden/references.json`): **excluded deliberately** — the repo is
  public and pushing hidden reference answers/rubrics would leak the
  benchmark and invalidate future agent runs.
- Binaries (PDF/PNG/wheel/sdist), `.github/workflows/`,
  `__pycache__/`, `dist/`, `build/`, `*.egg-info/`: excluded (text-only
  UTF-8 snapshot). Consequence: `paper/paper.pdf` and figures on the
  branch remain the inherited main versions until rebuilt and pushed
  through a binary-capable route; likewise the two renamed audit
  files' old names, inherited from main, require explicit deletion on
  the branch (snapshot pushes cannot delete) — see branch/PR notes.

## Remaining work

1. Yusuf decision: confirm the single `NOTICE` attribution is the
   minimal legally required form (flagged above); 0.3.0 acceptance
   or continued 0.2.0.
2. Operator-registered free OpenAlex/Semantic Scholar keys, then live
   re-validation with keys.
3. Behavioural study at preregistered scale with harder,
   non-ceiling tasks and blinded scoring; agent-level ablation.
4. Rebuild paper PDF/figures from updated sources; binary-capable
   push; delete old-named audit files on the branch if not already
   removed.
5. Release: fresh sdist + wheel, `twine check`, clean-venv wheel
   install smoke, `MANIFEST.in` check, PyPI name check, TestPyPI
   rehearsal, Yusuf upload approval.
6. GPU validation on GPU hardware; container/VM sandbox boundary if
   hostile-code isolation is ever claimed; seasonal forecaster;
   definitive SLR with database access/full texts/dual screening.

## Limitations

See `KNOWN_LIMITATIONS.md` for the full list. Headlines: most tools
are Implemented, not Independently Validated (176/202); review tools
are deterministic checklists, not peer review; causal/meta estimators
return assumptions and do not create identification; retrieval core is
lexical without optional embedding adapters; symbolic math needs
optional SymPy; single-host execution; novelty is never established
by search failure; behavioural, literature-live, GPU and
install-from-wheel evidence gaps are stated above, not smoothed over.
