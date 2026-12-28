# Numerical Stability Report — Phase III (core science track)

Date: 2026-12-28. Environment: Python 3.12, scipy 1.11.4 / numpy 1.26.4
available as *reference only*; the shipped code is stdlib-only
(`src/sia/numerics.py`, new). Zero paid services.

## The p-value = 0.0 defect: root cause

Three separate cancellation/underflow sites produced exactly `0.0`
p-values for finite test statistics — a value no finite statistic can
produce:

1. **Normal tail as `2*(1 - cdf(|z|))`** (`phase2_stats._two_sided_p_from_z`,
   `phase2_discovery.replication_analyze`). In double precision
   `cdf(z)` rounds to exactly 1.0 once the true tail is below ~1e-16
   (|z| ≳ 8.3), so the subtraction catastrophically cancels:
   `2*(1-NormalDist().cdf(10)) == 0.0`, while the true two-sided p is
   1.52e-23.
2. **Chi-square tail as `1 - P(a, x)`** (`_chi2_sf` via `_gammainc_reg`):
   same cancellation for large Q / Ljung-Box statistics.
3. **Incomplete-beta front factor `exp(log_bt)`** (`_betainc`): underflows
   to 0.0 for extreme t statistics, zeroing the t tail even though the
   log tail is a perfectly ordinary number (e.g. log p ≈ -1827).

## Fix

New `src/sia/numerics.py`: every tail is a **survival function evaluated
directly, in log space**:

- Normal: `0.5*erfc(z/√2)` while representable, else optimally truncated
  asymptotic Mills-ratio series in log space.
- Regularised incomplete beta: Lentz continued fraction with the front
  factor kept as a logarithm; the branch always evaluates the smaller
  tail directly (no `1 - …`).
- Regularised upper incomplete gamma Q(a,x): series for P when
  x < a+1 (then `log1p(-P)`), continued fraction for Q directly
  otherwise, in log space.
- Student-t / chi-square / F log survival functions built on the above,
  with an extreme-tail asymptotic branch for t when x = df/(df+t²)
  underflows.

Tools now return **`log_p_value`** (natural log) alongside `p_value`
(meta pool/regression/subgroup/funnel Egger, coefficient tables, AIPW,
Ljung-Box, Welch t-test as `log_p_value_two_sided` +
`p_value_underflow`, replication analysis). `p_value` underflows to
0.0 only below the double range (log p < ≈ -744.44); in that case
`log_p_value` is finite and authoritative. The Welch t-test and
descriptive CI no longer need scipy at all.

## Validation vs SciPy (measured 2026-12-28)

- Grid of 155 log-survival comparisons (normal z∈[0,36.6], t, chi-square):
  **max |log sf − scipy logsf| = 4.8e-13** over the 154 cases where
  scipy itself returns a finite value.
- One grid case is a **negative result for the reference**: scipy
  `chi2.logsf(5000, 100)` returns `-inf`; Sia returns **-2261.168**
  (continued-fraction Q in log space). Reported, not hidden.
- Extreme tails stay finite: log two-sided p at z=40 is -803.9
  (p underflows, log does not); z=1000, t=1e6 (df=1), F=1e8 all finite.
- Limits/invalid: sf(+∞)=0, sf(-∞)=1, t_sf(0)=0.5, chi2_sf(0)=1;
  NaN statistic or df ≤ 0 raise `ValueError` (structured tool errors
  upstream), never a silent 0/NaN p-value.
- Degenerate perfect-fit coefficients (SE=0) report p=0 / log p=-∞
  explicitly labelled as the limiting value, not a measured tail.

Tests: `tests/test_phase3_core_science.py::TestLogPValues` +
`test_t_test_extreme_log_p` (log p = -1826.5, p underflow flagged).

## Other numerical defects found & fixed in this track

| Defect | Fix |
|---|---|
| `effect_sizes` ZeroDivisionError (crash) when both groups constant | structured `ExecutionError: zero_variance`, d/g stated undefined |
| `describe`/`t_test`/`regression`/causal diff-in-means propagated NaN silently | finite-input validation, NaN/Inf rejected |
| `bayesian_beta` improper prior (α=0) returned NaN credible interval | prior must be proper; CI by incomplete-beta inversion (stdlib) |
| `integrate` failed on integrable endpoint singularities (1/√x, log x) | tanh-sinh (double-exponential) fallback: ∫₀¹dx/√x = 2.0, ∫₀¹log x dx = -1 to 2e-16 |
| `derivative` at a kink returned 0 with error 0 | one-sided derivatives + `possibly_nondifferentiable` flag |
| `ode_rk4` stiff/unstable step returned garbage silently (y=4e24 for -100y) | step-doubling error estimate + stability warning |
| `uncertainty.monte_carlo` accepted std<0; heavy-tail mean unflagged | validation; MC SE + heavy-tail warning |
| `ts_stationarity` constant series → singular-matrix crash | clear validation error |
| `causal.propensity` perfect separation unflagged | `separation_warning` (positivity violation) |
| Sobol Halton A/B index-offset made B a near-copy of A in base 2 (S1(x1) collapsed to 0 on Ishigami) | disjoint prime bases + Cranley-Patterson rotation; S1 error then ~0.005 |

## Remaining known limits (honest)

- `p_value` itself still underflows below ~5e-324 by IEEE-754
  necessity; only `log_p_value` is meaningful there.
- Tanh-sinh hit its level cap on ∫₀¹dx/√(1-x²) (error 1.5e-8,
  `error_estimate: None` reported rather than invented).
- Noncentral-t power still uses scipy when present, else numerical
  integration of the definition (labelled in output).
