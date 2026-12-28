---
name: hypothesis-testing
description: Pre-registered hypotheses, power, test choice, and honest error interpretation.
---

# Hypothesis Testing

Test a hypothesis so the result means what you claim it means.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a pre-registered hypothesis needs power/sample-size sizing, test choice and honest error interpretation.

## When not to use

exploring data for patterns — label it exploratory and do not borrow confirmatory language or alpha.

## Assumptions

Effect size used for sizing is a smallest effect of interest or defensible prior estimate, not a hoped-for result; alpha and sidedness are fixed in advance.

## Method (adapt freely)

1. State H0/H1, direction, alpha, and the primary outcome before seeing data.
2. Compute required sample size from a smallest effect of interest, not hope.
3. Choose the test from data type and design; check its assumptions on residuals.
4. Report effect size with confidence interval beside any p-value.
5. Correct for multiplicity actually performed, including informal peeking.
6. Interpret non-significance with power/equivalence bounds, not as proof of no effect.

## Instruments (Sia tools)

- `sia.stats.power_analysis`
- `sia.stats.sample_size`
- `sia.experiment.replication_power`
- `sia.stats.t_test`
- `sia.stats.effect_sizes`
- `sia.stats.permutation_test`
- `sia.stats.multiple_comparison`
- `sia.experiment.preregistration`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Give `effect_size` (Cohen's d) or mean difference + SD, design (one/two-sample/paired), alpha and target power; record attrition inflation separately.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.stats.sample_size", {"effect_size": 0.5, "power": 0.8, "alpha": 0.05}))
print(lab.invoke("sia.stats.power_analysis", {"effect_size": 0.5, "n_per_group": 64, "alpha": 0.05}))
```

## Result interpretation

Power is a pre-data property of the design. A non-significant result from an underpowered test is uninformative, not evidence of no effect; report effect + CI always.

## Verification

- [ ] Hypothesis and analysis plan timestamped before data inspection.
- [ ] Assumption checks reported with the test.
- [ ] Effect size and interval accompany every p-value.
- [ ] Recompute achieved power at the realised n; confirm reported p matches the declared sidedness and correction.

## Failure modes and failure handling

- HARKing: hypothesizing after results are known.
- p-hacking through optional stopping or outcome switching.
- Interpreting p>0.05 as 'no effect' from an underpowered test.

Recovery: If assumptions fail (non-normality, dependence), switch to the pre-declared robust/permutation route and disclose the switch; never test-shop for significance.

## Limitations

Power tools assume the named test's model (e.g. normal outcome, equal variance for Student t). Post-hoc 'observed power' is not provided and must not be improvised.

## Evidence requirements

Preregistration record, sizing inputs and rationale, test + assumptions checks, effect size with CI, multiplicity control across the family of tests.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
