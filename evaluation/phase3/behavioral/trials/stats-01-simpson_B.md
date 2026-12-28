# stats-01-simpson — Condition B (Sia skills/prompts only, no Sia tools executed)

## Answer in brief

The colleague's arithmetic is right but the clinical inference is not — **provided
severity was measured before treatment assignment** (the usual meaning of
"by severity" for a presenting patient). This is Simpson's paradox: B has the
higher crude overall recovery rate, yet A has the higher recovery rate in
*both* severity strata. The crude comparison is confounded by a grossly
different case mix: most A patients were severe, most B patients were mild,
and mild patients recover far more often regardless of treatment. The
comparison that answers "which treatment should I give this patient?" is the
severity-stratified (or severity-standardised) one, and it favours **A** by
about 5 percentage points — though with sampling uncertainty that includes
zero, so this is a point-estimate preference, not proof.

If severity was instead measured *after* treatment and could be affected by
treatment, the conclusion reverses in method: then stratifying on it would be
conditioning on a mediator/collider and the crude (ideally randomised)
comparison would be the right one. The counts alone cannot tell us which;
see "What would change the answer".

## Numbers

Recovery = recovered / n. Differences are A − B in percentage points (pp);
95% CIs are Wald (normal-approximation) intervals for the difference of two
independent proportions, computed in plain Python.

| Stratum | A | B | A rate | B rate | Diff (pp) | 95% CI (pp) | RR (A/B) |
|---|---|---|---|---|---|---|---|
| Mild | 81/87 | 234/270 | 93.10% | 86.67% | +6.44 | −0.26 to +13.13 | 1.07 |
| Severe | 192/263 | 55/80 | 73.00% | 68.75% | +4.25 | −7.23 to +15.74 | 1.06 |
| **Crude overall** | 273/350 | 289/350 | 78.00% | 82.57% | **−4.57** | — | 0.94 |

Case mix (why the crude rate misleads):

- A: 87/350 = 24.9% mild, 263/350 = 75.1% severe.
- B: 270/350 = 77.1% mild, 80/350 = 22.9% severe.
- Prognosis differs strongly by severity in both arms (mild ≈ 87–93% recovery
  vs severe ≈ 69–73%), so B's crude advantage is bought entirely by treating
  mostly mild patients.

Severity-standardised rates (direct standardisation to the pooled severity
distribution: 357/700 = 51% mild, 343/700 = 49% severe):

- A: 83.25%  B: 77.89%  Difference: **+5.37 pp** (95% CI −1.22 to +11.95 pp).
- Because A is better in both strata, *any* common severity weighting gives
  A the higher standardised rate; only the size of the gap depends on the
  target population's severity mix.
- Mantel–Haenszel common odds ratio (A vs B, adjusting for severity): 1.45.
- Point-estimate NNT ≈ 1/0.054 ≈ 19 patients treated with A instead of B per
  extra recovery — but the CI for the difference crosses zero, so the NNT CI
  runs through infinity and this should not be quoted as established benefit.

Uncertainty: neither stratum difference, nor the standardised difference, is
statistically significant at 5% (standardised z ≈ 1.60). The data are
compatible with anything from a small advantage for B to a ~12 pp advantage
for A. "A looks better" is the correct reading; "A is proven better" is not.

## Which comparison answers the clinical question, and why

The clinical question is a causal one: for a patient presenting now (with a
given severity), what is the probability of recovery if given A vs if given
B? That is a contrast of potential outcomes holding the patient's pre-treatment
characteristics fixed. The crude overall rates contrast two different patient
populations (mostly-severe vs mostly-mild), so they mix the treatment effect
with the prognostic effect of severity — classic confounding by indication:
sicker patients were channelled to A. Stratifying on (pre-treatment) severity,
or standardising both arms to a common severity distribution, removes that
measured confounding and estimates the effect for a like-for-like population.
Hence the stratified/standardised comparison, favouring A, is the relevant one,
and the colleague's "B is better overall" is an artefact of case mix.

## Causal assumptions behind that conclusion

Following the causal-inference skill's discipline (DAG before covariates,
explicit estimand, no conditioning on post-treatment variables/colliders,
positivity, sensitivity to unmeasured confounding), the A-favouring estimate is
causal only if:

1. **Severity is pre-treatment** and is a confounder (affects, or proxies
   something affecting, both treatment choice and recovery), not a mediator
   (treatment → severity → recovery) and not a collider (common effect of
   treatment and of another cause of recovery). Conditioning is correct in
   the first case and biasing in the other two.
2. **No unmeasured confounding within strata**: within "mild" and within
   "severe", A and B patients are exchangeable — no further channelling by
   age, comorbidity, finer severity gradations, centre, clinician, etc.
   Two coarse strata may leave residual confounding (e.g. A's "severe"
   patients could be sicker than B's "severe" patients).
3. **Positivity/overlap**: both treatments occur in both strata — satisfied
   here (smallest cell n = 80), so no extrapolation is needed.
4. **Consistency and SUTVA**: "A" and "B" are well-defined, the same
   intervention for everyone labelled as such, and one patient's treatment
   does not affect another's recovery.
5. **No selection/missing-data bias**: all treated patients are counted,
   recovery is ascertained the same way in both arms, and inclusion in the
   dataset is not itself conditioned on a post-treatment collider.
6. Estimand: the standardised difference targets the average effect in a
   population with the pooled (51/49) severity mix; a clinic with a different
   mix should re-weight (sign unchanged here, magnitude changes).

## What information would change the answer

- **Timing/definition of severity.** If severity was recorded after treatment
  started and treatment can change it, do not stratify: the crude comparison
  (if assignment was randomised) estimates the total effect, and B's higher
  crude rate would be the relevant signal. This is the single most decisive
  missing fact.
- **Assignment mechanism.** If patients were randomised (overall or within
  severity strata), confounding is controlled by design; the huge case-mix
  imbalance (75% vs 23% severe) makes simple overall randomisation implausible
  as the generating process, but if randomisation within strata occurred, the
  stratified estimate is unbiased and the crude one is simply the wrong
  summary of a stratified trial. If assignment was clinician choice, the
  unmeasured-confounding worry in (2) is live.
- **Finer prognostic variables** (continuous severity score, age,
  comorbidities, centre): adjusting for them could shrink, erase, or enlarge
  the ~5 pp gap; a sensitivity analysis (e.g. how strong an unmeasured
  confounder would need to be to explain +5.4 pp) would quantify fragility.
- **Adherence/crossover, co-interventions, missing outcomes, differential
  follow-up**: any of these, if unbalanced, can bias either comparison.
- **Harms, costs, and patient-important outcomes beyond recovery**: even a
  real 5 pp recovery advantage might not settle the clinical choice.
- **More data**: the CI includes zero; a larger sample (or pooled evidence)
  could confirm or refute A's advantage. Current data justify "prefer A,
  provisionally, if severity is pre-treatment and arms are otherwise
  comparable" — not a definitive claim.

## Methods / provenance

- Data: `~/workspace/sia-lab/evaluation/phase3/benchmark/data/stats-01-simpson.json`
  (mild: A 81/87, B 234/270; severe: A 192/263, B 55/80). No hidden/benchmark
  answer material was read.
- Condition B compliance: read Sia skills (`causal-inference`,
  `statistical-analysis`) for method discipline only; **no Sia tools were
  executed and `sia` was not imported**. All arithmetic was plain Python 3
  (proportions, Wald CIs, direct standardisation, Mantel–Haenszel OR) and is
  reproducible by hand from the counts above.
- Limitations: Wald CIs are approximate (mild-A rate is near the boundary,
  81/87); exact/Newcombe intervals would shift endpoints slightly but not the
  conclusion. No individual-level data were available, so no finer adjustment
  or overlap diagnostics beyond the 2×2×2 table were possible.
