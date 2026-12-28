# ml-01-leakage — Condition C (Sia tools only, via SDK)

Data: `evaluation/phase3/benchmark/data/ml-01-leakage.json` — 300 rows =
30 patients × 10 visits (visit 0–9), fields `patient_id, visit, x1, x_leak, label`.
Label prevalence 151/300 = 50.3% (majority baseline 50.3%). No exact duplicate rows.
Method: Sia SDK (`PYTHONPATH=src`, `sia.dispatch`) — `sia.tools.list/describe/invoke`
with `sia.timeseries.leakage_check`, `sia.stats.cross_validation`,
`sia.stats.regression`, `sia.stats.describe`. No skill/prompt files were used.
Grouped logistic-regression evaluation was computed by the agent because Sia's
cross-validation tool is regression-only (RMSE/MAE/R²) and states
"Exchangeable rows only", with no group argument.

## Leakage mechanisms

### 1. Target leakage — `x_leak` is an exact copy of the label (observed, critical)
- `x_leak == label` in **300/300 rows**.
- `sia.stats.regression` of label on `x_leak`: slope **1.0**, intercept **0.0**,
  R² **1.0**, residual std **0.0**.
- `sia.timeseries.leakage_check`: critical finding *"feature equals the target"*
  for `x_leak`; verdict "leakage detected".
- This is a deterministic target proxy: either it is derived from the outcome,
  recorded after the outcome, or is the outcome renamed. The dataset carries no
  provenance/timing metadata, so the exact recording time cannot be verified
  from the file — but a feature identical to the label cannot be a legitimate
  pre-outcome predictor; if it were available at prediction time the task would
  be circular. It must be excluded, and its provenance audited upstream.

### 2. Group (patient) leakage in a random row split (design flaw, present by construction)
- Rows are repeated measures: each of 30 patients contributes 10 visits, so
  rows are not independent and the effective sample size is closer to
  30 patients than 300 rows.
- A random row-wise split puts the same patient in train and test.
  `sia.timeseries.leakage_check` on such a split flags *"30 unit ids appear in
  both train and test"* (critical). A model can then exploit patient-specific
  patterns (and any patient-level aggregates/target encoding computed over all
  of a patient's visits would leak test labels directly).
- Honest qualification: in this particular dataset the inflation from this
  mechanism appears empirically negligible — lag-1 within-patient correlation
  is ~0.00 for label and ~0.004 for `x1`, within-patient `x1`–label correlation
  (0.67) ≈ overall (0.68), and random-row vs patient-grouped accuracy for `x1`
  are identical (80.3%). The split is still invalid for estimating performance
  on *new patients*: absence of observed inflation here is a property of this
  synthetic data, not a licence to split by row.

### 3. Temporal leakage in a shuffled split (design flaw)
- `visit` is an ordered time index. Shuffling lets future visits train a model
  evaluated on earlier visits; `leakage_check` flags *"test timestamps
  overlap/precede train timestamps (temporal leakage)"*.
- Any feature engineered from a patient's full visit history (means, trends,
  last value over all visits) would additionally import future information.
  No such engineered feature is present in the file; this is a pipeline risk
  to guard against, not an observed column.

### 4. Preprocessing / selection leakage (pipeline risk, not observed in the file)
- Fitting scaling, imputation, feature selection, target encoding of
  `patient_id`, or a decision threshold on all 300 rows before splitting leaks
  test-set information (for target encoding, the labels themselves).
  Sia's CV tool states the same constraint: "any preprocessing must be fit
  inside folds". In the honest evaluation below, standardisation is fit
  inside each training fold only, and the 0.5 threshold is fixed a priori.

## Why 100% accuracy is explained, not earned
With `x_leak` included, the model only has to learn the identity function
`ŷ = x_leak`. Because the copy holds in every row, **no split can expose it**:
random-row CV, patient-grouped CV, and temporal splits all give accuracy
1.000 / AUC 1.000, and Sia's `sia.stats.cross_validation` (linear model,
5-fold) gives pooled R² = 1.0, RMSE ≈ 1.7e-16 (≈0) with `x_leak` (alone or
with `x1`), versus R² = 0.460, RMSE = 0.367 for `x1` alone. Cross-validation
validates the split, not the legitimacy/availability of the features — a
leaked feature leaks identically into every fold. Perfect performance on a
noisy clinical-style task (where the one genuine feature, `x1`, separates the
classes only partially: mean −0.726, SD 0.732 for label 0 vs mean +0.678,
SD 0.773 for label 1, via `sia.stats.describe`) is itself the diagnostic.

## Leak-free design
1. **Drop `x_leak`** (and audit its provenance; add an availability-time /
   point-in-time correctness check for every feature before modelling).
2. **Define the deployment question first.** For new patients: split by
   `patient_id` (grouped CV, no patient in both sides). For future visits of
   known patients: forward-in-time split by `visit`. For both: grouped +
   temporal (train on earlier visits of training patients, test on later
   visits of held-out patients).
3. **Pipeline inside folds:** imputation/scaling/feature selection/threshold
   tuning fit on training folds only (nested CV if tuning); patient-level
   aggregates computed only from data available at prediction time.
4. **Report uncertainty at the patient level** (cluster bootstrap over
   patients), not row-level intervals that pretend n=300 independent cases.
5. Keep a final untouched grouped/temporal holdout if model selection is done.

## Honest performance (`x1` only)
Model: L2-regularised logistic regression (λ=1) on `x1`, standardised inside
each fold, threshold 0.5.

| Evaluation | Accuracy | AUC | Brier | Log-loss |
|---|---|---|---|---|
| Random-row 5-fold (invalid split, for contrast) | 0.803 | 0.902 | 0.127 | 0.387 |
| **Patient-grouped 5-fold (seed 0; 6 patients/fold)** | **0.803** | **0.904** | **0.127** | **0.385** |
| Patient-grouped 5-fold, repeated 20 splits | 0.805 ± 0.004 (split variation) | 0.903 ± 0.002 | — | — |
| Temporal: train visit <7, test visit ≥7 (n=90) | 0.800 | 0.910 | 0.127 | 0.371 |
| Strict grouped+temporal, 20 repeats (n=18/repeat) | 0.761 ± 0.075 | 0.895 ± 0.056 | — | — |
| With `x_leak` (any split) — leaked, invalid | 1.000 | 1.000 | ≈0.000 | ≈0.017 |

Patient-cluster bootstrap (1000 resamples of 30 patients) on grouped
out-of-fold predictions: accuracy 95% CI **[0.763, 0.843]**,
AUC 95% CI **[0.875, 0.933]**. The wide interval is the honest consequence of
only 30 independent patients. In-sample `x1 > 0` rule: 79.7%, consistent with
the CV estimate — `x1` carries real but imperfect signal (r = 0.68 with label;
OLS R² = 0.466).

## Conclusion
The reported 100% is fully explained by mechanism 1: `x_leak` is the label.
Removing it and evaluating with patient-grouped (and, where relevant,
temporal) splits with in-fold preprocessing gives ≈**80% accuracy / 0.90 AUC**
from `x1`, with substantial patient-level uncertainty. Mechanisms 2–4 did not
measurably inflate performance in this dataset but must be excluded by design,
because on real repeated-measures data they routinely do.
