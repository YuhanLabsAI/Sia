# ml-01-leakage — Condition D (FULL Sia)

## Verdict

The reported 100% is not predictive performance. It is an identity lookup:
`x_leak` **is** the label, copied into the feature set. Once that column is
removed and evaluation respects the patient grouping, the honest performance
of the one legitimate signal (`x1`) is about **80% accuracy / AUC ≈ 0.90** —
strong, but nowhere near perfect, and with wide uncertainty because there are
only 30 independent patients.

## Data profile (verified)

- 300 rows = **30 patients × 10 visits** (visits 0–9, exactly 10 rows/patient).
- Prevalence: 151/300 = 50.3% positive. Majority-class baseline accuracy = 50.3%.
- No missing values, no exact duplicate rows (`sia.data.csv_profile`).
- Data file SHA-256: `c59ba9749d57eaf259b317acd1a896fb062e287cf51b934dd7f974ba92fe0373`.

## Leakage mechanisms

### 1. Target leakage — `x_leak` is an exact copy of the label (present, fatal)
- `x_leak == label` in **300/300 rows**; correlation = 1.000; identical mean
  (0.5033) and SD (0.5000) in the profile.
- `sia.timeseries.leakage_check` verdict: *"leakage detected"*, critical finding
  "feature equals the target" (Kaufman et al. 2012 taxonomy, per tool metadata).
- This is a post-outcome/proxy variable: at genuine prediction time the outcome
  is unknown, so a column equal to it cannot be available. Any model using it
  learns `ŷ = x_leak`, nothing about patients.

### 2. Group / repeated-measures leakage under row-wise splitting (present if split by row)
- Rows are not independent: each patient contributes 10 visits. A random
  80/20 row split (seed 42) put **28 of 28 test patients also in train**
  (`sia.timeseries.leakage_check`: "28 unit ids appear in both train and test").
- Such a split estimates "new visit of an already-seen patient", not the
  clinically relevant "new patient", and treats n=300 as independent when the
  independent unit count is 30, understating uncertainty.
- Empirically, inflation happens to be ≈0 in *this* sample: there is no
  detectable patient-level effect (SD of patient label-rates = 0.166 vs 0.158
  expected under pure binomial noise; patient-mean `x1` SD = 0.255 vs ≈0.316
  expected if iid; patient target-encoding on a random split scored accuracy
  0.45 / AUC 0.40, i.e. no exploitable patient signal). Row-wise vs grouped CV
  on `x1` agree (below). The design is still invalid for new-patient claims —
  absence of inflation here is luck of the data-generating process, not a
  licence to split by row.

### 3. Temporal leakage under random splitting (present if split by row)
- `visit` is a time index. Random splits train on later visits and test on
  earlier ones (`sia.timeseries.leakage_check`: "test timestamps
  overlap/precede train timestamps"). For prospective deployment this leaks
  the future; it also enables subtler variants, e.g. patient-level aggregates
  (mean `x1` over all 10 visits) computed using future/test visits.
- Empirically no drift is visible (corr(visit, label) = −0.041; visit
  prevalence 0.37–0.63 with no trend; temporal holdout below matches grouped
  CV), so again the bias here is ≈0 — but the evaluation would not detect
  drift if it existed.

### 4. Identifier leakage (risk if `patient_id` is used as a feature)
- `patient_id` is an identifier, not a measurement (corr with label = 0.077,
  meaningless for an arbitrary ID numbering). As a numeric feature it is noise;
  one-hot/target-encoded it becomes a memorisation channel for seen patients
  and is undefined for new patients. It must be used only as the grouping key.

### 5. Pipeline / preprocessing leakage (not observable in raw data; must be designed out)
- Fitting scalers, imputers, feature selection, resampling, target encoding,
  decision threshold, or hyperparameters on all rows (or tuning on the test
  set) leaks test information into training. `sia.timeseries.leakage_check`
  explicitly states its checks are "necessary, not sufficient: leakage through
  preprocessing fit on all data, target encoding, or duplicate near-identical
  rows needs pipeline-level review"; the computational-modeling skill likewise
  requires confirming "no validation row influenced any fitted quantity,
  including scalers/imputers". Checked and absent here: duplicate rows and
  missingness (so imputation leakage is moot in this dataset).

`visit` itself is not leakage — it is known at prediction time — but it carries
no signal (corr −0.041) and is excluded from the primary model; it is used
only to define the temporal sensitivity analysis.

## Why 100% appears

With `x_leak` included, the task degenerates to copying a column:
- Rule `ŷ = x_leak`: accuracy 300/300 = 100%, AUC 1.000, Brier 0.000
  (`sia.stats.calibration` on `x_leak` as probability: Brier 0, log-loss 0,
  ECE 0, AUC 1.0).
- Even a properly **grouped** 5-fold CV including `x_leak` gives 100%
  accuracy / AUC 1.000 — grouping cannot fix target leakage.
- `sia.stats.cross_validation` (linear model on `x_leak`, row-wise 5-fold):
  pooled R² = 1.000, RMSE ≈ 1×10⁻¹⁶ (floating-point zero).
- Ablation (remove `x_leak`, keep everything else honest): accuracy falls
  100% → ≈80.5%. That ≈19.5-point drop is the leaked component; the remainder
  is the real signal in `x1`. Perfect scores on noisy biological/clinical
  outcomes should always trigger a leakage audit before celebration.

## The real signal: `x1`

- Mean `x1` = +0.678 (SD 0.773) in label=1 vs −0.726 (SD 0.732) in label=0.
- `sia.stats.effect_sizes`: Cohen's d = 1.86 (95% CI 1.59–2.14), Hedges'
  g = 1.86 — a large separation, consistent with AUC ≈ 0.90 and an accuracy
  ceiling around 80% for a threshold/logistic rule (the class distributions
  overlap substantially despite the large d).
- In-sample AUC of `x1` = 0.906; simple rule `x1 > 0` accuracy = 79.7%.
- Full-data logistic fit (standardised `x1`): intercept 0.076, slope 2.72.

## Leak-free evaluation design

1. **Estimand first**: predict the label for a *new patient* at a visit, using
   only information available at prediction time. Hence: drop `x_leak`
   entirely; `patient_id` is the grouping key, never a feature; primary
   feature `x1` (visit index only in sensitivity analyses).
2. **Grouped resampling**: repeated stratified GroupKFold by patient
   (5 folds = 6 patients / 60 rows per fold, 100 repeats with different
   seeds), so no patient appears on both sides. Leave-one-patient-out (30
   folds) as sensitivity.
3. **Temporal sensitivity**: forward holdout — train visits ≤6, test visits
   ≥7 — to check prospective performance/drift. (With more data, combine:
   grouped split for the locked test set, forward-chaining inside training.)
4. **Pipeline inside folds**: standardisation (and any imputation, selection,
   encoding, resampling, threshold choice) fitted on training folds only.
   Hyperparameter tuning, if any, requires nested grouped CV; the final test
   set stays sealed until one evaluation (evaluator-design prompt: adversarial
   leaked-label candidates must score as failures of the evaluator, baselines
   scored through the identical evaluator).
5. **Model**: logistic regression on `x1` (simple, calibrated, appropriate for
   one continuous feature; implemented directly via Newton iterations — no
   sklearn in this environment).
6. **Metrics + uncertainty**: accuracy, balanced accuracy, sensitivity,
   specificity, AUC, Brier score and calibration (discrimination ≠
   calibration), against majority-class (50.3%) and prevalence baselines;
   95% CIs by **cluster bootstrap over the 30 patients** (2,000 resamples),
   not over 300 rows.

## Honest performance estimate

Grouped 5-fold CV, seed 42 (out-of-fold predictions, `x1` only):
accuracy **0.800**, balanced accuracy 0.800, sensitivity 0.788, specificity
0.812, AUC **0.900**, Brier 0.130.
`sia.stats.calibration` on these out-of-fold probabilities: AUC 0.900,
Brier 0.130, log-loss 0.391, ECE 0.042, calibration intercept −0.006,
slope 0.955 (near-ideal calibration).

Stability / sensitivity analyses (all `x1` only):

| Evaluation | Accuracy | AUC | Brier |
|---|---|---|---|
| Grouped 5-fold, seed 42 | 0.800 | 0.900 | 0.130 |
| Repeated grouped 5-fold, 100 seeds (mean ± SD) | 0.805 ± 0.006 | 0.903 ± 0.002 | 0.128 ± 0.001 |
| Leave-one-patient-out | 0.803 | 0.903 | 0.128 |
| Temporal holdout (train visit ≤6 → test ≥7) | 0.800 | 0.910 | 0.128 |
| Row-wise 5-fold (leaky design, for contrast) | 0.805 | 0.903 | — |
| Any split **with `x_leak`** (leaked) | **1.000** | **1.000** | **0.000** |
| Majority-class baseline | 0.503 | 0.500 | 0.250 (prevalence) |

Cluster-bootstrap 95% CIs (resampling 30 patients): accuracy
**[0.757, 0.840]**, AUC **[0.870, 0.929]**, Brier [0.110, 0.150],
sensitivity [0.740, 0.834], specificity [0.747, 0.873]. The wide intervals
are the honest consequence of 30 independent patients; row-level CIs would
falsely imply roughly √10× more precision.

**Bottom line:** honest performance ≈ **80–81% accuracy, AUC ≈ 0.90**
(95% CI for accuracy roughly 76–84%). The 100% figure measures the presence
of the answer in the features, not model quality, and would collapse to
≈80% the moment `x_leak` is unavailable at deployment — which, being the
outcome itself, it always is.

## Tools used (Condition D — FULL Sia)

Skills read and followed: `skills/computational-modeling` (grouped/time-aware
folds, preprocessing inside folds, calibration vs discrimination),
`skills/statistical-analysis` (profile first; target leakage and repeated
measures as named failure modes), `skills/time-series-analysis` (leakage-check
feature timestamps; random K-fold on ordered data as failure mode),
`skills/ablation-studies` (removal of `x_leak` as the decisive ablation).
Prompts read: `prompts/computational-modeling.md`,
`prompts/evaluator-design.md` (leaked-label adversarial case, sealed test,
identical-evaluator baselines), `prompts/ablation-planning.md`.
`AGENTS.md` / `SKILL.md` operating model read first; capabilities discovered
at runtime (`lab.capabilities()`, `lab.registry.list_tools()` — 202 tools,
Sia 0.2.0), schemas checked via `lab.registry.describe_tool(...)` before use.

Sia SDK tools invoked (`cd ~/workspace/sia-lab`, `PYTHONPATH=src`):
- `sia.timeseries.leakage_check` — 3 critical findings (target copy, 28 shared
  patient ids, timestamp overlap), verdict "leakage detected".
- `sia.data.csv_profile` — 300 rows, no missing, column stats.
- `sia.stats.effect_sizes` — Cohen's d = 1.864 [1.592, 2.135] for `x1`.
- `sia.stats.calibration` — honest out-of-fold probs (AUC 0.900, Brier 0.130,
  ECE 0.042, slope 0.955) and leaked probs (all perfect).
- `sia.stats.cross_validation` — row-wise linear CV contrast: R² = 1.000 with
  `x_leak` vs R² = 0.459 with `x1` (its stated limitation, "exchangeable rows
  only", is exactly why it was not used for the headline estimate).

Own computation (host agent, stdlib Python; sklearn unavailable): exact-copy /
duplicate / correlation checks, Newton logistic regression, grouped and
row-wise CV, repeated grouped CV (100 seeds), leave-one-patient-out, temporal
holdout, patient target-encoding probe, cluster bootstrap over patients
(2,000 resamples, seed 7). Seeds: CV seed 42 unless stated.

Limitations: single dataset, 30 patients — CIs are wide and external validity
(other clinics/populations, prevalence shift) is untested; `x1`'s provenance
and measurement timing relative to the label are assumed legitimate (only
`x_leak` is demonstrably post-outcome); no claim is made about mechanisms
beyond what the data show (pipeline leakage is a design risk, not an observed
fact here).
