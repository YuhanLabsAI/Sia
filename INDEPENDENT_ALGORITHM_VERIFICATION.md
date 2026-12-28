# Independent Algorithm Verification — Phase III (core science track)

Date: 2026-12-28. R/metafor and SALib are **not installed** in this
environment (checked: no `R`/`Rscript`, `import SALib` →
ModuleNotFoundError) — direct cross-implementation runs against them are
**Blocked**; instead meta-analysis is verified against *published*
metafor output values and Sobol against *analytic* indices. SciPy
1.11.4 is available and used as a reference for distribution tails.
Nothing below is fabricated; every number was measured in this track
(tests in `tests/test_phase3_core_science.py`, 25 tests).

## 1. Meta-analysis vs published metafor (BCG vaccine, Colditz et al. 1994)

Data: 13 trials from metafor `dat.bcg` (counts + absolute latitude),
log risk ratios. Published values: Viechtbauer (2010), JSS 36(3), and
the metafor project worked example (metafor-project.org, accessed
2026-12-28).

| Quantity | Published (metafor) | Sia (measured) |
|---|---|---|
| REML τ² (SE) | 0.3132 (0.1664) | 0.3132 (0.1664) |
| REML estimate (SE) | -0.7145 (0.1798) | -0.7145 (0.1798) |
| REML I² / H² | 92.22% / 12.86 | 92.22% / 12.86 |
| Q (df=12) | 152.2330 | 152.2330 (log p < -50, finite) |
| REML prediction interval (RR) | 0.15–1.55 | 0.15–1.55 (z variant) |
| DL τ² | 0.3088 | 0.3088 |
| DL estimate (SE), I², H² | -0.7141 (0.1787), 92.12%, 12.69 | identical to printed digits |
| FE estimate (SE) | -0.4303 (0.0405) | -0.4303 (0.0405) |
| Meta-regression ablat: τ² | 0.0764 | 0.0763–0.0764 |
| intercept (SE) / slope (SE) | 0.2515 (0.2491) / -0.0291 (0.0072) | identical to printed digits |
| QE (df=11) / QM (df=1) | 30.7331 / 16.3571 | 30.7331 / 16.3582 (Δ=0.001, their τ² printed rounded) |
| I² residual / R² | 68.39% / 75.62% | 68.39% / 75.6% |

All five τ² estimators on BCG (Sia, side by side in `sia.meta.pool`):
FE τ²=0, DL 0.3088, Paule-Mandel 0.3181, ML 0.2800, REML 0.3132;
Hartung-Knapp SE (REML) 0.1808 vs model SE 0.1798 (q=1.011, df=12).
ML/REML maximise the exact profile (restricted) log-likelihood
(golden-section on log τ² + boundary); PM solves Σwᵢrᵢ²=k-p.
Homogeneous fixture: all estimators return τ²=0 at the boundary.

Diagnostics: Egger intercept test on BCG p=0.1887; Begg rank,
trim-and-fill (L0; imputes ≥1 and moves estimate toward the precise
studies on a constructed asymmetric fixture; imputes 0 on BCG),
Rosenthal fail-safe N, PET/PEESE; influence: leave-one-out refits
(incl. τ²), externally studentised residuals, hat values, Cook's
distance, DFFITS, covratio, Baujat coordinates.

Multilevel (three-level, `clusters` on `sia.meta.pool`): profile
REML over (τ²_within, τ²_between) with boundary candidates.
Simulation recovery (20 clusters × 4, true τ²_between=0.25,
τ²_within=0.09, μ=0.5, seed 7): estimated 0.286 / 0.079, μ̂=0.336
(SE 0.126). One seeded recovery, not a coverage study — labelled as such.

## 2. Sobol vs analytic indices (SALib Blocked — not installed)

Ishigami (a=7, b=0.1), analytic S1=(0.3139, 0.4424, 0),
ST=(0.5576, 0.4424, 0.2437), S13=0.2437:

| Sampling | N | S1 measured | ST measured | S13 |
|---|---|---|---|---|
| random (seed 2) | 8192 | 0.334 / 0.438 / **-0.011 raw** | 0.564 / 0.439 / 0.246 | 0.227 |
| Halton (seed 2) | 8192 | 0.314 / 0.444 / 0.002 | 0.553 / 0.442 / 0.246 | 0.242 |

Sobol g-function (a=0,1,4.5) analytic S1=(0.724, 0.181, 0.024)
recovered within 0.02 (Halton, N=16384); linear model known shares
(0.2, 0.8) in unit tests. Indices are reported **raw and unclipped**
(negative S1 preserved and flagged as sampling noise), with bootstrap
CIs, bootstrap sampling SEs, nested-prefix convergence diagnostics
(N/4, N/2, N from the same sample), optional second-order indices,
and plausibility warnings when raw indices leave [0,1].
Negative result preserved: naive Halton index-offset sampling
collapsed S1(x1) to exactly 0 (A/B near-duplicates in base 2) —
caught by this validation, fixed with disjoint prime bases +
Cranley-Patterson rotation, regression-tested.

## 3. Distribution tails vs SciPy

See `NUMERICAL_STABILITY_REPORT.md`: max |log sf − scipy logsf|
= 4.8e-13 over 154 finite grid comparisons; scipy returns `-inf` for
chi2.logsf(5000,100) where Sia returns -2261.168.

## 4. Estimator edge/degenerate audit (summary)

Probed normal/edge/degenerate/invalid inputs across causal,
statistical inference, Bayesian, time-series, optimization, symbolic
regression, numerical integration, DOE and UQ tools. Defects found
and fixed are listed in `NUMERICAL_STABILITY_REPORT.md` (zero-variance
effect sizes crash, NaN propagation, improper-prior NaN CI, endpoint
singularities, kink derivative, stiff ODE silence, negative MC std,
constant-series stationarity crash, unflagged propensity separation).
Correct behaviour confirmed e.g.: power at d=0 equals α; permutation
test on identical groups p=1; bootstrap on constant data CI=[5,5]
with BCa=None; queue ρ≥1 instability warning; sample-size d=0
rejected. Full per-tool status: `CAPABILITY_VALIDATION_MATRIX.csv`
(202 tools: 3 Independently Validated, 16 Numerically Verified,
176 Implemented, 1 Partially Implemented, 1 Experimental,
4 Adapter Only, 1 Not Yet Tested — `sia.literature.chronology` has
no literal test reference).

## Blocked / not done (explicit)

- **Blocked:** R/metafor and SALib direct runs (not installed; zero-spend
  rule, no installs performed). Published/analytic references used instead.
- No coverage simulation for HK intervals or multilevel variance
  components beyond the single seeded recovery above.
- Performance: `sia.meta.pool` (all 5 estimators) ≈0.084 s/call on BCG;
  Sobol Halton N=8192 + S2 + 100 bootstraps ≈4.6 s (65,536 model
  evaluations). Other tools not benchmarked in this track.
