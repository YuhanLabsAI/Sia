# unc-02 — Sobol decision (Condition A: WITHOUT Sia, plain Python)

Model: `Y = X1 + 2·X2 + X1·X3`, with independent `X1, X2 ~ U[0,1]`, `X3 ~ U[0,2]`.

## Result (exact, analytic)

`E[Y] = 2`, `Var(Y) = 7/9 ≈ 0.7778`.

| Input | S1 (first-order) | ST (total-effect) | ST − S1 (interaction share) |
|---|---|---|---|
| X1 | 3/7 ≈ 0.4286 | 13/28 ≈ 0.4643 | 1/28 ≈ 0.0357 |
| X2 | 3/7 ≈ 0.4286 | 3/7 ≈ 0.4286 | 0 |
| X3 | 3/28 ≈ 0.1071 | 1/7 ≈ 0.1429 | 1/28 ≈ 0.0357 |

The only interaction is X1×X3: `S13 = 1/28 ≈ 0.0357`. Checks: `ΣS1 = 27/28 ≈ 0.964` (< 1 by exactly the interaction), `ΣST = 29/28 ≈ 1.036` (> 1 by exactly the interaction, counted in both X1 and X3).

**Ranking, first-order:** X1 = X2 (tied) ≫ X3.
**Ranking, total-effect:** X1 > X2 ≫ X3.

## Analytic verification

Means/variances: `E[X1]=E[X2]=1/2`, `Var=1/12`; `E[X3]=1`, `Var(X3)=1/3`.

Conditional means give the first-order indices directly:

- `E[Y|X1] = X1 + 1 + X1·E[X3] = 2X1 + 1` → `Var = 4/12 = 1/3` → `S1(X1) = (1/3)/(7/9) = 3/7`.
- `E[Y|X2] = 1 + 2X2` → `Var = 1/3` → `S1(X2) = 3/7`.
- `E[Y|X3] = 3/2 + X3/2` → `Var = (1/4)(1/3) = 1/12` → `S1(X3) = (1/12)/(7/9) = 3/28`.

Functional ANOVA decomposition (exact, orthogonal):

```
Y = 2  +  (2X1 − 1)  +  (2X2 − 1)  +  (X3/2 − 1/2)  +  (X1 − 1/2)(X3 − 1)
      f0       f1            f2             f3                f13
Var:        1/3=12/36     1/3=12/36      1/12=3/36        1/36
```

Sum of component variances `= 28/36 = 7/9 = Var(Y)` ✓. Total-effect indices add every component involving that input: `ST(X1) = (12+1)/28 = 13/28`, `ST(X2) = 12/28 = 3/7`, `ST(X3) = (3+1)/28 = 1/7`.

Independent plain-Python Monte Carlo check (Saltelli pick-freeze, N = 400,000, seed 20261228; S1 by pick-freeze covariance, ST by Jansen's estimator):

```
mean = 1.9976 (exact 2)   Var = 0.7782 (exact 0.7778)
X1: S1 = 0.4268 (exact 0.4286)   ST = 0.4650 (exact 0.4643)
X2: S1 = 0.4277 (exact 0.4286)   ST = 0.4283 (exact 0.4286)
X3: S1 = 0.1064 (exact 0.1071)   ST = 0.1433 (exact 0.1429)
```

All within Monte Carlo error of the exact values.

## Ranking justification: total vs first-order, and the decision

The two rankings disagree only at the top, and the reason is structural, not numerical noise. X1 and X2 have identical main effects (X1's direct coefficient 1 plus its average interaction contribution `E[X3]=1` gives it the same effective slope, 2, as X2's explicit coefficient 2 — hence the exact tie in S1). But X1 additionally participates in the product term, so part of the output variance is only explained by X1 and X3 jointly. First-order indices are blind to that shared part; total-effect indices charge it to each participant. That is why X1 moves ahead of X2 under ST, and why X3's importance rises by a third in relative terms (0.107 → 0.143) even though it stays clearly third.

Which index should drive the decision depends on the decision:

- **Prioritising where to reduce uncertainty / where measurement or control effort buys the most variance reduction:** use ST. Fixing (perfectly learning) an input removes all variance components involving it, so the expected fractional variance reduction from fixing Xi alone is ST(Xi), not S1(Xi). On that criterion X1 is the first target (46% of variance), then X2 (43%), then X3 (14%). Using S1 here would understate X1 and X3 and would wrongly call X1 and X2 interchangeable.
- **Attributing variance / explaining the model additively, or screening for inputs that act purely on their own:** S1 is the right lens; it shows the model is ~96% additive, with a small (3.6%) X1×X3 interaction.
- **Factor fixing / dropping an input from the model:** the safe criterion is ST ≈ 0. No input qualifies — even X3, the weakest, carries ST = 0.143, so dropping it would discard ~14% of output variance (and all of the interaction). Dropping on S1 alone would be doubly wrong for X3 since its interaction share is a quarter of its total effect.

Caveat on magnitude: the X1-over-X2 edge is real but small (0.464 vs 0.429, i.e. the 3.6-point interaction). If the cost of reducing X1's uncertainty is materially higher than for X2, X2 could still be the better buy — Sobol indices rank variance leverage, not cost-effectiveness. But if costs are comparable, X1 first is the justified choice, and that conclusion is invisible if you only look at first-order indices.

Bottom line: **X1 > X2 ≫ X3 by total effect; X1 = X2 ≫ X3 by first-order; the difference is entirely the X1×X3 interaction (S13 ≈ 0.036), and no input is negligible enough to fix or drop.**
