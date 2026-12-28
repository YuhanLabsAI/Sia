# econ-01 — Difference-in-differences with pre-trends (Condition B: skills/prompts only, no Sia tools)

## Question and design

Does treatment beginning in period 4 change the outcome for group 1 relative to group 0, and is a plain DiD credible given periods 0–3?

Data: balanced panel, 300 units (150 treated, 150 control) × 6 periods = 1,800 observations, no missing cells. `treatment_start_period = 4`, so periods 0–3 are pre-treatment and 4–5 post-treatment. No covariates are supplied. I computed unit-level changes (equivalent to two-way fixed effects for these contrasts) with Welch standard errors, an event study relative to period 3, placebo DiDs inside the pre-period, a joint Wald test of the pre-period event coefficients, and a group-specific-linear-trend sensitivity model with unit-clustered SEs. No Sia tools were used.

## Group means and the treated–control gap

| Period | Control mean | Treated mean | Gap (T − C) |
|---:|---:|---:|---:|
| 0 | 0.053 | 0.008 | −0.046 |
| 1 | 0.377 | 0.555 | 0.179 |
| 2 | 0.661 | 1.069 | 0.408 |
| 3 | 1.019 | 1.602 | 0.584 |
| 4 | 1.297 | 4.206 | 2.909 |
| 5 | 1.590 | 4.695 | 3.105 |

The gap is already widening steadily **before** treatment: increments of +0.225, +0.229 and +0.176 per pre-period. There is then a large level jump at period 4, after which the gap again grows by about +0.20 — consistent with a treatment level shift superimposed on a continuing differential trend.

## Naive DiD estimates

| Contrast | Treated change | Control change | DiD | SE | 95% CI |
|---|---:|---:|---:|---:|---:|
| Mean post (4–5) vs mean pre (0–3) | 3.642 | 0.916 | **2.726** | 0.039 | [2.649, 2.802] |
| Mean post (4–5) vs period 3 | 2.848 | 0.425 | **2.423** | 0.059 | [2.306, 2.540] |
| Period 4 vs 3 | 2.604 | 0.279 | 2.325 | 0.067 | [2.193, 2.458] |
| Period 5 vs 3 | 3.092 | 0.572 | 2.521 | 0.069 | [2.385, 2.657] |

These are precisely estimated but precision is not identification: both headline numbers inherit the pre-existing differential trend, and the choice of baseline alone moves the answer by 0.30.

## Pre-trend diagnostics (periods 0–3)

Event-study coefficients relative to period 3 (DiD form):

| Period | Coefficient | SE | p |
|---:|---:|---:|---:|
| 0 | −0.629 | 0.063 | 1.4×10⁻²⁰ |
| 1 | −0.405 | 0.069 | 1.0×10⁻⁸ |
| 2 | −0.176 | 0.066 | 0.008 |

- Joint Wald test of all three pre-coefficients: χ²(3) = 123.4, p ≈ 1.4×10⁻²⁶. Parallel trends in levels is decisively rejected — this is not a marginal or under-powered pre-test; every placebo step is individually significant.
- Placebo DiDs: 0→1: +0.225 (SE 0.064); 1→2: +0.229 (SE 0.065); 2→3: +0.176 (SE 0.066); 0→3: +0.630 (SE 0.063).
- Differential linear pre-trend (unit-level slopes): treated slope 0.530/period vs control 0.318/period; difference **+0.212 per period** (SE 0.020, 95% CI [0.173, 0.251], t = 10.8). A linear fit to the four pre-period gaps leaves residuals ≤ 0.021, so the divergence is well described as roughly linear rather than a one-off blip or anticipation spike just before treatment.

Caveat on method: a significant pre-trend test does not by itself prove the post-period counterfactual trend differs (and, conversely, passing one would not prove parallel trends; conditioning analysis on pre-tests also distorts inference). Here, though, the violation is large, monotone, stable across all three steps, and estimated with high precision, so dismissing it would require a specific story for why the divergence stops exactly at period 4.

## Credibility and direction/size of bias

**Plain DiD is not credible as a point estimate of the treatment effect.** The identifying assumption — that the treated group would have followed the control group's change absent treatment — is contradicted in every pre-period. Because the treated group was already pulling away (+0.21/period), the bias is **upward**:

- Versus a period-3 baseline, the post window is centred 1.5 periods later, so trend continuation inflates DiD by ≈ 1.5 × 0.212 ≈ **+0.32** (about 13% of 2.42).
- Versus the pre-period mean (centred at period 1.5), the inflation is ≈ 3 × 0.212 ≈ **+0.64** (about 23% of 2.73). Averaging more pre-periods, normally a variance improvement, makes bias worse here because it moves the baseline further back along a diverging trend.

The **sign and rough magnitude** of an effect are nonetheless robust: the period-3→4 jump in the gap is +2.33, more than ten times the typical one-period pre-trend increment (~0.21). No plausible continuation of the observed trend explains the jump; what is at stake is whether the effect is ≈2.7, ≈2.4 or ≈2.1, not whether it exists.

## Alternative / sensitivity analysis

1. **DiD with group-specific linear trend** (unit FE + period FE + group×period + treatment; unit-clustered SEs): differential trend +0.210/period (SE 0.018); treatment **2.095** (SE 0.069, 95% CI [1.960, 2.229]). Estimating separate post effects gives 2.098 in period 4 and 2.082 in period 5 — i.e. a constant level shift once the trend is removed, with no sign of effect growth. This is internally very coherent, but it replaces parallel trends with the equally untestable assumption that the pre-trend is linear and would have continued unchanged; with only four pre-periods, curvature or a trend break cannot be ruled out, and detrending can also absorb genuine dynamic effects.
2. **HonestDiD-style sensitivity (illustrative):** allowing a post-period parallel-trends violation up to M times the largest pre-period violation (0.229) shifts the period-3-baseline estimate down to ≈2.19 at M = 1 and ≈1.97 at M = 2 (point-estimate arithmetic, before adding sampling uncertainty). Even violations twice the worst pre-period step leave a large positive effect, while also showing the naive 2.42–2.73 figures sit outside a defensible sensitivity range.
3. **Design-based alternatives if more data existed:** covariates for conditional parallel trends / doubly robust DiD (Callaway–Sant'Anna, Sant'Anna–Zhao), a better-matched or reweighted control group, synthetic control / synthetic DiD, or an outcome transformation under which trends are parallel. None is implementable here: no covariates are provided, treatment is a single cohort, and the divergence is in the outcome itself. Reporting the event study plus a sensitivity analysis, rather than a single DiD coefficient, is the honest output for this dataset.

## Conclusion

- Naive DiD: **2.73** (post vs pre-mean) or **2.42** (post vs period 3) — both biased upward by the pre-existing +0.21/period differential trend; parallel trends is rejected at p ≈ 10⁻²⁶.
- Trend-adjusted estimate: **≈2.09** (95% CI [1.96, 2.23]), stable across both post periods, conditional on linear trend continuation.
- Verdict: a large positive treatment effect is credible; the plain DiD magnitude is not. Quote ≈2.1 with the trend assumption stated, or present the event study with sensitivity bounds — do not report 2.73/2.42 as the causal effect.
