# sr-02-meta-heterogeneity — Condition C (TOOLS ONLY)

## Data and method

Source: `evaluation/phase3/benchmark/data/sr-02-meta-heterogeneity.json`
(k = 5 studies; no labels, effect scale, or study covariates supplied).

| Study | Effect | Variance | SE |
|---|---:|---:|---:|
| study_1 | −0.80 | 0.02 | 0.141 |
| study_2 | −0.20 | 0.03 | 0.173 |
| study_3 | 0.10 | 0.02 | 0.141 |
| study_4 | 0.60 | 0.04 | 0.200 |
| study_5 | 1.20 | 0.03 | 0.173 |

Computation was done with Sia tools only (`sia.meta.pool`, default REML,
and `sia.meta.leave_one_out`), assuming independent study effects and
sampling variances treated as known. Fixed-effect (FE) assumes one common
true effect; random-effects (RE) assumes true effects are distributed
around a mean. All intervals are 95%.

## Pooled results

| Model | Estimate | SE | 95% CI | p |
|---|---:|---:|---:|---:|
| Fixed-effect | 0.070 | 0.072 | [−0.072, 0.211] | 0.336 |
| Random-effects, REML (Wald) | 0.175 | 0.342 | [−0.495, 0.845] | 0.609 |
| Random-effects, REML (Hartung–Knapp) | 0.175 | 0.342 | [−0.773, 1.123] | 0.636 |
| Random-effects, DerSimonian–Laird (Wald) | 0.175 | 0.346 | [−0.503, 0.853] | 0.613 |

Other τ² estimators agree closely (PM τ² = 0.555, ML τ² = 0.440,
REML τ² = 0.557, DL τ² = 0.570), so the conclusion does not hinge on the
estimator. RE weights are nearly equal (≈19.6–20.3% each) because
between-study variance dominates the within-study variances; FE weights
(13.0–26.1%) instead reward the more precise studies.

The FE interval is spuriously precise here: it prices in only sampling
error and assumes away the very disagreement the data display. It must
not be reported as the headline result.

## Heterogeneity

- Cochran's Q = 89.91 on df = 4, p = 1.4 × 10⁻¹⁸. The observed spread is
  vastly larger than sampling error alone can explain.
- I² = 95.6% (Q-based; 95.5% for the REML fit), H² = 22.5: about 96% of
  the total variability reflects real differences between true effects,
  not chance.
- τ² = 0.557 (REML; DL 0.570), τ = 0.746. Compare the typical sampling
  variance of 0.027: between-study variance is roughly 21 times the
  typical within-study variance. On the effect scale, true effects
  typically deviate from the mean by about ±0.75, which dwarfs the
  pooled mean of 0.175 and each study's SE (0.14–0.20).

Study effects run from −0.80 to +1.20 — both directions, each far from
zero relative to its SE. This is not mild scatter around a common value;
it is qualitative disagreement (effects on opposite sides of no effect).

## Prediction interval

95% prediction interval for the true effect in a new, comparable study
(REML):

- Higgins–Thompson–Spiegelhalter (t on k−2 = 3 df): **[−2.44, 2.79]**
- Normal (z) version: [−1.43, 1.78]

Even the narrower z version spans large negative to large positive
effects. A future study/setting could plausibly find a strongly negative
or a strongly positive true effect.

## CI versus PI — different questions

- The **confidence interval** ([−0.50, 0.85] Wald; [−0.77, 1.12]
  Hartung–Knapp) quantifies uncertainty about the **mean** of the
  distribution of true effects. It says the average effect is compatible
  with zero and with moderately sized effects in either direction.
- The **prediction interval** ([−2.44, 2.79]) quantifies where the
  **true effect in a new study/setting** is expected to fall, adding
  between-study dispersion (τ) to uncertainty in the mean. It is much
  wider because τ is large, and it is the interval relevant to "what
  might happen if we apply this in a new population?"

Reporting only the CI would hide the inconsistency; the PI exposes it.
Neither interval supports a claim of benefit or harm. (No minimal
important difference was supplied, so clinical importance of these
magnitudes cannot be judged from the numbers alone.)

## Sensitivity: leave-one-out

Omitting any single study leaves I² between 92.3% and 96.5% — no single
study explains the heterogeneity. The RE estimate ranges from −0.084
(omit study_5, the +1.20 study) to +0.422 (omit study_1, the −0.80
study), i.e. even the sign of the average is fragile at k = 5. Baujat
Q contributions are largest for study_5 (42.6) and study_1 (37.8), the
two extremes, as expected; they are influential but not solely
responsible, and deleting them post hoc to manufacture homogeneity
would be unjustified without an external (clinical/methodological)
reason.

## Investigations required before (or instead of) pooling

Pooling these five numbers into one average is not defensible until the
following are checked; several could dissolve or explain the
heterogeneity, and some could rule pooling out entirely:

1. **Data integrity**: verify extraction, sign/direction coding (e.g.
   benefit coded positive in every study), effect measure and scale
   consistency (same outcome, same units/standardisation, same time
   point), and that variances/SEs were computed correctly and not
   confused with SDs or CIs.
2. **Clinical comparability (PICO)**: populations (severity, age,
   comorbidity), intervention (dose, duration, delivery, co-interventions),
   comparator, outcome definition and follow-up length. Opposite-signed
   effects often trace to a real effect modifier rather than noise.
3. **Methodological comparability / risk of bias**: design (RCT vs
   observational), randomisation, blinding, attrition, selective
   reporting, and whether the extreme studies (1 and 5) are the most
   biased ones.
4. **Pre-specified effect modifiers**: subgroup analysis or
   meta-regression only for hypotheses specified in advance. With k = 5,
   meta-regression is severely underpowered and prone to false positives
   (roughly ≥10 studies per covariate is the usual guidance), so at most
   descriptive, hypothesis-generating exploration is warranted; any
   "explanation" found in five studies needs external confirmation.
5. **Outliers/influence**: forest plot inspection, leave-one-out and
   Baujat/influence diagnostics (done above: heterogeneity survives
   every omission), plus checking whether extreme studies differ on
   items 1–3.
6. **Small-study effects / publication bias**: cannot be assessed
   reliably with k = 5; funnel-plot asymmetry tests (e.g. Egger) are
   underpowered and confounded by genuine heterogeneity this large.
   Registry/protocol checking for unpublished studies is more
   informative than a funnel plot here.
7. **Whether pooling is appropriate at all**: if clinical/methodological
   differences make a single average meaningless (e.g. effects genuinely
   reverse across populations), present a forest plot without a pooled
   diamond, report the range and distribution of effects, and use
   structured narrative synthesis rather than a pooled number.

## Guideline conclusion

**Do not base a guideline recommendation (for or against) on a pooled
estimate from these data.** The average effect is near zero and
non-significant (RE 0.175, 95% CI [−0.50, 0.85]; Hartung–Knapp
[−0.77, 1.12]), but the dominant finding is extreme, unexplained
inconsistency: Q = 89.9 (df 4, p ≈ 10⁻¹⁸), I² ≈ 96%, τ = 0.75, study
effects from −0.80 to +1.20, and a 95% prediction interval of
[−2.44, 2.79] spanning large effects in both directions. Certainty
should be rated down heavily for inconsistency (and imprecision); the
fixed-effect estimate (0.070 [−0.072, 0.211]) must not be used, as its
common-effect assumption is decisively rejected.

If a pooled figure must be shown, show the random-effects estimate with
Hartung–Knapp CI **and** the prediction interval, alongside the forest
plot, explicitly labelled as an average of incompatible effects. The
actionable conclusion is investigative, not clinical: find out why
effects reverse across studies (data errors, population/intervention
differences, bias) before any recommendation; until then, the honest
summary is "effects vary from strongly negative to strongly positive
across settings, and we do not know what determines the direction."
