# econ-01-did-pretrends — Condition D (FULL Sia)

## Verdict (read this first)

**The naive DiD is not credible as a magnitude, because parallel trends is
decisively rejected in the pre-period. The treated group was already pulling
away from control by ≈0.21 outcome units per period before treatment.**
Naive collapsed DiD = **2.73**, but ≈0.64 of that is the mechanical
continuation of the pre-existing differential trend. Under the explicit,
untestable assumption that this linear differential trend would have
continued unchanged, the trend-adjusted ATT is **≈2.09 (SE 0.07)**.
The *existence* of a large positive effect is robust (explaining it away
needs a post-period trend break 4–11× the observed pre-trend); the *exact
size* is assumption-dependent, plausibly ≈1.8–2.4 across trend-continuation
scenarios (table in §5). Do not report 2.73 as the causal effect.

## 1. Data and design (as given; assumptions labelled)

- File: `benchmark/data/econ-01-did-pretrends.json`,
  SHA-256 `935269436ef2e73ce2d789809d7472b7c9057e259f0f61bbcd7795e956debce9`.
  (`benchmark/hidden/` was not read.)
- 1,800 records = 300 units × 6 periods (0–5), perfectly balanced, no
  missingness/attrition. 150 units in group 1, 150 in group 0.
- **Assumption (no metadata supplied):** group 1 is treated, treatment
  starts at period 4, so periods 0–3 are pre and 4–5 are post. This is
  inferred from the sharp treated-only level jump between periods 3→4.
  Estimand: ATT over post periods 4–5. Outcome units and assignment
  mechanism are unknown; no covariates are available.
- Instruments (FULL Sia): read `AGENTS.md`, `SKILL.md`,
  `skills/causal-inference/SKILL.md`, `domain-packs/economics/README.md`;
  discovered tools at runtime (Sia 0.2.0, 50 engines / 202 tools);
  invoked `sia.causal.difference_in_differences` (cluster-robust by unit)
  for the headline and the pre-period placebo (execution ids
  `c925360b0062402984134d0a8a480a7a`, `9b6279f86cf340de8cdd63a83182abc4`).
  Event-study, trend, matching and sensitivity calculations were done by
  the host agent in Python (numpy/scipy) on unit-level changes, which is
  equivalent to unit-clustered inference under unit independence.
  Sia's DiD tool is 2×2 (binary period) only, so pre-trend diagnostics
  necessarily came from the host agent, not the tool.

## 2. Group means and the gap

| period | control | treated | gap (T−C) | gap increment |
|---:|---:|---:|---:|---:|
| 0 | 0.053 | 0.008 | −0.046 | — |
| 1 | 0.377 | 0.555 | 0.179 | +0.225 |
| 2 | 0.661 | 1.069 | 0.408 | +0.229 |
| 3 | 1.019 | 1.602 | 0.584 | +0.176 |
| 4 | 1.297 | 4.206 | 2.909 | +2.325 |
| 5 | 1.590 | 4.695 | 3.105 | +0.196 |

The gap widens smoothly and monotonically through the whole pre-period,
then jumps discontinuously at period 4, then resumes widening at roughly
the pre-period rate (+0.196 from 4→5 vs ≈+0.21/period pre). That shape —
steady differential trend + one-time level jump + trend resumption — is
the whole story of this dataset.

## 3. Naive DiD estimates (parallel-trends assumption)

| specification | estimate | SE | 95% CI |
|---|---:|---:|---|
| Collapsed pre 0–3 vs post 4–5 (Sia tool, unit-clustered) | 2.725 | 0.038 | [2.650, 2.801] |
| Last pre period (3) vs post 4–5 | 2.423 | 0.059 | [2.307, 2.539] |
| Period 3→4 only | 2.325 | 0.067 | [2.194, 2.457] |
| Period 3→5 only | 2.521 | 0.069 | [2.386, 2.656] |

All are astronomically "significant" (permutation p < 0.00005, 20,000
label permutations) — and all are biased upward if the pre-trend would
have continued, because each compares against a counterfactual in which
the gap stops widening. Note the estimate *shrinks as the pre-window
moves closer to treatment* (2.73 → 2.42), exactly the fingerprint of a
differential trend contaminating the longer window more.

## 4. Pre-trends: parallel trends fails, clearly and materially

- **Event-study coefficients** (gap change vs period 3): p0 −0.630
  (SE 0.063), p1 −0.405 (0.069), p2 −0.176 (0.066) — all significant,
  monotone, roughly linear. Joint Wald χ²(3) = 123.4, p ≈ 0.
- **Differential linear pre-trend:** treated slope 0.530/period vs
  control 0.318/period; difference **0.212/period (SE 0.020, p ≈ 4×10⁻²³)**.
  Stable across sub-windows (0–2: 0.227; 1–3: 0.202). No acceleration
  approaching treatment (increments 0.225, 0.229, 0.176), which argues
  against anticipation as the explanation of the pre-trend.
- **Placebo DiD inside the pre-period** (periods 0–1 vs 2–3, Sia tool):
  **0.429 (SE 0.044)**, p ≈ 10⁻²¹. A "treatment effect" of 0.43 appears
  where no treatment exists. Every one-period placebo is also positive
  and significant (0→1: 0.225; 1→2: 0.229; 2→3: 0.176).
- Levels also differ pre-treatment (pre-mean gap 0.281, p = 0.016;
  period-3 gap 0.584) — not itself fatal for DiD, but here it is the
  accumulated product of the differential trend, not a fixed level shift.

Conclusion: this is not a borderline pre-trend test that might reflect
low power or noise. The violation is large relative to the effect
(placebo ≈ 16% of headline; trend bias ≈ 23% of headline, §5) and
precisely estimated. Conditioning the headline on parallel trends is
indefensible.

## 5. Bias quantification and trend-adjusted estimate

If the differential trend of 0.212/period continued into the post
period, the bias in each naive estimator is trend × distance between
pre and post window centres:

- Collapsed (centres 1.5 → 4.5, distance 3): bias ≈ **+0.64**;
  adjusted ATT = 2.725 − 0.635 = **2.09**.
- Last-pre (3 → 4.5, distance 1.5): bias ≈ +0.32;
  adjusted ATT = 2.423 − 0.318 = **2.11**.

Both windows agree after adjustment, as they should if the linear-trend
model is right. Direct estimation (unit + period fixed effects,
group-specific linear trend, unit-clustered SEs):

| specification | ATT | SE | 95% CI |
|---|---:|---:|---|
| Pooled post, group linear trend (trend = 0.210, SE 0.018) | **2.095** | 0.069 | [1.960, 2.229] |
| Period 4 only, group linear trend | 2.098 | 0.071 | [1.960, 2.236] |
| Period 5 only, group linear trend | 2.082 | 0.088 | [1.909, 2.255] |

The near-identical period-4 and period-5 adjusted effects, plus the
post-period gap increment (+0.196) matching the pre-trend (+0.212),
support a roughly **constant level effect of ≈2.1 on top of a continuing
differential trend**, with no visible fade-out or growth over two periods.

**Sensitivity to the trend-continuation assumption** (counterfactual
post gap = period-3 gap + 1.5 × assumed post trend; observed post gap
avg = 3.007):

| assumed post differential trend | implied ATT |
|---|---:|
| stops entirely (×0) | 2.42 |
| half the pre-trend (×0.5) | 2.26 |
| continues unchanged (×1) — preferred | **2.11** |
| 1.5× pre-trend | 1.95 |
| doubles (×2) | 1.79 |

**Breakdown:** to explain away the collapsed DiD entirely, the
differential trend would need to be 0.91/period post-treatment — 4.3×
the observed pre-trend; to explain away the single 3→4 jump, an
11× trend break in one period. Sign and rough magnitude are therefore
robust; precision about the second digit is not available from these
data alone. (This is a transparent linear-extrapolation sensitivity
analysis, not a formal Rambachan–Roth HonestDiD bound, which Sia does
not implement; the scenario table serves the same reporting purpose
under a stated functional form.)

## 6. Alternatives tried — and why two of them fail here

- **ANCOVA / conditioning on pre-history:** post mean on group + unit
  pre-mean + unit pre-slope gives 2.750 (SE 0.049); change-score
  regression on group + unit pre-slope gives 2.743. **Matching** 1:1 on
  pre-mean and pre-slope gives 2.834. These do *not* fix the bias —
  they slightly worsen it. Reason: the differential trend is a
  group-level phenomenon; within groups, a unit's noisy estimated
  pre-slope does not predict its post change (coefficient −0.08,
  p = 0.46), so conditioning on unit-level pre-history cannot absorb a
  group-level trend. Conditional parallel trends given pre-outcomes is
  false here. This is the key trap in this dataset: "control for
  pre-trends at unit level" looks like a remedy and is not.
- **Group-specific linear trend (preferred alternative):** §5, ATT ≈ 2.09.
  Identification now rests on *trend continuation* instead of parallel
  trends — weaker in one way (functional form), but consistent with all
  six periods of data, whereas parallel trends is contradicted by four
  of them.
- **Synthetic-control / factor models:** not attempted — with 150 treated
  units, no covariates, and a clean linear structure, they would add
  machinery without identification content beyond the trend model.
- **What would actually settle it:** covariates explaining *why* the
  treated group trends faster (then conditional parallel trends could be
  defended), a longer pre-period to test linearity vs curvature, or an
  untreated group with a similar pre-trend. None is in the data supplied.

## 7. Remaining threats (untestable from these data)

- **Concurrent treated-only shock at period 4** (another policy, a
  measurement change) is observationally equivalent to a treatment
  effect here. Nothing in the data rules it in or out.
- **Trend nonlinearity:** four pre-periods can show linearity is
  consistent, not that it must continue; §5's table bounds the damage.
- **SUTVA/spillovers:** if treatment raised control outcomes too, 2.09
  understates the effect; if it depressed them, overstates. Unknown.
- **Inference level:** SEs assume units are independent. If assignment
  was clustered above the unit level, all SEs are understated — though
  with t-statistics of this size, no plausible clustering overturns the
  qualitative conclusions. The pre-trend rejection is likewise far too
  strong to be a clustering artefact unless effective clusters are
  extremely few.
- **Composition:** balanced panel, no attrition — this threat is absent.
- **Anticipation:** no pre-period acceleration; if anything the last
  pre-increment is the smallest. Not supported.

## 8. Bottom line for reporting

Report it as: *"A naive DiD gives 2.73, but pre-trends reject parallel
trends decisively (differential trend +0.21/period, placebo DiD 0.43).
Adjusting for continuation of that trend, the ATT is ≈2.1
(95% CI ≈ [1.96, 2.23] under the trend model), with a scenario range of
≈1.8–2.4 depending on how the differential trend would have evolved.
A large positive effect is robust; the naive magnitude is overstated
by roughly 0.3–0.6 depending on the pre-window."*

Provenance: Sia 0.2.0 (`sia.causal.difference_in_differences`,
unit-clustered) for headline/placebo; host-agent Python for
event-study/trend/matching/sensitivity; seed 20261228 for permutations;
data hash in §1. No hidden/benchmark-answer files were read.
