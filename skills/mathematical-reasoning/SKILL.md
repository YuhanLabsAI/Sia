---
name: mathematical-reasoning
description: Derivation, symbolic manipulation, and verification against independent checks.
---

# Mathematical Reasoning

Derive results symbolically and verify them numerically and at boundary cases.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a derivation, symbolic manipulation or numeric result needs independent verification, units and domain checks.

## When not to use

the statement needs a formal proof term rather than computation (use formal-verification).

## Assumptions

Expressions are parsed in the tool's syntax; symbol domains (real/complex, sign) materially change simplifications and roots.

## Method (adapt freely)

1. Define symbols, domains, and units before manipulating.
2. Derive stepwise; keep assumptions attached to each transformation.
3. Check dimensions/units at every stage.
4. Verify symbolically (simplify difference to zero) and numerically at random points.
5. Probe boundary and degenerate cases (zero, infinity, singular matrices).
6. Distinguish exact symbolic results from numerical approximations in the report.

## Instruments (Sia tools)

- `sia.symbolic.compute`
- `sia.symbolic.dimensional_check`
- `sia.numeric.root_find`
- `sia.numeric.integrate`
- `sia.numeric.derivative`
- `sia.numeric.linear_solve`
- `sia.formal.sympy_exact_ext`
- `sia.code.evaluate`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

State variables, domains and units explicitly; prefer exact symbolic forms, then evaluate numerically at test points including boundaries and singular cases.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.symbolic.compute", {"operation": "expand", "expression": "(x+1)**2"})  # requires optional SymPy; exact result, never a numeric substitute
print(result)
```

## Result interpretation

A simplified form is equivalent only on the stated domain. Numeric agreement at sampled points supports, never proves, an identity.

## Verification

- [ ] Identity verified by an independent method (numeric sampling or alternative derivation).
- [ ] Domain restrictions stated explicitly.
- [ ] Tolerances reported for every numerical claim.
- [ ] Substitute the result back into the original equation; test limiting cases with known answers.

## Failure modes and failure handling

- Dividing by an expression that can be zero without noting the case.
- Branch-cut errors with roots/logarithms.
- Reporting a float as an exact result.

Recovery: If symbolic and numeric routes disagree, bisect the derivation to the first differing step; check branch cuts and division by possibly-zero terms.

## Limitations

Symbolic backends can return unevaluated or branch-dependent results; dimensional consistency is necessary, not sufficient.

## Evidence requirements

Derivation steps, domain restrictions, dimensional check, and at least one independent numeric/symbolic cross-check with tolerance.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
