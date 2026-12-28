# Algorithm Correctness Spot-Verification (Track B)

Free host agent, Sia 0.2.0, **cost USD 0**, 2026-12-28. Fresh seeds
throughout (different from the shipped benchmark fixtures, so this is not a
rerun of `BENCHMARK_RESULTS.json`). Script: `algorithm_verification.py`;
machine-readable results: `algorithm_verification.json`
(sha256 ce131cbb6de44394016474160c1a9cddb7c248902bf218114bb99d02fc0bbcc5).
Environment: Python 3.12.3, Linux x86_64, 4 CPUs, numpy 1.26.4,
scipy 1.11.4.

**Result: 41/41 checks passed** at pre-stated tolerances. Every number
below is measured; synthetic data are labelled synthetic.

## Meta-analysis pooling vs hand calculation

Fixture effects [0.12, −0.05, 0.44, 0.31, 0.02], SEs [0.08, 0.15, 0.11,
0.20, 0.06]. Independent hand formulas vs `sia.meta.pool`:

| Quantity | Sia | Hand reference | Abs error |
|---|---|---|---|
| FE estimate | 0.11294159118727051 | 0.11294159118727051 | 0.0 |
| Q | 13.39833113287094 | 13.39833113287094 | 0.0 |
| tau²_DL | 0.023689711025404306 | 0.023689711025404306 | 0.0 |
| RE_DL estimate | 0.15387941692425314 | 0.15387941692425314 | 0.0 |
| I² | 70.14553558699144% | 70.14553558699144% | 0.0 |

Plus the BCG study (separate report): FE/Q/I² vs published metafor values
agree to ≤3.91e-05 (published values are 4-dp rounded).

## Power analysis vs independent SciPy noncentral-t

`sia.stats.power_analysis` vs a noncentral-t computation written
independently in the verification script:

| d | n/group | Sia power | SciPy reference | Abs error |
|---|---|---|---|---|
| 0.5 | 64 | 0.801459557922254 | 0.801459557928710 | 6.46e-12 |
| 0.2 | 100 | 0.290645871659093 | 0.290645871659911 | 8.18e-13 |
| 0.8 | 26 | 0.807486615146530 | 0.807486615793942 | 6.47e-10 |
| 0.0 | 50 | 0.050000000000001 | 0.050000000009259 | 9.26e-12 |

d = 0.5, n = 64 vs the published convention value 0.8015: error 4.04e-05
(the published value is 4-dp rounded). Null case d = 0 returns alpha =
0.05 as it must. `sia.stats.sample_size` (d = 0.5, power 0.8) returns
64/group, the known value, achieved power reported by the tool.

Note: Sia's power backend is SciPy when available (method string
"noncentral-t (scipy)"), so the SciPy comparison verifies wiring,
parameterisation, and tail handling rather than an independent numerical
kernel. The d = 0 and published-value checks are kernel-independent.

## Sobol indices vs Ishigami analytic values

Ishigami a = 7, b = 0.1, xi ~ U(−pi, pi). Analytic references (Saltelli et
al.): S1 = {x1: 0.31390519, x2: 0.44241114, x3: 0.0},
ST = {x1: 0.55764855, x2: 0.44241114, x3: 0.24368367}. Fresh seed 12345.

Base samples 4096 (tolerance 0.08): worst-index abs error **0.042097**
(S1(x1) = 0.271809 vs 0.313905). ST(x3) = 0.249229 vs 0.243684
(error 0.005546). S1(x3) = −0.039282 vs 0 — the estimator is not clipped
at zero; small negative first-order indices are sampling noise and should
be reported as such, not silently zeroed.

Base samples 16384 (tolerance 0.04): worst-index abs error **0.016806**
(S1(x2) = 0.459218 vs 0.442411). ST(x3) = 0.246708 (error 0.003024).
Error shrinks with sample size as expected for a Monte Carlo estimator;
these are convergence observations at one seed, not error bounds.

## Causal estimators on known-effect synthetic data (3 fresh seeds each)

DiD, true ATT = 2.5, 400 units × 2 periods (seeds 777001–777003):
estimates 2.568486, 2.461270, 2.564598; abs errors 0.068486, 0.038730,
0.064598 (tolerance 0.35); all three 95% CIs contain 2.5.

IV, true effect = 3.0, n = 8000, binary instrument, confounded compliance
(seeds 888001–888003): estimates 3.003326, 2.972147, 2.872028; abs errors
0.003326, 0.027853, 0.127972 (tolerance 0.5); all CIs contain 3.0;
first-stage F recorded per run in the JSON. (Estimand under this DGP is a
LATE-type quantity; the DGP was constructed so it equals 3.0.)

AIPW, true ATE = 2.0, n = 4000, logistic propensity on one confounder
(seeds 999001–999003): estimates 1.982597, 1.971013, 1.947897; abs errors
0.017403, 0.028987, 0.052103 (tolerance 0.25); all CIs contain 2.0. Naive
difference-in-means on the same data is recorded in the JSON for contrast
(confounding bias is an order of magnitude larger).

Synthetic known-effect recovery validates estimator implementation under
the stated DGPs. It does not validate identification on real data —
parallel trends / exclusion / unconfoundedness remain the host agent's
responsibility, and no real-data causal claim is made here.

## Sealed evaluation tamper detection

6/6 cases behaved as required: intact control verifies intact; dataset
tamper detected; evaluator tamper detected; edited manifest detected;
`sia.sealed.final_evaluate` refuses a tampered dataset (raises
ValidationError, message recorded in JSON); `final_evaluate` refuses when
the access log shows final-split access during the dev phase. Plus the BCG
study's one-count dataset tamper detection.

## Factorial interaction

Verification fixture cells A0B0=5, A1B0=9, A0B1=7, A1B1=16: Sia interaction = 5.0, hand (16−9)−(7−5) = 5.0,
error 0.0.

## What this does not establish

- Correctness beyond these fixtures, DGPs, seeds, and tolerances; no
  coverage study (3 seeds per causal estimator cannot estimate CI
  coverage), no edge-case fuzzing (empty/degenerate inputs, extreme
  weights, separation in propensity models).
- REML/ML meta-analysis correctness — not implemented in Sia (DL only).
- Sobol accuracy for higher-dimensional or discontinuous models.
- Any host-agent behavioural improvement (see behavioral report: ceiling
  effect, no detectable difference for this agent on these tasks).
