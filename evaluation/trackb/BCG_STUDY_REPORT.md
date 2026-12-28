# Real-Agent End-to-End Study — BCG Vaccine Meta-Analysis (Track B)

**Host agent:** free Muse agent (the scientist). **Laboratory:** Sia Research
Lab 0.2.0 (50 engines / 202 tools / SRP 1.0, 23 operations).
**Cost: USD 0.** No paid model, API, or service was used anywhere in this
study. **Date:** 2026-12-28. **Interfaces used:** Python SDK (primary),
CLI (cross-check), MCP stdio (cross-check) — three of Sia's interfaces.

## Question and hypotheses

Does BCG vaccination reduce tuberculosis incidence, how heterogeneous is the
effect across trials, and does absolute latitude of the study location
moderate efficacy?

- H1: pooled log odds ratio (log OR) < 0 (protective).
- H2: between-trial heterogeneity is large (I² high), so a single
  fixed-effect number is not an adequate summary.
- H3: efficacy increases with absolute latitude (meta-regression slope of
  log OR on latitude < 0), and a latitude model fitted on a development
  subset predicts held-out trials better than the development pooled mean.

## Data (real, published, free)

Colditz et al. (1994), *JAMA* 271:698–702: 13 clinical trials of BCG vaccine
vs tuberculosis, 357,347 participants total. Trial counts (tpos/tneg/cpos/
cneg), absolute latitude, and allocation method were transcribed on
2026-12-28 from the metafor project's replication of van Houwelingen et al.
(2002) (`dat.colditz1994`):
https://www.metafor-project.org/doku.php/analyses:vanhouwelingen2002

Transcription check: log ORs and variances recomputed from the transcribed
counts match the yi/vi values printed on that page (4 dp) with maximum
absolute error 4.96e-05 (yi) and 4.82e-05 (vi) — consistent with 4-dp
rounding, no transcription discrepancy. Dataset: `bcg_data.csv`
(sha256 137c5c575b472fda03fe38059394c90b811c2a8ef73717bbb7ccb01af8bb56f9).

Effect measure: yi = log((tpos/tneg)/(cpos/cneg)),
vi = 1/tpos + 1/tneg + 1/cpos + 1/cneg.

## Method (full lifecycle via Sia instruments)

1. **Seal first:** dataset + evaluator (MSE on held-out trials) sealed with
   `sia.sealed.seal` (dev = trials 1–9, final = trials 10–13, split
   pre-specified in code before fitting); `sia.sealed.verify` intact.
2. **Pool:** `sia.meta.pool` (fixed-effect + DerSimonian–Laird random
   effects, Hartung–Knapp interval, prediction interval).
3. **Moderators/sensitivity:** `sia.meta.subgroup` (allocation method),
   `sia.meta.meta_regression` (absolute latitude), `sia.meta.leave_one_out`,
   `sia.meta.forest_plot`, `sia.meta.funnel_plot` (SVG artifacts saved).
4. **Sealed holdout evaluation:** latitude meta-regression fitted on dev
   trials 1–9 only, predictions for final trials 10–13 scored once via
   `sia.sealed.final_evaluate` against the dev pooled-mean baseline, with
   paired bootstrap (seed 20261228, 2000 resamples).
5. **Design implication:** `sia.stats.sample_size` for a hypothetical
   future trial at the pooled effect size.
6. **Cross-interface verification:** identical pooling call via CLI
   (`python3 -m sia.cli invoke sia.meta.pool`) and via MCP stdio
   (`initialize`, `tools/list`, `tools/call`).
7. **Independent check:** FE/DL quantities recomputed by hand formulas in
   the study script (not via Sia) and compared with published metafor
   values from the source page.

Script: `run_bcg_study.py`. Canonical results: `bcg_study_results.json`.

## Results

### Pooling (k = 13)

| Quantity | Sia value | Published reference (metafor) | Difference |
|---|---|---|---|
| Fixed-effect log OR | −0.436139 | −0.4361 (equal-effects) | −3.91e-05 |
| FE standard error | 0.042265 | 0.0423 | −3.45e-05 |
| Cochran Q (df = 12) | 163.164915 | 163.1649 | +1.52e-05 |
| I² | 92.645% | 92.65% | −0.0045 pp |
| Random-effects log OR | −0.747392 (DL) | −0.7420 (ML) | −0.00539 |
| tau² | 0.366343 (DL) | 0.3025 (ML) | +0.06384 |
| RE 95% CI (log OR) | [−1.124221, −0.370564] | — | — |
| Hartung–Knapp 95% CI | [−1.155344, −0.339440], p = 0.00179 | — | — |
| 95% prediction interval | [−2.145162, 0.650378] | — | — |

Sia vs independent hand computation: FE estimate, Q, tau²_DL, and RE_DL
estimate all agree with absolute error **0.0** (identical formulas evaluated
in double precision). The DL-vs-ML differences against the published
random-effects values are estimator differences, not errors: Sia implements
DerSimonian–Laird tau² (REML/ML pooling is documented as not-yet-implemented
in Sia), metafor's published fit used ML.

On the odds-ratio scale: RE OR = 0.474, 95% CI [0.325, 0.690];
Hartung–Knapp CI [0.315, 0.712]; prediction interval [0.117, 1.916] — the
mean effect is protective (H1 supported), but heterogeneity is very large
(H2 supported) and the prediction interval crosses 1, so a future trial in
a new setting is not guaranteed a protective effect.

Finding: Sia returns `p_value: 0.0` for the FE z-test and Q test
(underflow; the true values are < 1e-16). Reporting "p = 0" would be wrong;
the paper should report p < 0.0001 and note this instrument behaviour.

### Subgroups by allocation method (random-effects log OR)

| Allocation | k | RE log OR | I² |
|---|---|---|---|
| random | 7 | −1.029482 | 94.61% |
| alternate | 2 | −0.617081 | 88.67% |
| systematic | 4 | −0.444877 | 82.28% |

Q_between = 26.092 (df = 2, p = 2.16e-06). Allocation is confounded with
latitude/year across studies; this is an observational across-study
contrast, not evidence that allocation method causes efficacy differences.

### Meta-regression on absolute latitude

Sia (DL-type moment estimator): intercept 0.326052 (SE 0.169636, p = 0.0546),
slope **−0.031998 log OR per degree** (SE 0.005043, p = 2.21e-10),
residual tau² = 0.025179, R² analog = 93.13%, Q_residual = 25.095418
(df = 11, p = 0.00883), residual I² = 56.17%.

Published metafor ML fit: intercept 0.3710, slope −0.0327 (SE 0.0034),
residual tau² = 0.0040, R² = 98.67%, QE = 25.0954. Slope difference
(Sia − published) = +0.00070; Q_residual matches to 1.8e-05 (same
fixed-effect-weighted quantity). The larger residual tau² / smaller R² in
Sia is again the DL-type moment estimator vs ML. H3 supported: efficacy
increases with absolute latitude, and latitude accounts for most of the
between-trial heterogeneity under either estimator.

### Leave-one-out

Most influential trial: Hart & Sutherland 1977 (omitting it moves RE log OR
from −0.747392 to −0.659144, delta +0.088249). Omitting TPT Madras 1980
moves it to −0.825857 (delta −0.078465). No single omission changes the
sign or the qualitative conclusion; all 13 leave-one-out CIs exclude 0.

### Sealed holdout evaluation (dev trials 1–9 → final trials 10–13)

Dev-fitted latitude model: intercept 0.355888, slope −0.032939/degree.
Predictions for trials 10–13: [−1.027532, −0.237007, −0.731085, −0.731085];
observed log ORs: [−1.401210, −0.340850, 0.446635, −0.017342];
baseline (dev pooled RE mean): −0.900775 for all four.

- Sealed final MSE (latitude model): **0.511718**
- Baseline MSE (dev pooled mean): **0.789979**
- Difference: −0.278261; paired bootstrap 95% CI [−0.389122, −0.158784]
  (2000 resamples, seed 20261228), as returned by
  `sia.sealed.final_evaluate`.

Caveat: the holdout has only 4 trials; a bootstrap over 4 items is a
descriptive instrument output, not strong inferential evidence. The honest
claim is directional consistency with H3 on this pre-specified split.
Sealing note: the host agent transcribed and therefore already held the
data; sealing here proves tamper-evidence and pins the evaluator/split, it
does not prove the agent never saw the final trials (it did, during
transcription). A one-count tamper of the sealed dataset was detected by
`sia.sealed.verify` (intact = false, "dataset hash mismatch").

### Future-trial design implication

Pooled DL log OR −0.747392 ≈ Cohen d 0.412059 via d = |logOR|·sqrt(3)/pi
(logistic approximation, stated as an approximation). Sia
`sia.stats.sample_size` (two-sample, alpha 0.05 two-sided, target power
0.8): **94 per group** (total 188), achieved power 0.802437. This sizes a
trial for a continuous-outcome standardised effect of that magnitude; a
real TB-incidence trial would need event-rate-based sizing, which this
calculation is not.

## Interface cross-checks

- SDK vs CLI vs MCP pooling: identical `result_sha256`
  4ae3c8022fc975da5cca3325e89479f0d796b080ebee1a2a8c135d7faceae260
  on all three interfaces. MCP `tools/list` returned 202 tools;
  serverInfo {name: sia-research-lab, version: 0.2.0}.

## Performance and reproducibility

- Wall clock for the full study script (SDK analysis + CLI subprocess +
  MCP subprocess): 2.397 s and 2.745 s on two consecutive runs
  (process total 3.389 s / 3.788 s including interpreter startup),
  4-CPU Linux host, Python 3.12.3. Cost USD 0.
- Rerun reproducibility: canonical `bcg_study_results.json` sha256
  **c9df94ae2460a230a4d2eceebf9bb656fd3648a5e0ab7e1bc7308167bce598f0**
  on both runs; byte-identical (`cmp` clean). Timestamps are excluded from
  the canonical file and `sealed_at` is fixed in code for this purpose —
  disclosed, so hash-identity is a property of the canonical artifact, not
  a claim that wall-clock metadata reproduced.
- Artifacts: `bcg_data.csv`, `bcg_forest_plot.svg`
  (sha256 cfc7364b70ff9190b423063a01a1f73b880ba842d514a11825479a39e5ebc5db),
  `bcg_funnel_plot.svg`
  (sha256 118898ef5c069ee453dae218d6615516fa8207e55e843df379e86e34cbc547e6),
  `bcg_study_results.json`, `run_bcg_study.py`.

## Limitations

1. This is a re-analysis of a famous, well-understood dataset — it
   validates the laboratory workflow and instrument correctness against
   published references; it is not new biomedical evidence about BCG.
2. Sia pooling is DL-only: no REML/ML tau², so random-effects and
   meta-regression heterogeneity quantities differ from metafor ML fits by
   estimator, as quantified above.
3. k = 13 with one moderator is at the edge of meta-regression practice;
   latitude is ecologically confounded with year, population, and BCG
   strain — the slope is an across-study association.
4. Holdout n = 4; sealing is tamper-evidence, not blinding (see above).
5. `p_value: 0.0` underflow in Sia output must not be reported literally.
6. Funnel-plot asymmetry was not interpreted: with I² = 92.6% and k = 13,
   small-study-effect checks are confounded by real heterogeneity.
