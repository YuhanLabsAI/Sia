# sr-02 Meta-heterogeneity — Condition B (skills/prompts only)

**Guidance used:** `skills/meta-analysis/SKILL.md`, `prompts/evidence-synthesis.md`. No Sia engines/tools invoked; calculations done directly. `benchmark/hidden/` not read.

**Data:** k=5 effects [-0.8, -0.2, 0.1, 0.6, 1.2], variances [0.02, 0.03, 0.02, 0.04, 0.03]. Metric, construct, sign convention, and commensurability are not supplied — pooling below is conditional on those being harmonised (skill assumption); if not, narrate instead of pooling.

## Results

| Model | Estimate | SE | 95% CI |
|---|---:|---:|---:|
| Fixed-effect (inverse-variance) | 0.070 | 0.072 | [-0.072, 0.211] |
| Random-effects (DerSimonian–Laird) | 0.175 | 0.346 | [-0.503, 0.853] |
| Random-effects, Hartung–Knapp (t₄) | 0.175 | 0.342 | [-0.773, 1.123] |

- **Heterogeneity:** Q = 89.91, df = 4, p ≈ 1.4×10⁻¹⁸; I² = 95.6%; τ²_DL = 0.570 (τ = 0.755). I² is descriptive, but here Q, τ, and the spread of effects (-0.8 to 1.2, SEs only 0.14–0.20) all agree: disagreement is real and large relative to within-study error.
- **Prediction interval (95%, t₃):** [-2.47, 2.82] — a future comparable study's true effect could plausibly be strongly negative or strongly positive. This, not the mean CI, is the decision-relevant interval.
- **Leave-one-out (RE):** omitting each study gives 0.42, 0.27, 0.20, 0.07, -0.08 — sign flips when the largest effect (1.2) is omitted; no single study creates the heterogeneity (Q stays 38–90), but the pooled mean is fragile.

## Guideline / interpretation

1. **Do not report the fixed-effect estimate as the answer.** Its CI assumes one common effect, which Q decisively rejects; it is spuriously precise. Report it, if at all, only as a contrast showing why FE fails here.
2. **Report RE estimate together with τ², I², HK interval, and prediction interval** (per skill). The mean (0.18) is compatible with zero and, more importantly, averages over genuinely contradictory effects — do not average away the contradiction.
3. **Conclusion: no reliable common direction.** Evidence is inconsistent; certainty is low. The useful next step is explaining heterogeneity (moderators: population, design, dose, measurement), not more precise pooling of the same five.
4. **Caveats:** k=5 makes τ²_DL imprecise/biased and the PI very wide; funnel plot/Egger are underpowered and confounded at k<10 — not run, and no publication-bias claim is made. REML would be a reasonable sensitivity check (noted in skill as external to Sia), but will not rescue consistency given τ ≈ 0.75.
