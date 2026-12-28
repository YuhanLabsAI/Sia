# sr-02 Meta-analysis heterogeneity — Condition D (FULL Sia)

Data: k=5, effects [-0.8,-0.2,0.1,0.6,1.2], variances [0.02,0.03,0.02,0.04,0.03].
Tools: Sia `sia.meta.pool` + `sia.meta.leave_one_out` (v0.2.0), cross-checked by independent hand calculation (exact agreement for FE/Q/DL).

## Results

| Model | Estimate | SE | 95% CI |
|---|---:|---:|---|
| Fixed-effect (FE) | 0.070 | 0.072 | [-0.072, 0.211] |
| Random-effects, REML (Sia default) | 0.175 | 0.342 | [-0.495, 0.845] (Wald); Hartung–Knapp [-0.773, 1.123] |
| Random-effects, DerSimonian–Laird | 0.175 | 0.346 | [-0.503, 0.853]; HK [-0.773, 1.123] |

Heterogeneity: Cochran's Q = 89.91, df = 4, p = 1.4e-18. I² = 95.6% (Q-based; 95.5% under REML), H² = 22.5.
tau² = 0.557 (REML; tau = 0.746) / 0.570 (DL; tau = 0.755); typical sampling variance ≈ 0.027, so between-study variance is ~21× within-study variance.

95% prediction interval (REML, Higgins–Thompson–Spiegelhalter t, k−2 df): [-2.44, 2.79] (DL: [-2.47, 2.82]; z-based REML PI [-1.43, 1.78]).

Leave-one-out (REML): pooled estimate ranges -0.084 (omit study 5, effect 1.2) to 0.422 (omit study 1, effect -0.8); I² stays 92–97% in every omission. No single study explains the heterogeneity; the extremes drive the mean's sign/magnitude.

## Guideline-concordant interpretation

- Per Cochrane Handbook guidance, I² in the 75–100% range indicates considerable heterogeneity; thresholds overlap and I² is descriptive (proportion of variation beyond sampling error), not an absolute measure — here tau (0.75, on the effect scale) confirms the dispersion is substantively huge, not merely a precision artefact.
- The FE model assumes one common true effect; Q rejects that decisively. Reporting FE 0.07 ± 0.07 would be spuriously precise and misleading. Do not headline FE.
- The RE mean (0.17) is an average of genuinely different, sign-crossing effects (-0.8 to +1.2), not an estimate of a shared effect. Its CI includes 0, and the prediction interval shows a future comparable study's true effect could plausibly be strongly negative or strongly positive. The pooled mean alone is therefore not a decision-grade summary.
- Correct next steps before any substantive claim: investigate sources of heterogeneity (population, intervention, design, outcome coding/sign conventions, moderators via subgroup/meta-regression — though k=5 gives almost no power for meta-regression and tau² is very imprecisely estimated); verify commensurability of effects; consider whether pooling is meaningful at all vs. structured narrative synthesis. Funnel/Egger publication-bias tests are not interpretable at k=5 (<10).
- Estimator choice (REML vs DL vs PM) barely moves the estimate here; the dominant uncertainty is real between-study heterogeneity plus tiny k, captured better by the HK interval and PI than by the Wald CI.

Bottom line: considerable, unexplained heterogeneity; no reliable common/average effect is established by these five studies.
