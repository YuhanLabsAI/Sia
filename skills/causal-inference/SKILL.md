---
name: causal-inference
description: DAGs, identification, confounding control, and sensitivity to unmeasured confounding.
---

# Causal Inference

Estimate causal effects only when identification assumptions are explicit and defensible.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a causal effect must be estimated from observational/quasi-experimental data with explicit identification.

## When not to use

randomisation is feasible — randomise (experimental-design) instead of modelling confounding away.

## Assumptions

The DAG is causally sufficient enough for the chosen strategy; positivity/overlap holds; no interference (SUTVA) or it is modelled.

## Method (adapt freely)

1. Draw the DAG before choosing covariates.
2. State the estimand (ATE/ATT/CATE) and identification strategy.
3. Check overlap/positivity; trim or re-target honestly if violated.
4. Avoid conditioning on colliders and post-treatment variables.
5. Use negative controls / placebo outcomes where possible.
6. Quantify sensitivity to unmeasured confounding (e.g. E-value style bounds).

## Instruments (Sia tools)

- `sia.causal.dag_d_separation`
- `sia.causal.adjustment_set`
- `sia.causal.propensity`
- `sia.causal.aipw`
- `sia.causal.difference_in_means`
- `sia.causal.difference_in_differences`
- `sia.causal.instrumental_variable`
- `sia.causal.sensitivity_bounds`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Encode DAG edges, treatment and outcome; ask for adjustment-set validation/suggestions before touching outcome data. For propensity/AIPW supply treatment, outcome and pre-treatment covariates only.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
# Z confounds X -> Y; the adjustment set must block X <- Z -> Y without conditioning on descendants of X.
print(lab.invoke("sia.causal.adjustment_set", {"edges": [["Z", "X"], ["Z", "Y"], ["X", "Y"]],
                 "treatment": "X", "outcome": "Y", "suggest": True}))
```

## Result interpretation

Estimates are causal only under the stated identification assumptions, which the data cannot verify. Extreme propensities mean extrapolation — re-target the estimand or trim transparently.

## Verification

- [ ] DAG and adjustment set justified in writing.
- [ ] Overlap diagnostics reported.
- [ ] Sensitivity bound accompanies the headline estimate.
- [ ] Placebo/negative-control outcome shows no effect; alternative identification strategy gives a compatible estimate or the discrepancy is explained.

## Failure modes and failure handling

- Adjusting for a collider and inducing bias.
- Propensity model with no overlap, extrapolated silently.
- Causal language for a purely associational design.

Recovery: If overlap fails, change the target population/estimand and say so; never report IPW with extreme weights as if routine.

## Limitations

Backdoor criterion is sufficient, not necessary; sensitivity bounds quantify fragility to unmeasured confounding, they do not remove it. DAG correctness is your scientific claim.

## Evidence requirements

DAG, estimand (ATE/ATT/CATE), adjustment set justification, overlap/balance diagnostics, sensitivity bound beside the headline estimate, negative controls where possible.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
