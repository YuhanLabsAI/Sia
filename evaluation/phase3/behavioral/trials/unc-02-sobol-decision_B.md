# unc-02 — Sobol decision (condition B)

Model, independent inputs:
$$Y=X_1+2X_2+X_1X_3,\quad X_1,X_2\sim U[0,1],\quad X_3\sim U[0,2]$$

Means/variances: $E[X_1]=E[X_2]=1/2$, $\mathrm{Var}(X_1)=\mathrm{Var}(X_2)=1/12$;
$E[X_3]=1$, $\mathrm{Var}(X_3)=1/3$.

$$E[Y]=\tfrac12+1+\tfrac12=2,\qquad 
\mathrm{Var}(Y)=\mathrm{Var}\big(X_1(1+X_3)\big)+4\mathrm{Var}(X_2)=\tfrac49+\tfrac13=\tfrac79\approx0.778$$

## Analytic Sobol indices

First order $S_i=\mathrm{Var}(E[Y\mid X_i])/\mathrm{Var}(Y)$;
total $S_{T_i}=E[\mathrm{Var}(Y\mid X_{-i})]/\mathrm{Var}(Y)$.

| Input | $E[Y\mid X_i]$ | $S_i$ | $S_{T_i}$ | $S_{T_i}-S_i$ |
|---|---|---:|---:|---:|
| $X_1$ | $1+2X_1$ | $3/7\approx0.429$ | $13/28\approx0.464$ | $1/28\approx0.036$ |
| $X_2$ | $1+2X_2$ | $3/7\approx0.429$ | $3/7\approx0.429$ | $0$ |
| $X_3$ | $3/2+X_3/2$ | $3/28\approx0.107$ | $1/7\approx0.143$ | $1/28\approx0.036$ |

Check: $\sum S_i=27/28$; the sole interaction is $S_{13}=1/28\approx0.036$
(from the $X_1X_3$ term), so $\sum S_i+S_{13}=1$.

## Ranking and decision

- First-order: $X_1 = X_2 \gg X_3$.
- Total-effect: $X_1 > X_2 \gg X_3$ — $X_1$ edges ahead only through its
  small interaction with $X_3$; $X_2$ is purely additive.
- Prioritise reducing uncertainty in $X_1$ first, then $X_2$ (nearly tied);
  $X_3$ last despite its wider range, because it enters only multiplied by
  $X_1\in[0,1]$ (mean slope $1/2$). Fixing $X_3$ alone can remove at most
  $\approx14\%$ of output variance, versus $\approx46\%$ for $X_1$ and
  $\approx43\%$ for $X_2$.
