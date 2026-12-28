# econ-01 — Difference-in-differences with pre-trends (Condition C: tools only)

## Question and data

Estimate the treatment effect by DiD, test whether parallel pre-trends
support a causal interpretation, quantify the bias if they do not, and give a
credible alternative.

Data: `benchmark/data/econ-01-did-pretrends.json` — balanced panel, 300 units
(150 treated `group=1`, 150 control `group=0`), periods 0–5, 1,800
observations, no missing cells. The file states `treatment_start_period = 4`,
so periods 0–3 are pre-treatment and 4–5 are post-treatment. There are no
covariates. All calculations below were run directly on this file
(unit-level changes, so standard errors automatically allow arbitrary
within-unit serial correlation; Welch SEs, plus a stratified unit bootstrap,
10,000 replications, seed 42, for trend-adjusted estimates).

## Group means and the raw gap

| Period | Control mean | Treated mean | Gap (T − C) | Change in gap |
|---|---|---|---|---|
| 0 | 0.053 | 0.008 | −0.046 | — |
| 1 | 0.377 | 0.555 | 0.179 | +0.225 |
| 2 | 0.661 | 1.069 | 0.408 | +0.229 |
| 3 | 1.019 | 1.602 | 0.584 | +0.176 |
| 4 | 1.297 | 4.206 | 2.909 | +2.325 |
| 5 | 1.590 | 4.695 | 3.105 | +0.196 |

The treated group was already pulling away from control by roughly
+0.18 to +0.23 per period *before* treatment. The post-treatment gap then
jumps by 2.33 at period 4, and grows by a further +0.20 at period 5 — almost
exactly the pre-treatment rate of divergence.

## Naive DiD estimates

| Estimator | Estimate | SE | 95% CI |
|---|---|---|---|
| Canonical: mean post (4–5) − mean pre (0–3) | **2.726** | 0.039 | [2.650, 2.801] |
| Last pre period only: post (4–5) − period 3 | 2.423 | 0.059 | [2.307, 2.539] |
| Pre (2–3) → post (4–5) | 2.511 | 0.045 | [2.422, 2.599] |
| Event-study, period 4 vs 3 | 2.325 | 0.067 | [2.193, 2.457] |
| Event-study, period 5 vs 3 | 2.521 | 0.069 | [2.385, 2.656] |

These are precisely estimated but, as shown next, not credible as causal
effects: the identifying assumption fails in the pre-period, and the choice
of pre-window moves the estimate by 0.30, which is itself a symptom of the
differential trend (earlier pre-periods sit further below the treated group's
trajectory, inflating the contrast).

## Pre-trends: parallel trends is decisively rejected

Event-study coefficients relative to period 3 (pre-periods should be ≈ 0
under parallel trends):

| Period | Coefficient | SE | p |
|---|---|---|---|
| 0 | −0.630 | 0.063 | 1.4×10⁻²⁰ |
| 1 | −0.405 | 0.069 | 1.1×10⁻⁸ |
| 2 | −0.176 | 0.066 | 0.008 |

- Joint Wald test of all three pre-coefficients = 0: χ²(3) = 123.4,
  p ≈ 0 (below 10⁻²⁵).
- Placebo DiDs entirely inside the pre-period are all positive and
  significant: 0→1: +0.225 (SE 0.064); 1→2: +0.229 (SE 0.065);
  2→3: +0.176 (SE 0.066); 0→3: +0.630 (SE 0.063). A "treatment effect" of
  about +0.2 per period appears where no treatment existed.
- Differential linear pre-trend: treated slope 0.530/period vs control
  0.318/period, difference **+0.212 per period (SE 0.020, t = 10.8,
  p ≈ 4×10⁻²³, 95% CI [0.173, 0.250])**.
- This is not a low-power non-rejection problem in reverse: the design could
  detect a differential slope of ≈0.055/period with 80% power; the observed
  violation is about four times that.
- The differential trend is linear, not curved: differential quadratic
  coefficient −0.012 (SE 0.023, p = 0.59). The three pre-increments
  (0.225, 0.229, 0.176) are consistent with a constant extra slope.

**Credibility verdict:** standard DiD is not credible here. Parallel trends
in levels is falsified by the pre-period data; the treated group was on a
steeper trajectory before treatment began. Reporting 2.73 (or 2.42) as the
causal effect would attribute pre-existing divergence to the treatment.
Note also that passing a pre-trend test would not have *proven* parallel
post-trends — but here we do not even get that far.

## Direction and size of the bias

Because the treated group's counterfactual trend is steeper than control's,
naive DiD is biased **upward**. If the differential linear trend of
+0.212/period continued into the post-period:

- Canonical DiD (pre-centre period 1.5 → post-centre 4.5, a 3-period span)
  absorbs 3 × 0.212 = **+0.64** of trend: 2.726 − 0.64 ≈ 2.09. The naive
  figure overstates the effect by roughly 30% relative to the adjusted one.
- Period-3-referenced DiD (1.5-period span to post-centre) absorbs
  1.5 × 0.212 = **+0.32**: 2.423 − 0.32 ≈ 2.11.
- The apparent *growth* of the effect from period 4 to 5 (+0.196) matches
  the pre-trend increment, so it is most parsimoniously trend, not a rising
  dynamic treatment effect.

## Alternative: DiD with group-specific linear trend (detrended event study)

Allowing each group its own linear trend, estimated on pre-periods and
extrapolated, gives:

| Estimator | Estimate | Bootstrap SE | 95% bootstrap CI |
|---|---|---|---|
| Trend-adjusted canonical DiD | **2.090** | 0.071 | [1.951, 2.229] |
| Trend-adjusted, vs period 3 | **2.105** | 0.080 | [1.951, 2.263] |
| Trend-adjusted event effect, period 4 | 2.113 | — | — |
| Trend-adjusted event effect, period 5 | 2.097 | — | — |

Two features support ≈ **2.1** as the effect estimate: (i) the two
trend-adjusted estimators, which start 0.30 apart before adjustment,
converge to within 0.02 of each other; (ii) the trend-adjusted dynamic
effects are flat (2.11, 2.10), consistent with a constant level shift at
treatment rather than a growing effect. A quadratic extrapolation of the
pre-gap instead gives 2.16 (period 4) and 2.22 (period 5) — close, so the
answer is not very sensitive to the exact trend functional form over this
short horizon. Leave-one-unit-out canonical DiD ranges only 2.719–2.731, so
no single unit drives anything.

### Sensitivity to the trend assumption (HonestDiD-style)

The trend adjustment replaces "parallel trends" with "the differential trend
continues linearly and unchanged" — still untestable in the post-period.
Bounding the post-period trend violation at M times the largest pre-period
gap increment (0.229/period), applied to the period-3-referenced DiD
(excluding sampling uncertainty):

| M | Bound on effect |
|---|---|
| 0.5 | [2.25, 2.60] |
| 1 | [2.08, 2.77] |
| 2 | [1.74, 3.11] |
| 3 | [1.39, 3.46] |

Breakdown: to explain the entire post jump with trend alone, the
differential slope would have to be 1.62/period — 7.6 times the observed
pre-treatment differential slope. The existence of a large positive effect
is therefore robust; its exact size (≈2.1 vs the naive 2.4–2.7) is what
depends on the trend assumption.

### Caveats and further alternatives

- If the pre-trend was transitory (e.g. anticipation, a temporary shock, or
  mean reversion about to flatten), linear extrapolation over-corrects and
  the truth lies between 2.1 and 2.42. If divergence was accelerating, 2.1
  is still too high. Four pre-periods cannot distinguish these; a longer
  pre-period would.
- A coincident treated-group shock at period 4 other than treatment cannot
  be ruled out from these data alone (no covariates, no negative-control
  outcome, no second control group).
- With covariates or richer donor structure, synthetic DiD / synthetic
  control (reweighting controls to match pre-trends) or interactive
  fixed-effects estimators would relax the linear-trend assumption; with
  only two aggregate groups and no covariates, the linear-trend DiD plus
  sensitivity bounds is the feasible credible option. Matching/weighting on
  pre-treatment outcomes or slopes at unit level is a possible robustness
  check.
- Standard errors here treat units as independent; if treatment was assigned
  at a higher cluster level, inference should cluster at that level (not
  identifiable from the file).

## Conclusion

Parallel pre-trends fail decisively (differential slope +0.212/period,
p ≈ 10⁻²²; joint pre-trend Wald χ²(3) = 123.4). Naive DiD (2.73 canonical,
2.42 vs last pre-period) is biased upward by roughly 0.3–0.6. Detrending by
the pre-treatment differential linear trend gives a treatment effect of
about **2.1 (95% CI ≈ [1.95, 2.26])**, flat across both post-periods, and
sensitivity bounds show a large positive effect survives trend violations
several times larger than anything seen pre-treatment. Report ≈2.1 with the
trend-continuation assumption stated explicitly — not the naive DiD.
