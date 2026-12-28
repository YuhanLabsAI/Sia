# Scientific Validation Report — Phase II Track F

Algorithm-vs-reference validation from benchmarks + demonstrations + tests.
Every number below was measured in this track's runs (artifacts cited);
failures would be recorded as failures — none occurred in the Phase II
benchmark set, and the limits of that statement are stated explicitly.

## Environment

Python 3.12.3, Linux-7.0.0-58-generic-x86_64-with-glibc2.39, 4 CPUs, Sia
0.2.0 (50 engines, 202 tools),
numpy 1.26.4, scipy
1.11.4, sympy
1.12. Zero spend: no paid models/APIs,
no GPU, no network. Benchmark repeats: 5 (median time
reported). Seeds: {'did': 20261228, 'iv': 20261229, 'aipw': 20261230, 'sobol': 42, 'timeseries': 7}.

## Benchmarks vs known references (`BENCHMARK_RESULTS.json`)

Phase II: **10/10
passed** pre-stated tolerances. Legacy baselines: A native
7/7 ok, C toolkit
7/7 ok (errors at machine precision
on integral/ODE/dedup/graph/symbolic-regression fixtures).

| task | tool | value | reference | abs error | tolerance | verdict | median s |
|---|---|---|---|---|---|---|---|
| phase2-meta-analysis-reference | sia.meta.pool | 0.304082 | 0.304082 | 0 | 1e-09 | PASS | 0.0025 |
| phase2-power-analysis-reference | sia.stats.power_analysis | 0.80146 | 0.8015 | 4.04421e-05 | 0.0005 | PASS | 0.0048 |
| phase2-causal-did-known-effect | sia.causal.difference_in_differences | 2.55063 | 2.5 | 0.0506319 | 0.35 | PASS | 0.0133 |
| phase2-causal-iv-known-effect | sia.causal.instrumental_variable | 2.95172 | 3 | 0.0482831 | 0.5 | PASS | 0.1595 |
| phase2-causal-aipw-known-effect | sia.causal.aipw | 2.05313 | 2 | 0.0531306 | 0.25 | PASS | 0.3353 |
| phase2-sobol-ishigami | sia.sensitivity.sobol | 0.0451033 | 0 | 0.0451033 | 0.08 | PASS | 1.7279 |
| phase2-timeseries-forecast-vs-naive | sia.timeseries.forecast | 0.242039 | 1 | 0.757961 | None | PASS | 0.0124 |
| phase2-sealed-tamper-detection | sia.sealed.seal+verify | 2 | 2 | 0 | 0 | PASS | 0.0003 |
| phase2-ablation-factorial-interaction | sia.ablation.factorial_analyze | 4 | 4 | 0 | 1e-09 | PASS | 0.0001 |
| phase2-publishing-export-correctness | sia.publishing.export_*+audits | 7 | 7 | 0 | 0 | PASS | 0.0005 |

Key readings: meta-analysis fixed-effect and DL tau² match independent
hand formulas exactly (abs error 0 / 0);
power 0.80146 vs reference
0.8015 (error 4.04421e-05);
causal estimators recover known synthetic effects (DiD
2.55063 vs 2.5, IV
2.95172 vs 3.0, AIPW
2.05313 vs 2.0, all CIs
containing truth); Sobol worst-index error
0.0451033 vs analytical Ishigami indices at
base_samples=4096; Holt holdout RMSE is
0.242039× naive; sealed
verification detects 2/2 tamperings; factorial interaction exactly 4.0;
publishing exports pass 7/7
correctness checks (escaping, hashes, PDF magic, audits).

## Demonstrations (all six run; reports in `demonstrations/reports/`)

1. **Algorithm discovery:** GP symbolic regression recovered
   `((x + ((x * x) - (x - x))) + (x + 1.0))` ≡ (x+1)², held-out MSE
   0 vs linear 3.49141
   and mean 22.0539; exact extrapolation
   at x=-3,4,5.
2. **Optimization:** Nelder-Mead on Rosenbrock: f=1.33862e-05
   (tol 1e-4, 72 iters) →
   f=2.4146e-13 (tol 1e-12,
   106 iters);
   evolutionary f=0.000125529; grid baseline
   f=0.000700688.
3. **Statistical uncertainty:** n=64/group for
   80% power (achieved 0.80146); realized Cohen d
   0.501512 (true 0.5); calibration ECE
   0.0298996, Brier 0.198697;
   Monte Carlo 95% CI coverage 0.939
   (1000 reps, nominal 0.95).
4. **Evidence synthesis (SYNTHETIC studies):** random-effects estimate
   0.403138 CI
   [0.3190932595582473, 0.48718323545867903] (true 0.4), I²
   28.745%, tau
   0.0780473 (true 0.15); forest/funnel SVG
   artifacts generated.
5. **Controlled comparison + sealed evaluation (full SRP lifecycle):**
   dev MSE mean 12.9641 / linear 1.84202
   / quadratic 0.248501; sealed final MSE
   0.214578 vs linear baseline
   2.08004; tampering detected; PROV/RO-Crate
   exported.
6. **Manuscript generation:** Markdown/LaTeX/PDF/BibTeX from
   `BENCHMARK_RESULTS.json` (sha256 bd72456d5ed11a52…);
   checks {'citation_audit_clean': True, 'claim_audit_clean': True, 'pdf_magic_bytes': True, 'markdown_sha256_matches': True, 'latex_sha256_matches': True, 'benchmark_sha256_recorded': True}.

## Tests

`python3 -m unittest discover -s tests` run in this track: **143 tests,
OK (1 skipped)**. (The track brief cited 126 at assignment time; concurrent
tracks added tests. The count above is the measured one at report time.)

## What this does NOT establish

- Correctness beyond the tested fixtures/tolerances/seeds; synthetic
  known-effect recovery does not validate real-data causal claims
  (identification assumptions remain the host agent's responsibility).
- Any host-agent LLM behavioral improvement (proxy only; LLM evaluation
  and Baseline D BLOCKED — see `HOST_AGENT_EVALUATION_REPORT.md`).
- Novelty, causality from fit, or publication readiness of any demo.
- Performance at scale: timings are single-machine medians on small
  fixtures (Sobol is the slowest at
  1.73s median).

---

# Phase III — Core Science Track (2026-12-28, appended; Phase II text above preserved)

## What changed
- `src/sia/numerics.py` (new): log-space survival functions
  (normal/t/chi-square/F, incomplete beta/gamma). Fixes the
  p-value = 0.0 cancellation defect; tools return `log_p_value`.
  Detail: `NUMERICAL_STABILITY_REPORT.md`.
- `src/sia/meta_analysis.py` (new): FE/DL/Paule-Mandel/ML/REML τ²,
  Hartung-Knapp (+adhoc), prediction intervals (z / t_{k-p} /
  Higgins-Thompson-Spiegelhalter, labelled), meta-regression with
  QM/QE/R², influence diagnostics, publication-bias suite
  (Egger/Begg/trim-and-fill/fail-safe N/PET-PEESE), three-level
  multilevel model. Wired into the existing meta tools (tool count
  unchanged at 202; default estimator now REML, all estimators
  reported side by side).
- Sobol: raw unclipped indices (already), plus sampling SEs,
  nested-prefix convergence, optional second-order indices,
  Halton quasi-random sampling, plausibility warnings.
- Edge defects fixed across estimators (zero-variance crash, NaN
  propagation, improper prior, endpoint-singular integrals, kink
  derivative, stiff ODE, separation warning, constant series).

## Validation numbers (measured)
- Meta-analysis BCG vs published metafor: REML τ²=0.3132,
  estimate -0.7145 (SE 0.1798), I²=92.22%, Q=152.2330; DL and
  ablat meta-regression likewise match printed digits
  (`INDEPENDENT_ALGORITHM_VERIFICATION.md`).
- Sobol Ishigami Halton N=8192: S1=(0.314,0.444,0.002),
  ST=(0.553,0.442,0.246), S13=0.242 vs analytic
  (0.3139,0.4424,0)/(0.5576,0.4424,0.2437)/0.2437.
- Log tails vs scipy: max error 4.8e-13 (154 finite comparisons);
  scipy `-inf` where Sia is finite in 1 extreme case (preserved).
- Capability matrix: `CAPABILITY_VALIDATION_MATRIX.csv`, all 202
  tools classified (3 Independently Validated, 16 Numerically
  Verified, 176 Implemented, 1 Partially Implemented,
  1 Experimental, 4 Adapter Only, 1 Not Yet Tested).

## Tests
- New: `tests/test_phase3_core_science.py` — 25 tests, all passing.
- Full suite at track end: 168 tests, 1 skipped, **1 failure in
  `test_sia.TestResearch.test_literature_tools`** (dedup kept_count
  3 != 2) — in `research.py`, concurrently modified by another
  track during this run; not in core-science files. Flagged for
  the parent/other track, not silently fixed here.

## Blocked / negative results
- R/metafor and SALib not installed → direct runs **Blocked**;
  published metafor values + analytic Sobol indices used instead.
- Naive Halton offset sampling collapsed an Ishigami index to 0;
  caught, fixed, regression-tested (preserved in reports).
- Tanh-sinh level cap on ∫₀¹dx/√(1-x²): error 1.5e-8,
  error estimate reported as unavailable, not invented.
