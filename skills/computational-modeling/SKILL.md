---
name: computational-modeling
description: Build, calibrate, and validate models with explicit assumptions and limits.
---

# Computational Modeling

Build models that are validated against data they were not fitted on.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a model must be built, calibrated and validated on data it was not fitted on, with regime limits stated.

## When not to use

a direct measurement or closed-form solution answers the question more credibly than a model.

## Assumptions

Structure (equations/mechanism) and parameters are separable claims; calibration cannot rescue wrong structure.

## Method (adapt freely)

1. State the model's purpose and the decisions it will inform.
2. Write governing equations with assumptions and parameter meanings.
3. Non-dimensionalize or scale-check before coding.
4. Calibrate on one dataset; validate on held-out data.
5. Run sensitivity analysis to find which parameters actually matter.
6. Document where the model breaks (regime limits) in the output.

## Instruments (Sia tools)

- `sia.simulation.ode_rk4`
- `sia.sensitivity.one_at_a_time`
- `sia.sensitivity.sobol`
- `sia.stats.cross_validation`
- `sia.stats.calibration`
- `sia.stats.posterior_predictive_check`
- `sia.uncertainty.monte_carlo`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Specify governing equations, parameter meanings/units, calibration vs validation splits before fitting; use cross-validation folds that respect dependence (grouped/time splits where needed).

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.stats.cross_validation", {"X": [[1.0], [2.0], [3.0], [4.0], [5.0], [6.0]],
                 "y": [2.1, 3.9, 6.2, 7.8, 10.1, 11.9], "folds": 3, "seed": 42}))
print(lab.invoke("sia.stats.calibration", {"y_true": [0, 1, 1, 0, 1], "y_prob": [0.1, 0.8, 0.6, 0.3, 0.9]}))
```

## Result interpretation

Holdout error estimates predictive performance in the sampled regime only. Calibration metrics (Brier/ECE) judge probability honesty, not discrimination (AUC) — report both.

## Verification

- [ ] Holdout error reported separately from calibration error.
- [ ] Parameter identifiability checked (sensitivity/correlation).
- [ ] Assumptions and regime limits travel with every result.
- [ ] Reproduce a known limiting case; confirm no validation row influenced any fitted quantity, including scalers/imputers.

## Failure modes and failure handling

- Overfitting: many parameters, little data, no holdout.
- Validating on calibration data and calling it prediction.
- Hiding structural assumptions inside code constants.

Recovery: On validation failure, diagnose structure vs parameters vs data shift with residuals/posterior predictive checks before adding parameters.

## Limitations

Cross-validation reuses data and can leak through preprocessing fitted on all rows; Sobol indices assume independent inputs over stated bounds.

## Evidence requirements

Equations + assumptions, split definitions, calibration and holdout errors separately, sensitivity ranking, regime limits travelling with results.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
