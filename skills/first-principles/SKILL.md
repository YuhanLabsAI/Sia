---
name: first-principles
description: Decompose a problem to conserved quantities, constraints, and mechanisms, then rebuild.
---

# First Principles Thinking

Rebuild a solution from fundamentals when analogy and convention mislead.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

an analogy-driven or vendor-claimed number must be rebuilt from conserved quantities, constraints and mechanisms.

## When not to use

reliable empirical data already answers the question — measure rather than re-derive.

## Assumptions

The decomposition enumerates the governing constraints; a missing constraint (not arithmetic) is the usual failure.

## Method (adapt freely)

1. Strip the problem to quantities, conservation laws, and hard constraints.
2. Identify which 'requirements' are physics and which are mere convention.
3. Estimate orders of magnitude before detailed modeling.
4. Rebuild upward, checking each layer against the constraints.
5. Compare the rebuilt answer with the conventional one; explain any gap.
6. Record where first-principles reasoning stops and empirical data must take over.

## Instruments (Sia tools)

- `sia.first_principles.decompose`
- `sia.symbolic.dimensional_check`
- `sia.code.evaluate`
- `sia.uncertainty.monte_carlo`
- `sia.sensitivity.one_at_a_time`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

List components with known/assumed/unknown quantities and units; propagate ranges, not point guesses, through the estimate.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.first_principles.decompose", {"question": "minimum energy to desalinate 1 m3 seawater", "components": [{"name": "thermodynamics", "known": ["osmotic pressure"], "assumed": ["ideal membrane"], "unknown": ["fouling rate"]}]})
print(result)
```

## Result interpretation

The output is an order-of-magnitude bound with an assumption load, not a prediction. Sensitivity ranking shows which unknown to measure first.

## Verification

- [ ] Every constraint is labeled physical, economic, regulatory, or conventional.
- [ ] Order-of-magnitude estimate precedes the detailed model.
- [ ] Empirical inputs are sourced, not derived by wish.
- [ ] Compare against at least one known reference case the same decomposition should reproduce.

## Failure modes and failure handling

- Decomposing to slogans instead of measurable quantities.
- Ignoring empirical constants that cannot be derived.
- False confidence: clean derivation, wrong boundary conditions.

Recovery: If the bound contradicts a trusted measurement, find the missing mechanism/constraint — do not tune assumptions to force agreement.

## Limitations

Idealised bounds can be far from achievable performance; decomposition structure is yours, the tool only checks completeness bookkeeping.

## Evidence requirements

Component table, assumption list with justification, dimensional checks, uncertainty range and dominant sensitivity.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
