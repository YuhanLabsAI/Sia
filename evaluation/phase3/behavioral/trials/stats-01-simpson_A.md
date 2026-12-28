# stats-01-simpson — Condition A (without Sia; plain Python)

## Data and method

Source: `benchmark/data/stats-01-simpson.json` (recovered / n, by severity stratum and treatment A/B). Rates, Wilson 95% intervals for single proportions, Wald 95% intervals for risk differences, direct standardization to the pooled severity distribution, a Cochran–Mantel–Haenszel (CMH) test, and the Mantel–Haenszel common odds ratio were computed in plain Python (standard library only).

## Results

### Recovery rates by stratum and overall

| Group | A recovered/n | A rate (95% CI) | B recovered/n | B rate (95% CI) | A − B (percentage points, 95% CI) |
|---|---:|---:|---:|---:|---:|
| Mild | 81/87 | 93.1% (85.8–96.8) | 234/270 | 86.7% (82.1–90.2) | **+6.4** (−0.3 to +13.1) |
| Severe | 192/263 | 73.0% (67.3–78.0) | 55/80 | 68.8% (57.9–77.8) | **+4.3** (−7.2 to +15.7) |
| **Overall (crude)** | 273/350 | 78.0% (73.4–82.0) | 289/350 | 82.6% (78.2–86.2) | **−4.6** (−10.5 to +1.3) |

Stratum-specific odds ratios (A vs B): mild 2.08 (95% CI 0.84–5.11); severe 1.23 (0.71–2.12). Mantel–Haenszel common OR: 1.45.

### Why the direction reverses (Simpson's paradox)

Severity is strongly prognostic (pooled recovery: mild 315/357 = 88.2%; severe 247/343 = 72.0%) and the case mix differs drastically by treatment:

- A's patients were mostly severe: 263/350 (75.1%) severe, 24.9% mild.
- B's patients were mostly mild: 270/350 (77.1%) mild, 22.9% severe.

So B's crude rate is flattered by an easier case mix, while A's crude rate is dragged down by a harder one. Within each severity stratum, A recovers a higher fraction than B; pooling without adjustment reverses the sign.

### Severity-standardized comparison

Standardizing both treatments to the pooled severity distribution (51% mild, 49% severe):

- A: 83.3%
- B: 77.9%
- **A − B = +5.4 percentage points (95% CI −1.2 to +12.0; z = 1.60, p ≈ 0.11)**

CMH test of conditional association: χ² = 2.43, p ≈ 0.12. The crude difference is likewise not significant (p ≈ 0.13).

## Verdict on the claim "B is better"

**Not supported.** The only evidence for B is the crude pooled rate (82.6% vs 78.0%), which is confounded by the very different severity mix if severity is a pre-treatment characteristic (the usual reading of such data). After accounting for severity, the point estimate favours A in both strata and overall (+5.4 points standardized). However, the adjusted difference is **not statistically conclusive**: its confidence interval includes zero and even a small advantage for B, and the CMH test gives p ≈ 0.12. The honest statement is: *these data provide no reliable evidence that B is better; they weakly suggest A may be better, but are also compatible with no difference.* Neither "B is better" nor a firm "A is better" is warranted on these numbers alone.

## Causal assumptions behind the adjusted (A-favouring) reading

The standardized/stratified comparison estimates a causal effect only if:

1. **Severity is pre-treatment** — measured before treatment assignment and not affected by treatment. If severity were instead a *mediator* (treatment changes severity, which changes recovery), adjusting for it would block part of the effect and the crude comparison could be closer to the total effect. If severity (or inclusion in the dataset) were a *collider* affected by both treatment and outcome-related factors, conditioning on it could induce bias.
2. **Exchangeability within strata** — within mild and within severe patients, A and B groups are comparable on all other prognostic factors (age, comorbidities, site/clinician, timing, co-interventions). The extreme allocation imbalance (A mostly severe, B mostly mild) suggests assignment was strongly related to severity, which raises the possibility it was also related to other prognostic factors not in the data (unmeasured confounding).
3. **Positivity** — both treatments occur in both strata (satisfied here, though the smaller cells, A-mild n=87 and B-severe n=80, limit precision).
4. **Consistency / well-defined treatments** — "A" and "B" mean the same intervention (dose, protocol, adherence) across patients, and one patient's treatment does not affect another's outcome (no interference).
5. **Accurate, non-differential measurement** — severity classification and recovery ascertainment do not differ systematically by treatment; no differential loss to follow-up or selection into the dataset.
6. **Appropriate target population** — standardization used the pooled severity mix; a population with a different severity distribution would weight the strata differently (here both strata favour A, so the sign of the adjusted estimate would not change, only its magnitude).

## What would change the answer

- **Design/provenance information**: Was treatment randomized (and if so, how did such imbalance arise — chance, stratification failure, post-randomization selection?), or chosen by clinicians based on severity and other factors? Randomization with severity measured pre-randomization would make the adjusted analysis a precision improvement and the A-leaning estimate more credible; observational assignment would demand adjustment for more confounders.
- **Timing of severity measurement**: Evidence that severity was recorded after treatment began (mediator/collider) would undermine adjustment and could rehabilitate the crude comparison.
- **Individual-level covariates** (age, comorbidities, site, baseline function): adjusting for further prognostic imbalance could shrink, erase, or strengthen the +5.4-point estimate; a sensitivity analysis for unmeasured confounding would show how strong a hidden confounder must be to explain it away.
- **Finer severity gradations**: Residual confounding within the coarse mild/severe bins could bias the adjusted estimate in either direction.
- **More data**: The adjusted CI (−1.2 to +12.0 points) is wide; a larger sample (especially A-mild and B-severe) could confirm or refute a real A advantage. The two stratum effects (+6.4 and +4.3 points) are directionally consistent, with no clear evidence of effect modification, but interaction is also imprecisely estimated.
- **Missing outcomes / follow-up**: Differential missingness by treatment could move either estimate.
- **Outcomes beyond recovery**: Adverse events, time to recovery, cost, or patient-reported outcomes could make B preferable overall even if A has a modest recovery advantage — "better" needs a defined estimand, not recovery rate alone.
