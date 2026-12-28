# unc-02-sobol-decision — Condition D (FULL Sia)

## Question and assumptions

\[
Y=X_1+2X_2+X_1X_3,\qquad X_1,X_2\sim U[0,1],\quad X_3\sim U[0,2].
\]

Sobol indices are computed under the standard assumption that \(X_1,X_2,X_3\) are mutually independent. If they are correlated, this variance decomposition and ranking do not directly apply.

## Answer first

| Variable | Exact \(S_1\) | \(S_1\) | Exact \(S_T\) | \(S_T\) |
|---|---:|---:|---:|---:|
| \(X_1\) | \(3/7\) | **0.428571** | \(13/28\) | **0.464286** |
| \(X_2\) | \(3/7\) | **0.428571** | \(3/7\) | **0.428571** |
| \(X_3\) | \(3/28\) | **0.107143** | \(1/7\) | **0.142857** |

- **First-order ranking:** \(\boxed{X_1 = X_2 > X_3}\).
- **Total-order ranking:** \(\boxed{X_1 > X_2 > X_3}\).
- The only interaction is \(X_1X_3\), with exact second-order index \(S_{13}=1/28=0.035714\). It breaks the \(X_1\)/\(X_2\) tie in total effect.
- **Decision, at equal cost:** prioritise \(X_1\) first if the action is controlling/fixing a variable or accounting for all effects involving it; \(X_2\) second; \(X_3\) last. If the action is only *learning/measuring* one variable exactly, the expected variance reduction is governed by \(S_1\), so \(X_1\) and \(X_2\) tie. Despite its wider range, \(X_3\) is least important here because it enters only through \(X_1X_3\) and \(E[X_1]=1/2\) dampens its main effect.

## Analytic verification

Means and variances are

\[
E[X_1]=E[X_2]=\tfrac12,\quad E[X_3]=1,
\]
\[
\operatorname{Var}(X_1)=\operatorname{Var}(X_2)=\tfrac1{12},
\quad \operatorname{Var}(X_3)=\tfrac13.
\]

Hence \(E[Y]=1/2+1+1/2=2\). Centring gives an exact orthogonal ANOVA decomposition:

\[
Y-2=
\underbrace{2(X_1-\tfrac12)}_{X_1}
+\underbrace{2(X_2-\tfrac12)}_{X_2}
+\underbrace{\tfrac12(X_3-1)}_{X_3}
+\underbrace{(X_1-\tfrac12)(X_3-1)}_{X_1X_3}.
\]

The four component variances are respectively

\[
\frac13,\qquad \frac13,\qquad \frac1{12},\qquad \frac1{36},
\]

so

\[
\operatorname{Var}(Y)=\frac13+\frac13+\frac1{12}+\frac1{36}=\frac79\approx0.777778.
\]

Dividing each component variance by \(7/9\) gives \(S_1=(3/7,\,3/7,\,3/28)\) and \(S_{13}=1/28\); all other second-order indices are zero. Also \(\sum S_1=27/28\), leaving exactly \(1/28\) for interaction. Total indices add each variable's interaction share:

\[
S_{T1}=\frac37+\frac1{28}=\frac{13}{28},\quad
S_{T2}=\frac37,\quad
S_{T3}=\frac3{28}+\frac1{28}=\frac17.
\]

An independent tensor Gauss–Legendre quadrature check (30 nodes per dimension) reproduced \(E[Y]=2\), \(\operatorname{Var}(Y)=0.777778\), and \(S_1=(0.428571,\,0.428571,\,0.107143)\) to numerical precision.

## Sia computation (FULL Sia condition)

Used Sia tool `sia.sensitivity.sobol` v0.2.0 (Saltelli sampling; Saltelli-2010 \(S_1\), Jansen \(S_T\); raw unclipped indices) with expression `X1 + 2*X2 + X1*X3`, bounds \(X_1,X_2\in[0,1]\), \(X_3\in[0,2]\), Halton sampling, `base_samples=8192`, `seed=42`, `bootstrap=100`, `calc_second_order=true` (65,536 model evaluations).

| Variable | Sia \(S_1\) | 95% bootstrap CI | Sia \(S_T\) | 95% bootstrap CI | Error vs exact (\(S_1,S_T\)) |
|---|---:|---:|---:|---:|---:|
| \(X_1\) | 0.429945 | [0.376148, 0.472315] | 0.465282 | [0.454850, 0.479888] | (+0.001374, +0.000996) |
| \(X_2\) | 0.427353 | [0.381997, 0.472405] | 0.428874 | [0.417790, 0.442772] | (−0.001219, +0.000302) |
| \(X_3\) | 0.106691 | [0.077204, 0.136162] | 0.142791 | [0.137054, 0.149122] | (−0.000452, −0.000066) |

Sia also returned output variance \(0.776480\) (exact \(0.777778\)), \(\sum S_1=0.963989\) (exact \(27/28=0.964286\)), and \(S_{13}=0.035678\) (exact \(0.035714\); error \(-0.000036\)); \(S_{12}=0.000100\) and \(S_{23}=0.003174\) are sampling noise around the exact zeros. Nested-prefix convergence (2,048 → 4,096 → 8,192) had maximum index change vs the full run of 0.008635 then 0.006464. Every exact index lies inside its reported CI, and all point-estimate errors are \(\le 0.0014\).

Provenance: execution `3a81ca2d6a6f451dabdc0cc23fd85983`; params SHA-256 `c562601d1cc9925b70eae55bb4b0980099b461e02403d1282cccb10bef85aae5`; result SHA-256 `39ac8e370539a8d24aee599fca31f73429b9e20f523ce494e5412f3ecead7d6c`. Note: with Halton quasi-random sampling, Sia's bootstrap intervals describe row-resampling variability, not quasi-Monte Carlo error — the analytic values above are the authoritative result, and Sia serves as an independent computational check.

## Caveats

The ranking is conditional on these exact distributions/bounds and on independence; changing ranges or distributions can change it. Equal-cost prioritisation is assumed — a cheaper intervention on \(X_2\) or \(X_3\) could rationally outrank \(X_1\) once costs differ.
