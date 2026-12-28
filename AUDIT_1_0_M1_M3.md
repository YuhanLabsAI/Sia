# Sia 1.0 M1–M3 audit/validation (working copy)

Base: v0.3.0 tree (`sia-clean/phase-iii`), copied to this directory.
No paid services used. Inventory and defect claims below were checked
by running the code, not by reading documentation counts.

## Actual counts (runtime-verified)

- 50 engines, 202 tools, 23 SRP operations (`SiaLab.capabilities()`),
  consistent with `schemas/tool-registry.json` (50/202/23, identical
  tool-id set) and `CAPABILITY_VALIDATION_MATRIX.csv` (202 rows,
  identical id set, no duplicates).
- 37 skills / 29 prompts in `SKILLS_REGISTRY.json` /
  `PROMPTS_REGISTRY.json` (all paths exist, all tool references
  resolve); 16 domain packs (all tool references resolve);
  27 algorithms in `ALGORITHM_REGISTRY.json`.
- **Defect found:** runtime discovery reported 38 skills / 30 prompts
  because `list_skills`/`list_prompts` counted `skills/README.md` and
  `prompts/README.md` as a skill/prompt. Fixed; runtime now 37/29.
- Tests: 8 files, 181 tests before this audit (1 skipped: live
  network, opt-in). Every one of the 202 tool ids is named in tests/.
  After this audit: 9 files, 203 tests, 1 skipped, all passing.
- 13 of 50 engines have exactly 1 tool; statistics is largest (18).

## Capability matrix status (202 tools)

Before: 176 Implemented, 16 Numerically Verified, 3 Independently
Validated (meta pool, meta-regression, Sobol), 4 Adapter Only
(OpenAlex/Crossref/arXiv/Semantic Scholar search), 1 Partially
Implemented (propensity), 1 Experimental (symbolic regression),
1 Not Yet Tested (literature chronology — now tested, moved to
Implemented; matrix is 177/16/3/4/1/1/0).

Honest limits of the matrix itself: 176 rows say performance "not
benchmarked"; 201 rows share one generic evidence string; unit
coverage is mapped by test file, not per-tool assertions. Skills and
prompts are all `defined_not_yet_benchmarked` (36/37 skills have an
executed worked example, 1 skipped for network authorization).
OpenAlex live success remains unproven (keyless budget/429);
GPU unvalidated; sandbox is process isolation, not a VM boundary;
no seasonal forecaster; propensity matching SE ignores propensity
estimation (labelled in output) — hence Partially Implemented stays.

## Critical defects found and fixed (each with a regression test)

In `tests/test_audit_regressions.py` (22 tests):

1. Skills/prompts overcount (README counted) — 38/30 → 37/29.
2. OLS via normal equations reported identified designs singular
   (covariate offset 1e9, scale 1e-9) and missed exact collinearity
   in AR orders 4–5. `_ols` now uses Householder QR on the weighted,
   column-scaled design (ridge as augmented rows); auto AR selection
   skips singular candidate orders instead of crashing/returning
   garbage.
3. AR order selection compared AIC across different estimation
   samples (order p on n−p points, order 0 on n). Now compared on a
   common sample, winner refit on its full sample (`aic_common_sample_n`
   reported).
4. One-sided power normal approximation used |ncp|: effect opposite
   the alternative reported power 0.81 instead of ~0. Now signed.
5. Propensity balance SMD reported 0.0 (perfect balance) for a
   covariate constant within arms but differing between arms; now
   infinite (null) with an explicit `balance_warning`. Negative
   `caliper_sd` and arm-emptying trimming now rejected.
6. Rosenbaum sign-score bound overflowed (`OverflowError`) at
   n=2000 pairs via direct `comb()` sum; now incomplete-beta form
   (matches SciPy `binom.sf`). Invalid odds ratio / baseline risk /
   CI limit now structured validation errors (were math-domain crash
   or silently wrong E-value).
7. Change-point prefix-sum SSE catastrophically cancelled at mean
   offset 1e9 (unit shift vanished); series now centred before
   prefix sums. Negative `penalty_factor` rejected (was splitting
   every minimum segment).
8. DiD cluster-robust inference used n−p df instead of G−1, accepted
   a `unit` list of the wrong length (silently clustering on a
   subset, SE 0, p 0), and single-cluster input. All fixed/validated;
   `inference_df`/`n_clusters` reported.
9. IV: `covariate_names` length mismatch crashed with `IndexError`;
   perfect first stage reported F=null with a "weak instrument"
   reading. Both fixed.
10. Effect-size 2×2 table invented an empty arm via the 0.5
    correction (risks 0.5/0.5, RD CI beyond [−1,1]) and accepted
    fractional counts. Both rejected.
11. Bayesian beta MAP returned null at the boundary (0 successes →
    MAP 0; all successes → MAP 1). Fixed, including a<1/b<1 and
    uniform cases staying null.
12. Simple regression perfect fit returned null t/p; now p=0
    (nonzero slope) / p=1 (zero slope).
13. KPSS negative lags silently accepted; negative ridge lambda in
    cross-validation accepted; unbounded Monte Carlo `samples` /
    bootstrap replicates (0 crashed with `IndexError`). All bounded/
    validated; MC median/percentiles now interpolated quantiles.
14. `KNOWN_LIMITATIONS.md` header still said release 0.2.0; updated
    to 0.3.0 with the older sections labelled as the record then.

## Not fixed here (needs a decision or larger work)

- Propensity: greedy order-dependent matching; paired SE ignores
  propensity estimation/matching discrepancy; IPW SE treats scores
  as known. Estimand/SE upgrade (Abadie–Imbens) is real work.
- Behavioural evaluation of skills/prompts with a host agent: not
  run (zero-paid constraint); no improvement claim is supportable.
- OpenAlex/Semantic Scholar live success with a key: unproven here.
- Performance benchmarking for the 176 unbenchmarked tools; GPU
  validation (no GPU host); seasonal forecasting (Holt–Winters/
  SARIMA absent, documented).
- Matrix evidence column is generic for 201/202 rows; per-tool
  evidence links would make the matrix auditable row by row.

## Files changed in this copy

- `src/sia/lab.py` (README exclusion), `src/sia/phase2_stats.py`
  (QR OLS, AR AIC, power, SMD/propensity, Rosenbaum/sensitivity,
  change-points, DiD, IV, effect table, KPSS, ridge validation),
  `src/sia/compute.py` (MAP, regression perfect fit, MC/bootstrap
  bounds and quantiles), `tests/test_audit_regressions.py` (new),
  `CAPABILITY_VALIDATION_MATRIX.csv` (chronology row),
  `KNOWN_LIMITATIONS.md` (version header), this report.

## Test evidence

- Before fixes: `python3 -m unittest discover -s tests` →
  181 tests, OK, 1 skipped (live network opt-in).
- After fixes: 203 tests, OK, 1 skipped (~32 s). The one failure
  during the work (auto-AR on an exact-recurrence series) was a real
  defect exposed by QR singularity detection and is covered by
  `test_ar_auto_skips_singular_orders`.
