# Sia 1.0 Final Evaluation Report

Date 2026-12-28. Base: `sia-clean/phase-iii` copied to
`~/workspace/sia-1.0/work-eval/` (616 files). All new work under
`evaluation/final_1_0/`. Preregistration: `PREREGISTRATION.md`, written
before the runs below. No paid models, $0 cost, negative results kept.
Code version in the evaluation copy was 0.3.0 (50 engines / 202 tools
at runtime); the integrated 1.0.0 tree ships 210 tools / 29 SRP
operations. Results below are reported as measured on that copy and
are not re-dated as 1.0.0-code measurements.

**Public-tree exclusion:** hidden benchmark answers are deliberately
not in this repository: `benchmark_v2/hidden/`, the task generator
(which contains planted truths), and `pilot/hidden_refs.json` are
withheld by the evaluator. `benchmark_v2/MANIFEST.sha256` is retained
as the pre-run seal record; entries for withheld files cannot be
verified from the public tree alone, by design.

## Headline (including negatives)

| Item | Result |
|---|---|
| Benchmark suite v2 | 24 harder tasks (16× difficulty 5, 8× difficulty 4; v1: 41 tasks, 14×5, 2×2), 7 data files, 29 hidden numeric refs, 93 rubric criteria, hidden answers physically separated + SHA-256 manifest verified |
| Pilot A–E | Attempt 1: 22/25 within tolerance (3 Sobol parser failures). Attempt 2 after fix: **25/25 ceiling in all conditions — no discrimination, no efficacy claim** |
| Utility | Tools slower on easy tasks (6.2–7.4 s solver time C/D/E vs ~0.001 s A/B); artifact completeness higher in D/E by construction; tokens not estimable |
| Provenance | Sia 10/10, detect 8/8, cause 8/8; conventional 5/10, 6/8, 4/8; conventional+hashes 9/10, 8/8, 8/8 (hashes are the active ingredient) |
| Sealed | 15/15 scenarios as expected; 17/17 unit tests (unittest; pytest absent) |
| 10 case studies | 10/10 exit 0 in 43.21 s; 7/10 hash-identical; 3 diagnosed (timings, timestamps, BCG version drift 0.2→0.3 + small numeric drift) |
| Ablations | Rerun hash-identical to snapshot; 20-seed A1 extension full −0.069 / naive −1.367 / mediator −0.351 |
| Confirmatory agent efficacy | **BLOCKED / not estimated**: needs independent agents, ≥3 trials/task/condition, blinded judges, authorised budget. Pilot is feasibility only |

## 1. Benchmark suite v2 (harder, preregistered, hidden separated)

`benchmark_v2/tasks.json` (public) + `benchmark_v2/data/` (7 files);
`benchmark_v2/hidden/references.json` + `generate_tasks.py` are
evaluator-only (generator contains planted truths). References computed
by closed forms/NumPy/planted truth, never by Sia. Domains: statistics 4,
economics 4, ML 3, systematic review 3, data science 3, mathematics 2,
physics 2, uncertainty 1, research integrity 1, reproducibility 1.
Every task combines ≥2 traps (e.g. Simpson+collider+mediator,
multiplicity+winner's curse, staggered DiD+pre-trend equivalence,
leakage+drift, MNAR+duplicates+unit errors, correlated Sobol).
`MANIFEST.sha256` over tasks/data/hidden/generator/preregistration
verified with `sha256sum -c` (all OK). `scoring.py` self-test: exact
references score 1, perturbed score 0, on all 17 tasks with numeric
refs; rubric arithmetic verified on all 24. No hidden-reference strings
found in public tasks/data (grep check). Sealing proves references were
fixed before a run; isolation from the evaluated agent remains the
evaluator's responsibility. Designer-rated difficulty is uncalibrated —
the pilot ceiling on easier families suggests v2's difficulty-5 tasks
are needed, but that is a hypothesis, not a measurement.

## 2. Pilot real-agent A–E (feasible, free, honest)

One host agent (same agent in all conditions), 5 families
(meta DL, causal ATE, Sobol ST, BH multiplicity, Simpson standardised
RD) × 5 conditions (A native, B guidance-only, C tools-only, D full
Sia, E full+verification/audit/seal), isomorphic variant per condition,
n=1/cell, designer=solver, sequential, deterministic scoring against
hidden refs after answer hashing. Full numbers in
`utility/UTILITY_METRICS.md`; raw runs in `pilot/pilot_results.json`
(attempt 2) and `pilot/pilot_results_attempt1.json` (attempt 1, kept).

What it shows: the A–E protocol is executable end-to-end at zero cost;
tool result shapes caused real failures that a competent agent must
diagnose (recovery recorded); verification in E flagged a genuine
0.053 AIPW-vs-OLS disagreement. What it does not show: any effect of
Sia on agent quality (ceiling, no independence, no blinding).

## 3–6. Provenance, sealed, case studies, ablations

See `utility/UTILITY_METRICS.md` for measured numbers and
`provenance/`, `sealed/`, `case_studies/`, `ablations/` for raw rerun
outputs and logs. Prior-result snapshot (18 files) in
`prior_results_snapshot.json`, taken before any rerun.

## Deviations and errors (all kept)

1. Generator first run failed: `np.trapezoid` absent in NumPy 1.26.4;
   fixed to `np.trapz`, regenerated. One task's difficulty was set
   5→4 and two data files were upgraded from notes to real generated
   data **before any pilot run**, to match the preregistered 16/8 split.
2. Pilot attempt 1 failures/fallbacks as above; attempt 2 is a recovery
   rerun, not a replacement — both are reported.
3. pytest not installed; sealed tests run via unittest (17/17).
4. BCG case-study drift vs snapshot (version + small numeric) kept.
5. Tokens, agent reasoning time per condition, and judge-based rubric
   scores: not measured / not estimable in this setup — reported as
   missing, never as zero or invented.

## What would make this confirmatory

Run benchmark v2 (or v1) with ≥3 independent trials per task per
condition, fresh contexts, agents that have not seen hidden refs or the
generator, blinded double-scoring ≥20%, and the analysis in
`BENCHMARK_PREREGISTRATION.md`. Until then, claims are limited to:
instruments compute correctly on these checks, provenance/sealed
mechanisms detect the tested tampering, case studies rerun, and the
laboratory's utility cost/benefit on easy tasks is overhead for
completeness — measured, not asserted.
