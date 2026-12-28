# unc-02-sobol-decision — Condition C (Sia tools only)

## Question

Model, with independent inputs

\[
Y = X_1 + 2X_2 + X_1X_3,\qquad
X_1,X_2\sim U[0,1],\quad X_3\sim U[0,2].
\]

Compute first-order ($S_1$) and total-order ($S_T$) Sobol indices, rank the
inputs by the value of reducing their uncertainty, justify total- vs
first-order for that decision, and verify against the analytic variance
decomposition.

## Answer first

**Ranking for reducing/controlling an input's uncertainty (total-order):
$X_1 \;>\; X_2 \;>\; X_3$.**

| Input | $S_1$ (analytic) | $S_T$ (analytic) | $S_T-S_1$ (interaction share) |
|---|---|---|---|
| $X_1$ | $3/7 = 0.4286$ | $13/28 = 0.4643$ | $1/28 = 0.0357$ |
| $X_2$ | $3/7 = 0.4286$ | $3/7 = 0.4286$ | $0$ |
| $X_3$ | $3/28 = 0.1071$ | $1/7 = 0.1429$ | $1/28 = 0.0357$ |

The only interaction is $X_1\!:\!X_3$, with second-order index
$S_{13}=1/28\approx0.0357$ ($S_{12}=S_{23}=0$).
$\sum S_1 = 27/28 \approx 0.9643$ (the missing $1/28$ is the interaction);
$\sum S_T = 29/28 \approx 1.0357 > 1$ because the interaction is counted in
both $X_1$'s and $X_3$'s totals. That is expected, not an error.

## Why total-order is the right ranking here — and when it is not

$S_1$ and $S_T$ answer different decision questions, so the ranking must be
tied to the intervention:

- **First-order** $S_{1,i}=\mathrm{Var}(E[Y\mid X_i])/\mathrm{Var}(Y)$ is the
  expected fraction of output variance removed by *learning $X_i$ exactly*
  (perfect measurement / value of information), since
  $E[\mathrm{Var}(Y\mid X_i)] = (1-S_{1,i})\mathrm{Var}(Y)$.
  On that criterion $X_1$ and $X_2$ **tie** (each removes $3/7\approx42.9\%$
  in expectation, leaving $4/9\approx0.444$), and $X_3$ is a distant third
  ($10.7\%$, leaving $25/36\approx0.694$).
- **Total-order** $S_{T,i}=E[\mathrm{Var}(Y\mid X_{-i})]/\mathrm{Var}(Y)$
  includes every term involving $X_i$, interactions included. It is the
  fraction of $\mathrm{Var}(Y)$ that disappears if $X_i$'s variability is
  *eliminated/controlled* (fixed at its mean here), and, for this model,
  halving $\mathrm{Var}(X_i)$ at fixed mean removes exactly
  $\tfrac12 S_{T,i}\mathrm{Var}(Y)$. Reducing $X_1$'s spread also shrinks the
  $X_1X_3$ interaction term, which $S_1$ alone does not credit to $X_1$.

"Reducing uncertainty" in the sense of narrowing/controlling an input's
distribution is therefore ranked by $S_T$: $X_1$ first ($46.4\%$ of output
variance involves $X_1$), then $X_2$ ($42.9\%$), then $X_3$ ($14.3\%$).
The $S_1$ tie between $X_1$ and $X_2$ is exactly the trap: their main
effects are equal, but only $X_1$ also drives the interaction, so $X_1$ is
strictly the better target for uncertainty reduction — while for a pure
measurement purchase the two are worth the same in expectation. $X_3$ is
last under either criterion, though $S_1$ understates it more in relative
terms ($0.107$ vs $0.143$; a third of its total contribution is interaction).
$S_T\approx0$ would also be the factor-fixing/screening criterion; no input
is anywhere near fixable here.

Concrete check (fixing one input at its mean, others still random):
$\mathrm{Var}(Y)$ falls from $7/9\approx0.778$ to $5/12\approx0.417$
(fix $X_1$), $4/9\approx0.444$ (fix $X_2$), $2/3\approx0.667$ (fix $X_3$) —
reductions of $46.4\%$, $42.9\%$, $14.3\%$, i.e. exactly $S_T$.

## Analytic variance decomposition (verification)

Centre the inputs: $x_1=X_1-\tfrac12$, $x_2=X_2-\tfrac12$, $x_3=X_3-1$, with
$\mathrm{Var}(x_1)=\mathrm{Var}(x_2)=1/12$, $\mathrm{Var}(x_3)=1/3$. Then

\[
Y-2 = 2x_1 + 2x_2 + \tfrac12 x_3 + x_1x_3,
\]

an orthogonal (functional-ANOVA) decomposition under independence:
$E[Y]=2$, and

| Component | Term | Variance | Share of $\mathrm{Var}(Y)$ |
|---|---|---|---|
| $X_1$ main | $2x_1$ | $4\cdot\frac1{12}=\frac13$ | $3/7=0.4286$ |
| $X_2$ main | $2x_2$ | $4\cdot\frac1{12}=\frac13$ | $3/7=0.4286$ |
| $X_3$ main | $\tfrac12x_3$ | $\frac14\cdot\frac13=\frac1{12}$ | $3/28=0.1071$ |
| $X_1X_3$ interaction | $x_1x_3$ | $\frac1{12}\cdot\frac13=\frac1{36}$ | $1/28=0.0357$ |
| **Total** | | $\frac13+\frac13+\frac1{12}+\frac1{36}=\frac79\approx0.7778$ | $1$ |

Hence $S_1$ = main-effect shares above, and
$S_{T,1}=3/7+1/28=13/28$, $S_{T,2}=3/7$, $S_{T,3}=3/28+1/28=1/7$.
Note the design of the example: $X_3$ has the widest input range, yet the
smallest effect, because it enters only through $X_1X_3$ with
$E[X_1]=\tfrac12$ scaling its main effect; and $X_2$'s coefficient of 2
exactly offsets $X_1$'s combined main-effect pathways at first order.

## Sia tool computation (condition C: tools only, via SDK)

Run from `~/workspace/sia-lab` with `PYTHONPATH=src`, using
`SiaLab().invoke(...)`. No skill/prompt files were read.

### 1. `sia.sensitivity.sobol`

Parameters: `expression="X1 + 2*X2 + X1*X3"`,
`bounds={"X1":[0,1],"X2":[0,1],"X3":[0,2]}`, `base_samples=32768`,
`seed=42`, `bootstrap=200`, `sampling="halton"`, `calc_second_order=true`.
Saltelli sampling; $S_1$ Saltelli-2010 estimator, $S_T$ Jansen estimator,
indices raw/unclipped; 262,144 model evaluations.

| Input | $\hat S_1$ | analytic $S_1$ | $\hat S_T$ | analytic $S_T$ | $\hat S_T-\hat S_1$ |
|---|---|---|---|---|---|
| $X_1$ | 0.4289 | 0.4286 | 0.4655 | 0.4643 | 0.0366 |
| $X_2$ | 0.4285 | 0.4286 | 0.4287 | 0.4286 | 0.0002 |
| $X_3$ | 0.1072 | 0.1071 | 0.1426 | 0.1429 | 0.0353 |

- $\sum\hat S_1 = 0.9646$ (analytic $0.9643$);
  $\sum\hat S_T = 1.0367$ (analytic $1.0357$).
- Estimated output variance $0.77745$ vs analytic $7/9=0.77778$ (−0.04%).
- Second-order estimates: $\hat S_{13}=0.0353$ (analytic $0.0357$),
  $\hat S_{12}=0.00023$, $\hat S_{23}=-0.00009$ (both analytic $0$; the tiny
  negative is sampling noise, reported unclipped by the tool).
- Bootstrap 95% CIs (row-resampling; with Halton sampling these describe
  resampling variability, not QMC error, per the tool's own assumption note):
  $S_{T,1}\in[0.4575,0.4735]$, $S_{T,2}\in[0.4231,0.4348]$,
  $S_{T,3}\in[0.1396,0.1455]$ — the $X_1>X_2>X_3$ total-order ranking is
  separated by these intervals, while the $S_1$ intervals for $X_1$ and $X_2$
  overlap almost completely, consistent with the analytic tie.
- Nested-prefix convergence: max |index change| vs the full sample was
  $0.00112$ at 8,192 and $0.00105$ at 16,384 base samples — estimates are
  stable well beyond what the ranking decision needs.
- No plausibility warnings; all indices inside $[0,1]$.

### 2. `sia.uncertainty.monte_carlo` (independent moment check)

Parameters: same expression; uniform inputs on the same bounds;
`samples=200000`, `seed=42`.
Result: mean $2.0029$ (MC SE $0.0020$; analytic $2$),
std $0.88150$ (analytic $\sqrt{7/9}=0.88192$),
median $1.969$, 2.5%/97.5% percentiles $0.431$ / $3.826$.

## Conclusion

Tool estimates and the analytic decomposition agree to ~0.001 on every
index. Prioritise reducing $X_1$'s uncertainty, then $X_2$'s, then $X_3$'s
(total-order $0.464 > 0.429 > 0.143$), because $X_1$ additionally carries
the $X_1X_3$ interaction ($S_{13}=0.036$) that first-order indices omit —
with the caveat that if the intervention is purely *measuring* one input
exactly, expected variance reduction is governed by $S_1$ and $X_1$/$X_2$
are tied at $0.429$.
