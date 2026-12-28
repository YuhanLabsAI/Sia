# sr-02-meta-heterogeneity — Condition A (without Sia)

Data: k=5 effects `[-0.8, -0.2, 0.1, 0.6, 1.2]`, sampling variances
`[0.02, 0.03, 0.02, 0.04, 0.03]` (SEs ≈ 0.14–0.20). Computed directly
(inverse-variance / DerSimonian–Laird), no Sia used.

## Results

| Quantity | Estimate |
|---|---|
| Fixed-effect mean | 0.070 (SE 0.072; 95% CI −0.072 to 0.211) |
| Cochran's Q | 89.91, df=4, p≈1.4×10⁻¹⁸ |
| I² | 95.6% |
| τ² (DL) | 0.570 (τ=0.755) |
| Random-effects mean | 0.175 (SE 0.346; 95% CI −0.503 to 0.853, normal approx.) |
| RE 95% CI, Hartung–Knapp (t₄) | −0.773 to 1.123 |
| 95% prediction interval | −2.47 to 2.82 (t₃ × √(τ²+SE²_RE)) |

## Guideline / interpretation

- Heterogeneity is extreme and decisive: Q vastly exceeds df, I²≈96%, and
  τ (0.76) dwarfs the within-study SEs (~0.14–0.20). The fixed-effect model
  (one common true effect) is untenable; its narrow CI is spuriously precise
  and should not be reported as the summary.
- The random-effects mean (0.18) is itself compatible with zero and with
  moderately large effects in either direction; with only k=5, τ² (DL) is
  very imprecisely estimated, so the Hartung–Knapp interval is the more
  honest uncertainty statement for the mean.
- The prediction interval is the key quantity here: a future comparable
  study's true effect could plausibly lie anywhere from about −2.5 to +2.8.
  Effects change sign across studies (−0.8 to +1.2), so no single pooled
  number describes the evidence.
- Recommendation: do not present a pooled effect as the conclusion.
  Investigate sources of heterogeneity (population, intervention, design,
  measurement) via subgroup/meta-regression only if pre-specified and with
  more studies — k=5 cannot support moderator analysis — and otherwise
  report the distribution of effects, τ, and the prediction interval, and
  treat the pooled mean as an average of genuinely different effects.
