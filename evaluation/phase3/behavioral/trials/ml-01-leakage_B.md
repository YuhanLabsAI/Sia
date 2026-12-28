# ml-01-leakage — Condition B (skills/prompts only, no Sia tools, plain Python)

## Verdict

The apparent 100% performance is **target leakage**: `x_leak` is an exact copy of
`label` in every row. It is not predictive skill. With `x_leak` removed and
patients kept whole in cross-validation, honest performance from `x1` alone is
about **80% accuracy / AUC 0.90**, not 100%.

## Data audit (plain Python, standard library only)

- 300 rows = 30 patients (`patient_id` 0–29) × 10 visits (`visit` 0–9 each).
- Label balance: 151 positive / 149 negative (prevalence 0.503; majority-class
  accuracy 50.3%).
- **`x_leak == label` in 300/300 rows; correlation(x_leak, label) = 1.000.**
  The trivial rule "predict `x_leak`" is therefore 100% accurate with no model
  at all.
- `x1` by label: mean −0.726 (SD 0.730) for label 0 vs mean +0.678 (SD 0.771)
  for label 1; correlation(x1, label) = 0.683; in-sample AUC of `x1` = 0.906.
  The two distributions overlap substantially, so ~80% accuracy is the
  plausible ceiling for `x1`, and 100% from `x1` is impossible.
- No patient has a constant label (per-patient prevalence ranges 0.1–0.8,
  SD 0.166, close to the binomial SD √(0.25/10) ≈ 0.158 expected by chance).
  Patient-mean `x1` variance (0.065) is no larger than expected under
  independence (within-patient variance 0.991 / 10 ≈ 0.099), i.e. there is
  little detectable patient-level signal in this sample.
- `visit` shows no trend: correlation(visit, label) = −0.041; per-visit
  prevalence ranges 0.37–0.63 with no monotone pattern.

## Leakage mechanisms identified

1. **Target (label) leakage — the cause of the 100%.** `x_leak` encodes the
   outcome itself (exact equality, r = 1). Any model given it only has to copy
   it. Crucially, this leak survives every splitting scheme: even strict
   leave-one-patient-out CV with `x_leak` included scores 100% (below),
   because the leak is in the feature, not the split. Fixing the split alone
   does **not** fix this; the feature must be removed (and, in a real study,
   its provenance/timing audited — a feature available only at/after outcome
   ascertainment must never enter the predictor set). Caveat: exact equality
   proves `x_leak` carries no information beyond the label; calling it
   "leakage" rather than a miraculous perfect biomarker rests on its name and
   on the absence of any pre-outcome measurement story, which is the only
   defensible reading here.
2. **Group/identity leakage risk — present by design, not the driver here.**
   Rows are repeated visits of the same 30 patients, so a random row-wise
   split puts the same patient on both sides: in a stratified random 5-fold
   split (seed 0), every test patient also appeared in training in every fold
   (24–28 of 24–28 test patients). That estimates "new visit of a known
   patient", not "new patient", and would let identity features or
   patient-level aggregates memorise patients. Empirically that channel is
   near-empty in this dataset: predicting from each patient's training-set
   label prevalence under a random row split gives only AUC 0.518 / accuracy
   51.0%, and random-row vs patient-grouped CV on `x1` agree to ~0.001 AUC.
   It must still be designed out, because the estimand (new patients) demands
   it and the absence of inflation here is a property of this sample, not of
   the design.
3. **Preprocessing/tuning leakage — avoided by construction.** Standardisation
   statistics were fit on training folds only, inside each fold; no feature
   selection or threshold tuning used test data (threshold fixed at 0.5).

## Leak-free design

- Drop `x_leak` entirely; predictors = `x1` only. Do not use `patient_id` as a
  feature or any patient-level aggregate computed across the split.
- Split by patient, never by row: primary estimate = **leave-one-patient-out
  CV** (30 folds, 10 held-out rows each); corroborated by a grouped 5-fold CV
  (6 whole patients per fold, folds balanced on patient prevalence).
- Fit all preprocessing inside training folds; fixed 0.5 threshold.
- Uncertainty by **cluster bootstrap over patients** (2,000 resamples of the 30
  patients with replacement, applied to out-of-fold predictions), respecting
  the repeated-measures structure instead of treating 300 rows as independent.
- If the deployment question were instead "future visit of an already-seen
  patient", the honest design would be forward-in-time splitting by `visit`
  (and group+time for new patients at future times); the numbers below are for
  the new-patient estimand.

## Model and honest performance

Logistic regression on standardised `x1`, L2 penalty λ = 1 on the slope,
fit by Newton/IRLS in plain Python. Full-data fit: slope 2.49 per SD of `x1`
(OR ≈ 12.1 per SD, ≈ 11.3 per unit).

| Evaluation | Features | Accuracy | Balanced acc. | Sens. | Spec. | AUC | Brier | Log-loss |
|---|---|---|---|---|---|---|---|---|
| Leave-one-patient-out (honest) | `x1` | **0.803** (241/300) | 0.804 | 0.782 | 0.826 | **0.903** | 0.128 | 0.386 |
| Grouped 5-fold by patient | `x1` | 0.803 | 0.803 | 0.788 | 0.819 | 0.904 | 0.127 | 0.384 |
| Random row 5-fold (wrong design) | `x1` | 0.803 | 0.804 | 0.782 | 0.826 | 0.904 | 0.127 | 0.384 |
| Leave-one-patient-out | `x1` + `x_leak` | **1.000** | 1.000 | 1.000 | 1.000 | 1.000 | 0.003 | 0.040 |
| Leave-one-patient-out | `x_leak` only | **1.000** | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.044 |
| Majority-class baseline | — | 0.503 | 0.500 | — | — | 0.500 | 0.250 | — |

Confusion matrix (honest LOPO, threshold 0.5): TP 118, FP 26, TN 123, FN 33.

Patient-cluster bootstrap 95% CIs for the honest LOPO estimate:
accuracy 0.763–0.843; AUC 0.871–0.931; Brier 0.109–0.147.

Calibration of honest out-of-fold probabilities is reasonable at the extremes
(predicted <0.3: mean prediction 0.105 vs observed 0.095, n=105; predicted
>0.7: 0.900 vs 0.907, n=107) and noisier mid-range, as expected with 30
patients.

## Why 100% happens, precisely

Because `x_leak` **is** the label (300/300 identical), the classification
problem degenerates into copying a column. A regularised logistic regression
assigns it a large finite coefficient, so predicted probabilities sit near but
not exactly at 0/1 (hence Brier ≈ 0.002–0.003 rather than 0), while every
prediction still lands on the correct side of 0.5 — perfect accuracy, balanced
accuracy, sensitivity, specificity, and AUC under *any* split, including
patient-grouped splits. Perfect scores that are invariant to the evaluation
design are the signature of target leakage, not of a good model. Once the
copied label is removed, the remaining signal in `x1` (two overlapping
distributions, means ≈ ∓0.7, SD ≈ 0.75) supports AUC ≈ 0.90 and accuracy
≈ 80% (95% CI ≈ 76–84%) on unseen patients — a strong but ordinary result,
and the only honest headline number.

## Limitations

- 30 patients is small; CIs above reflect patient-level uncertainty and are
  correspondingly wide. Row count (300) must not be quoted as the sample size
  for patient-level generalisation.
- Only one legitimate predictor (`x1`) exists in the data, so no feature
  engineering or model comparison is meaningful; logistic regression is
  adequate and its coefficients are interpretable.
- Whether `x_leak` was recorded post-outcome cannot be proven from the numbers
  alone; the design conclusion (exclude it) follows from exact label equality
  plus the requirement that predictors be available before the outcome.
