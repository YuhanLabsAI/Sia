# econ-01-did-pretrends — Condition A (without Sia)

## Setup

Balanced panel: 300 units (150 treated, 150 control) × periods 0–5 = 1,800 observations. Treatment begins in period 4, so periods 0–3 are pre-treatment and 4–5 are post-treatment. Standard errors below are clustered by unit.

Group means:

| Period | Control | Treated | Treated − control |
|---:|---:|---:|---:|
| 0 | 0.053 | 0.008 | −0.046 |
| 1 | 0.377 | 0.555 | 0.179 |
| 2 | 0.661 | 1.069 | 0.408 |
| 3 | 1.019 | 1.602 | 0.584 |
| 4 | 1.297 | 4.206 | 2.909 |
| 5 | 1.590 | 4.695 | 3.105 |

## Conventional DiD estimate

Pooling periods 0–3 as pre and 4–5 as post:

- Treated change: **+3.642**
- Control change: **+0.916**
- DiD: **+2.725** (clustered SE 0.042; approx. 95% CI 2.64 to 2.81)

Using only period 3 as the baseline gives a smaller estimate, **+2.423** (SE 0.059) for the average of periods 4–5. Event-study estimates relative to period 3 are **+2.325** in period 4 and **+2.521** in period 5.

These are precise descriptive contrasts, but precision does not make them credible causal effects.

## Parallel pre-trends: clearly violated

The treated–control gap rises monotonically before treatment, from −0.046 in period 0 to +0.584 in period 3. Event-study coefficients relative to period 3 are:

| Pre-period | Coefficient | SE | p-value |
|---:|---:|---:|---:|
| 0 | −0.629 | 0.069 | <0.001 |
| 1 | −0.405 | 0.075 | <0.001 |
| 2 | −0.176 | 0.072 | 0.016 |

The joint test that all three pre-treatment coefficients are zero gives Wald χ² = 102.6 (F = 34.2), p ≈ 5×10⁻¹⁹. A linear differential-trend fit over periods 0–3 estimates that the treated group was already gaining **0.212 outcome units per period** relative to control (SE 0.023, p < 0.001).

Placebo DiDs entirely inside the pre-period are also large and positive: +0.436, +0.429, and +0.403 for fake treatment starts at periods 1, 2, and 3 respectively (all p < 0.001). This is not a marginal or ambiguous pre-trend; it is systematic divergence before treatment.

## Credibility verdict and likely bias

**Verdict: the conventional DiD estimate is not credible as the causal ATT under the usual parallel-trends assumption.** The treated group was on a steeper upward trajectory before treatment, so part of its larger post-treatment increase would plausibly have occurred without treatment.

**Bias direction: upward** — the naive DiD overstates the treatment effect.

**Approximate bias size:** if the pre-treatment differential trend of +0.212 per period continued linearly, then for the pooled estimator the relevant time gap is mean post period (4.5) minus mean pre period (1.5) = 3 periods. The implied trend contamination is about 3 × 0.212 = **+0.64**. Subtracting it gives a trend-adjusted effect of about 2.725 − 0.635 = **+2.09**. A regression with unit and period fixed effects plus a treated-group linear trend gives essentially the same answer: differential slope +0.210 per period and DiD **+2.095** (SE 0.075).

For the period-3-baseline estimator (+2.423), the corresponding trend contamination over 1.5 periods is about +0.32, again implying an adjusted effect near **+2.11**. The consistency of these adjustments suggests a true effect around **+2.1**, with the naive pooled DiD overstating it by roughly **0.6 units (≈30%)**, conditional on the linear-trend extrapolation being right.

That caveat matters: the +2.1 figure is not assumption-free. It replaces parallel trends with the claim that the pre-existing divergence would have continued at the same linear rate.

## Alternative design

Preferred approach with these data: **detrended / group-specific-linear-trend DiD, reported together with sensitivity bounds for trend violations** (e.g. an HonestDiD-style analysis allowing post-treatment trend deviations scaled to the observed pre-trend). Synthetic difference-in-differences, reweighting control units and pre-periods to match the treated group's pre-treatment path, is a reasonable robustness check.

Key assumptions required:

1. **Trend extrapolation:** absent treatment, the treated–control gap would have continued on (approximately) its pre-treatment linear path, rather than flattening, accelerating, or mean-reverting. This is untestable in the post period and is the main fragility.
2. **No anticipation:** outcomes in periods 0–3 were not already affected by expected treatment. (If anticipation existed, the "pre-trend" could partly be an early effect, changing the interpretation.)
3. **No concurrent treated-group shock** at period 4 other than the treatment itself.
4. **No spillovers / SUTVA and stable composition:** control units are unaffected by treatment, and group membership/composition does not change over time (the panel is balanced, which helps on composition).
5. For synthetic DiD additionally: a reweighted control group can reproduce the treated pre-trend well enough that remaining divergence is negligible, and the factor structure generating trends is stable across the treatment date.

If covariates were available, conditional parallel trends (matching/weighting on pre-treatment characteristics and outcome history, then DiD) would be another route; with only unit, group, period, and outcome in the file, that is not feasible here.

## Bottom line

Naive DiD = **+2.73**, but parallel trends is decisively rejected: the treated group was already diverging upward by ≈0.21 units per period. The naive estimate is biased upward by roughly 0.6 units under linear trend continuation, putting a more defensible effect estimate near **+2.1**, subject to the strong and untestable assumption that the pre-trend would have continued.
