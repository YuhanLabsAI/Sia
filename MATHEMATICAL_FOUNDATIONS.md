# Mathematical Foundations

Every numerical tool reports assumptions, units (where applicable),
precision, tolerances, convergence information, error estimates, and
limitations. Numerical approximations are never represented as exact
symbolic results. Validation is against analytical solutions, published
reference values, mathematical invariants, independent implementations, and
boundary conditions.

## Optimization
Nelder-Mead simplex (reflection/expansion/contraction/shrink; local,
derivative-free, no general global guarantee), grid/random baselines,
finite-difference gradient descent, evolutionary (mu+lambda) search, and
Pareto dominance for multi-objective fronts (frontier is relative to the
sampled candidate set only). References: ALGORITHM_REGISTRY.json.

## Numerical analysis
Simpson (O(h^4) panels) and trapezoidal (O(h^2)) quadrature for smooth
integrands; bisection (robust, sign-change bracket) and Newton (quadratic
near simple roots, divergence possible) root finding; Gaussian elimination
with partial pivoting (O(n^3), residuals reported for ill-conditioning);
central-difference derivatives with step-size error trade-off.

## Differential equations and simulation
Classical fixed-step RK4 (local error O(h^5)); stiff systems require
implicit/adaptive methods (SciPy/Diffrax adapters) and Sia says so instead
of silently integrating badly. Discrete-event simulation with seeded RNG;
warm-up and run-length choices are recorded. Monte Carlo error scales as
O(1/sqrt(N)); standard errors are always reported.

`sia.simulation.sir` uses the standard Kermack–McKendrick
parameterisation with frequency-dependent mass action:
dS/dt = −β·S·I/N, dI/dt = β·S·I/N − γ·I, dR/dt = γ·I, so R0 = β/γ.
β and γ are rates per unit time (one step = one time unit, mean
infectious period 1/γ), not per-step probabilities; they may exceed 1
and β must not be pre-scaled by 1/N. Each step is subdivided so
max(β,γ)·h ≤ 0.05, with per-substep infection probability
1 − exp(−β·(I/N)·h) and recovery probability 1 − exp(−γ·h); under
homogeneous mixing the transition counts are exactly
Binomial(S, p_infect) / Binomial(I, p_recover). Validated against the
final-size equation z = 1 − exp(−R0·z): R0 = 3 gives attack rate
z ≈ 0.9405, and R0 = 0.5 dies out (regression test in
`tests/test_sia.py`). Before 2026-12-28 β was an unnormalised
per-contact probability — old inputs/results are not comparable.

## Statistics and Bayesian inference
Welch's t-test (unequal variances; p-values only when a correct t
distribution is available, otherwise labelled approximation or omitted),
bootstrap percentile intervals (Efron 1979), Beta-Binomial conjugate
posteriors with priors stated, regression with residual diagnostics,
hypothesis tests with assumptions named. Unsupported numerical confidence
scores are never substitutes for evidence.

## Experimental design and sensitivity
Full factorial designs (combinatorial cost stated), Latin hypercube
sampling (McKay et al. 1979; marginal stratification), parameter sweeps,
one-at-a-time sensitivity (interactions missed) and Sobol variance-based global sensitivity indices (Phase II; estimator assumptions and sample size reported).

## Symbolic and formal methods
Exact symbolic computation only via optional SymPy; without it, symbolic
tools return capability-unavailable rather than numeric impersonation.
Propositional SAT/logic checking is size-capped; Lean/Z3/cvc5 are external
adapter paths for real theorem proving. Dimensional analysis and error
propagation follow first-order Taylor propagation with independence
assumptions stated.

## Discovery mathematics
Genetic-programming symbolic regression: fitness trades error against
expression complexity, best-per-complexity Pareto front retained (PySR /
AI Feynman pattern), holdout validation required, bloat controlled.
Evaluator-guided program search follows the FunSearch/AlphaEvolve pattern
with exact evaluators; novelty is never claimed from search failure.

## Phase II additions (0.2.0)

- **Meta-analysis:** inverse-variance fixed-effect and
  DerSimonian-Laird random-effects pooling (tau2 is a moment estimator,
  biased down with few studies — stated in output), Hartung-Knapp
  intervals, Q/I2/H2 heterogeneity, prediction intervals,
  meta-regression, leave-one-out, funnel-plot asymmetry checks.
  Pooling never fixes publication or within-study bias.
- **Causal inference:** DAG d-separation and adjustment-set search,
  propensity/IPW, AIPW (doubly robust), instrumental variables,
  difference-in-differences, sensitivity bounds. Identification
  assumptions are returned in every result; estimators do not create
  identification the design does not support.
- **Time series:** decomposition, stationarity and autocorrelation
  diagnostics, forecasting with stated model assumptions,
  change-point detection, time-series cross-validation (no future
  leakage by construction of folds).
- **Power/sample size:** noncentral-t via SciPy when available
  (strictly more exact), otherwise a labelled approximation; backend
  stated per result.
- **Calibration / posterior predictive checks** and multiple-comparison
  corrections (family-wise/FDR) with the correction named in output.
