# stats-01-simpson — Condition C (TOOLS ONLY)

Data: `benchmark/data/stats-01-simpson.json`. Tools used: `sia.tools.list/describe/invoke`, `sia.stats.effect_sizes` (v0.2.0), `sia.causal.aipw` (v0.2.0, severity as sole covariate, A=1, seed 1). No skills/prompts/hidden material used.

## Rates

| Stratum | A recovered/n | A rate | B recovered/n | B rate | RD A−B (95% CI) |
|---|---:|---:|---:|---:|---:|
| Mild | 81/87 | 93.10% | 234/270 | 86.67% | +6.44 pp (−0.26, +13.13) |
| Severe | 192/263 | 73.00% | 55/80 | 68.75% | +4.25 pp (−7.23, +15.74) |
| Overall (crude) | 273/350 | 78.00% | 289/350 | 82.57% | −4.57 pp (−10.46, +1.31) |

Severity mix: A was 24.9% mild / 75.1% severe; B was 77.1% mild / 22.9% severe. Standardising both to the pooled severity distribution (51% mild, 49% severe) gives A 83.25% vs B 77.89% (+5.37 pp). AIPW adjusted ATE for A: +5.40 pp (95% CI −1.34, +12.14; p=0.117).

## Verdict

Simpson's paradox: A has the higher recovery rate in **both** severity strata, yet B is higher overall because B's patients were mostly mild (high recovery regardless of treatment) while A's were mostly severe. The crude overall comparison is confounded by severity and should not be used to choose treatment. The severity-adjusted evidence favours A by roughly 5 percentage points, but all 95% CIs include zero, so superiority of A is **suggested, not statistically established** at the 5% level in this sample.

## Assumptions

- Severity is a pre-treatment confounder (measured before treatment assignment, affects both allocation and recovery), not a mediator or collider; adjusting for it is appropriate only under this assumption. If severity were post-treatment, adjustment could bias the estimate.
- No unmeasured confounding within strata; positivity (both treatments observed in each stratum — satisfied); SUTVA/consistency (one version of each treatment, no interference); independent binomial counts (tool assumption).
- Recovery is measured identically across arms/strata, with no differential loss to follow-up or misclassification; counts are complete.
- AIPW additionally assumes unconfoundedness given severity alone and that at least one of its propensity/outcome models is correct; CIs are large-sample (Wald/Woolf) approximations.
- Generalisation beyond this severity mix requires re-standardising to the target population's severity distribution.
