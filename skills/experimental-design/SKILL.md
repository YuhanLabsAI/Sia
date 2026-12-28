---
name: experimental-design
description: Factorial, randomized, and sequential designs with controls and blinding where apt.
---

# Experimental Design

Design experiments whose comparisons isolate the variable you care about.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

comparisons must isolate a causal variable: factorial/LHS layouts, randomisation, blocking, confounding checks.

## When not to use

the system cannot be manipulated — use causal-inference designs and say so.

## Assumptions

Units are assignable and interference/spillover between units is absent or modelled; factors can be set independently at chosen levels.

## Method (adapt freely)

1. Define units, treatments, controls, and the estimand.
2. Randomize allocation; block on known nuisance variables.
3. Use factorial designs to estimate interactions instead of one-factor-at-a-time.
4. Predefine exclusion, stopping, and analysis rules.
5. Plan blinding/measurement independence where feasible.
6. Pilot to estimate variance, then finalize sample size.

## Instruments (Sia tools)

- `sia.experiment.factorial`
- `sia.experiment.latin_hypercube`
- `sia.experiment.randomization`
- `sia.experiment.blocking`
- `sia.experiment.confounding`
- `sia.experiment.preregistration`
- `sia.experiment.validity_checklist`
- `sia.stats.power_analysis`
- `sia.stats.sample_size`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Declare factors/levels, arms and allocation ratios, strata/blocking covariate, and a seed; size the design from power analysis before generating assignments.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.stats.sample_size", {"effect_size": 0.5, "power": 0.8}))
print(lab.invoke("sia.experiment.randomization", {"n_units": 12, "arms": ["control", "treatment"], "seed": 42}))
```

## Result interpretation

Randomisation justifies causal reading of the contrast only for the randomised factor and population actually sampled. Blocking gains precision only if the block variable predicts outcome.

## Verification

- [ ] Randomization seed and allocation stored.
- [ ] Design matrix is full-rank for the claimed estimands.
- [ ] Control/comparison groups defined before execution.
- [ ] Check balance on pre-treatment covariates and confirm run count equals the factorial/LHS specification.

## Failure modes and failure handling

- Confounding treatment with time, batch, or operator.
- One-factor-at-a-time designs that miss interactions.
- Exclusions decided after seeing outcomes.

Recovery: If allocation is compromised (broken blinding, swapped units), preserve the original assignment, analyse intention-to-treat, and disclose.

## Limitations

Design tools generate layouts/allocations; they cannot detect unmeasured procedural confounding, non-compliance or measurement bias in execution.

## Evidence requirements

Design table, randomisation seed and allocation list, power inputs, validity checklist, preregistration before data collection.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
