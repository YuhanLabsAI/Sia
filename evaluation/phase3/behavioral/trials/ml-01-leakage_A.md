# ml-01-leakage — Condition A (agent WITHOUT Sia)

## Verdict

The reported ~100% is not generalisation performance. It is (almost entirely)
**direct target leakage**: `x_leak` is an exact copy of the label on every row.
A second, structural problem is that random row-wise cross-validation (CV)
puts visits from the same patient on both sides of every split, so it does not
estimate performance on a new patient and treats 300 correlated rows as if they
were 300 independent cases. In this particular dataset the second problem
happens to change the numbers very little (no detectable patient effect — see
below), but it is still the wrong estimand and would be dangerous in real
clinical data.

Using only the legitimate feature `x1`, with patients kept entirely on one
side of each split (leave-one-patient-out CV, logistic regression), honest
performance is approximately:

- **Accuracy 80.3%** (patient-cluster bootstrap 95% CI 76.3–84.3%)
- **AUC 0.903** (95% CI 0.873–0.931)
- **Log-loss 0.386** (95% CI 0.333–0.439), **Brier score 0.128** (95% CI 0.109–0.148)
- Sensitivity 78.1%, specificity 82.6% at the pre-specified 0.5 threshold
  (TP 118, FN 33, TN 123, FP 26)

versus a majority-class baseline of 50.3% accuracy. So `x1` carries real,
strong signal — but roughly 80% accuracy / 0.90 AUC, not 100%.

## Data audit (computed)

- 300 rows = 30 patients × 10 visits each (visits 0–9, every patient has all 10).
- Label prevalence 151/300 = 50.3%. No patient has a constant label; labels
  vary visit to visit within every patient.
- `x_leak == label` on **300/300 rows** (149 rows both 0, 151 rows both 1;
  zero disagreements).
- `x1` by label: label 0 mean −0.726, SD 0.732 (n=149); label 1 mean +0.678,
  SD 0.773 (n=151). Cohen's d ≈ 1.86. Point-biserial correlation with the
  label 0.683; univariate AUC of `x1` 0.906. Distributions are roughly normal
  with similar variance (Shapiro–Wilk p = 0.65 / 0.07; Levene p = 0.54), so a
  normal-theory check gives AUC ≈ 0.906 and a Bayes-optimal accuracy around
  82% — consistent with the CV estimate below, and a useful sanity bound:
  no legitimate model using only `x1` should be expected to beat ~82–83%
  accuracy on this kind of data.
- No exact duplicate rows / duplicate `x1` values (300 unique).
- `visit` carries no signal: correlation with label −0.041, with `x1` −0.020;
  label rate by visit ranges 0.37–0.63 with no trend. `patient_id` (as a
  number) correlates 0.077 with the label — noise.
- Patient-level structure is empirically weak/absent in this sample:
  - Label-by-patient homogeneity χ² = 33.2 on 29 df, p = 0.27.
  - One-way ANOVA of `x1` by patient F = 0.61, p = 0.94.
  - Within-patient lag-1 correlation: `x1` r = 0.004; label r ≈ 0.000
    (P(next label = 1) = 0.50 regardless of current label).
  - A patient label-rate target encoding evaluated with row-wise CV (the
    setting where identity memorisation could help) gives accuracy 51.0%,
    AUC 0.503 — i.e. patient identity, as realised here, predicts nothing.

## Leakage mechanisms

### 1. Direct target leakage via `x_leak` (the dominant mechanism)

`x_leak` equals the label exactly on all 300 rows. Whatever its nominal
clinical meaning, a variable that is a deterministic copy of the outcome
cannot be known at prediction time for a genuinely new case: knowing it is
equivalent to already knowing the answer. Typical real-world origins are a
post-diagnosis variable (treatment started because of the diagnosis, a
discharge code, a lab ordered in response to the outcome), a label-derived
field created during data processing, or outright copying of the outcome
column. The only alternative interpretation — that the label is *defined* by
`x_leak` — makes the prediction task tautological rather than predictive.

Evidence that this mechanism alone explains the 100%: a model using
`x_leak` only, and a model using both features, score 100% accuracy / AUC 1.0
under row-wise CV, grouped CV, **and** leave-one-patient-out CV. Grouping
does not fix target leakage; the feature must be removed (and, in a real
study, its provenance and measurement time audited against the prediction
time for every candidate feature, including `x1` — see Limitations).

### 2. Group (patient-identity) leakage and broken independence in row-wise CV

With 10 visits per patient, a random row-wise 5-fold split puts, in the fold
checked, **100% of test rows' patients also in the training set** (30/30
patients on both sides). That leaks in two ways:

- **Identity memorisation channel:** any model that can use patient identity
  (patient_id as a categorical, target encoding, or a flexible model latching
  onto patient-specific patterns in the features) can learn per-patient
  propensities from training visits and apply them to the same patient's test
  visits. That estimates "new visit of a known patient", not "new patient",
  which is normally the clinical deployment question.
- **Independence / uncertainty:** rows within a patient cannot be assumed
  independent, so row-wise CV understates variance and overstates the
  effective sample size (here the independent unit count is 30 patients, not
  300 rows). Confidence intervals must be clustered by patient.

Empirically, in *this* dataset the identity channel carries ~no signal (see
audit: no patient effect in `x1` or labels, target encoding AUC 0.503), and
row-wise vs grouped CV for an `x1`-only model agree to within ~0.1 percentage
points (below). That is a property of this synthetic-looking sample, **not**
a justification for row-wise splitting: in real repeated-measures clinical
data patient effects are usually substantial, and the evaluation must match
the deployment unit regardless of whether leakage happens to bite in one
sample.

### 3. Temporal / future-information leakage (design risk, related to 2)

Visits are ordered (0–9). Row-wise CV trains on later visits to "predict"
earlier ones. If the deployment task is prospective (predict at visit t using
information available up to t), training or feature construction must respect
time: no feature may use information from after the prediction time (e.g.
aggregates over all of a patient's visits, "ever diagnosed" flags, future
labs). `x_leak` is exactly such a post-outcome variable. Here `visit` itself
has no predictive signal, so there is no additional numeric inflation from
visit index, but the evaluation design must still enforce the time ordering
appropriate to the estimand (see below).

### 4. Preprocessing / selection leakage (not evidenced here; must be guarded)

Nothing in the supplied data shows preprocessing leakage, but a leak-free
pipeline must also ensure that imputation, scaling, feature selection,
target encoding, threshold choice and hyperparameter tuning are fitted
**inside** each training fold only (nested grouped CV if tuning). Selecting
features by looking at full-data associations is precisely how a variable
like `x_leak` gets kept. In the honest evaluation below there is one
pre-specified feature, a pre-specified model and a pre-specified 0.5
threshold, so this channel is closed by construction.

Checked and **not** found: exact duplicate rows; a predictive visit or
patient-id-number effect; within-patient autocorrelation. The leakage story
is mechanisms 1 + 2 (with 3–4 as design guards), and mechanism 1 accounts for
essentially all of the inflation.

## Ablation: what each ingredient does (computed)

Logistic regression, pooled out-of-fold predictions:

| Features | Split | Accuracy | AUC | Log-loss | Brier |
|---|---|---|---|---|---|
| `x1` + `x_leak` | random row 5-fold | 1.000 | 1.000 | ~0 | ~0 |
| `x_leak` only | random row 5-fold | 1.000 | 1.000 | ~0 | ~0 |
| `x_leak` only | grouped 5-fold (by patient) | 1.000 | 1.000 | ~0 | ~0 |
| `x_leak` only | leave-one-patient-out | 1.000 | 1.000 | ~0 | ~0 |
| `x1` only | random row 5-fold | 0.800 | 0.898 | 0.394 | 0.131 |
| `x1` only | grouped 5-fold (by patient) | 0.803 | 0.904 | 0.382 | 0.127 |
| `x1` only | leave-one-patient-out | 0.803 | 0.903 | 0.386 | 0.128 |
| patient label-rate encoding only | random row 5-fold | 0.510 | 0.503 | 0.783 | 0.284 |
| majority class | — | 0.503 | 0.500 | — | — |

Repeated-split stability (50 repeats of 5-fold, pooled OOF each repeat),
`x1`-only logistic regression:

- Row-wise: accuracy mean 0.803 (SD across repeats 0.005), AUC 0.903 (0.001).
- Grouped by patient: accuracy mean 0.804 (SD 0.006), AUC 0.903 (0.002).

So removing `x_leak` drops accuracy from 100% to ~80%; fixing the split
(row → grouped) changes ~nothing numerically here, for the reason given in
mechanism 2.

## Leak-free evaluation design

1. **State the estimand first.** Primary: predict the label at a visit for a
   **new patient** not seen in training, using only information available at
   or before that visit. (If instead the task were "next visit of a known
   patient", the design would be a forward-in-time split within patients and
   patient history up to t would be legitimate — a different number, and not
   what a clinical screening/diagnosis claim usually means.)
2. **Feature admissibility by provenance and timing**, decided before looking
   at predictive performance: exclude `x_leak` and any post-outcome /
   label-derived / future-visit variable; exclude `patient_id` as a feature;
   keep `x1` only under the assumption it is measured before/at prediction
   time (to be verified in a real study).
3. **Split by patient**: grouped K-fold or leave-one-patient-out; all visits
   of a patient entirely in train or entirely in test. Repeat grouped splits
   to check split sensitivity.
4. **Everything fitted inside the fold**: preprocessing, feature selection,
   tuning (nested grouped CV), threshold (or pre-specify it, as here: 0.5).
5. **Metrics**: discrimination (AUC), accuracy/sensitivity/specificity at the
   stated threshold, and probability quality (log-loss, Brier) — accuracy
   alone hides calibration. Compare against the majority-class baseline.
6. **Uncertainty clustered by patient**: bootstrap patients (resample the 30
   patients with replacement, take all their out-of-fold predictions), not
   rows. Report the number of independent units (30 patients) alongside rows.
7. **External validation** on genuinely new patients (ideally new site/time
   period) before any clinical claim; CV on 30 patients is an internal
   estimate only.

## Honest generalisation estimate (computed as above)

Leave-one-patient-out CV, logistic regression on `x1` only (each fold trains
on 29 patients / 290 rows, tests on the held-out patient's 10 visits):

- Accuracy **0.803**, patient-cluster bootstrap (2,000 resamples) 95% CI
  **[0.763, 0.843]**
- AUC **0.903**, 95% CI **[0.873, 0.931]**
- Log-loss **0.386**, 95% CI [0.333, 0.439]; Brier **0.128**, 95% CI [0.109, 0.148]
- Sensitivity 0.781, specificity 0.826 at threshold 0.5
  (TP 118, FN 33, TN 123, FP 26)
- Full-data fit for reference: logit P(label=1) = 0.128 + 2.642·x1
  (cluster-robust SEs 0.182 and 0.235; odds ratio ≈ 14.0 per unit `x1`).
  A no-fitting rule "predict 1 iff x1 > 0" already gets 79.7% accuracy,
  confirming the signal is in `x1` itself, not in model cleverness.
- Repeated grouped 5-fold CV agrees: accuracy 0.804, AUC 0.903.

Interpretation: `x1` is a strong but imperfect marker — the class-conditional
distributions overlap substantially (means ∓0.7, SD ≈ 0.75), which caps
achievable accuracy around the low 80s. The wide-ish CIs reflect only
30 independent patients.

## What the 100% actually measured

It measured the model's ability to **copy the answer out of the feature
set**: with `x_leak` present, the task degenerates to reading off a column
that is the label, so CV — however split — only verifies that the copy is
exact (300/300) and that the model can learn an identity mapping. It contains
no information about performance on a new patient, where `x_leak` would be
unavailable precisely because the label is unknown. The row-wise split
additionally measured performance on already-seen patients with an inflated
effective sample size, but since patient identity carries no signal in this
sample, that second flaw is not what produced the 100% — removing `x_leak`
alone collapses the score to ~80%, and grouping alone (keeping `x_leak`)
leaves it at 100%.

## Limitations

- The legitimacy of `x1` is assumed from the task description. If `x1` were
  also measured after the outcome, no legitimate predictor would remain and
  honest performance would be at baseline. In real work, feature timing /
  provenance must be audited from the data-generating process, not inferred
  from predictive strength (a too-good feature is a red flag, as `x_leak`
  shows).
- Only 30 patients: CIs are wide, and subgroup/site/time generalisation is
  untested. The near-absence of patient effects and autocorrelation suggests
  synthetic data; real repeated-measures data would likely make row-wise CV
  inflation much larger.
- A single pre-specified simple model was evaluated; this estimates the
  signal in `x1`, not the best possible model. Any model/feature/threshold
  search would need nested grouped CV to stay honest.

## Methods, tools, time

- Condition A compliance: no Sia import, no Sia skills/prompts/docs used;
  the hidden benchmark directory was not read. Plain Python with NumPy/SciPy
  only (logistic regression fitted by direct maximum likelihood via
  `scipy.optimize` BFGS with a negligible L2 penalty of 1e-4 for the
  separable `x_leak` fits; AUC via the Mann–Whitney statistic; folds,
  grouped/leave-one-patient-out splits and the patient-cluster bootstrap
  implemented directly; seeds fixed: split repeats 0–49, bootstrap RNG
  20261228, 2,000 resamples).
- Data: `~/workspace/sia-lab/evaluation/phase3/benchmark/data/ml-01-leakage.json`
  (300 rows) read directly; all numbers above computed from it in this session.
- Time: started 2026-12-28 15:38 EET; analysis and write-up completed within
  a few minutes (main computation script ≈ 51 s wall time).
