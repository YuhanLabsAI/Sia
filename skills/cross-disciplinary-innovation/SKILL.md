---
name: cross-disciplinary-innovation
description: Map mechanisms from one field onto another with validity checks.
---

# Cross-Disciplinary Innovation

Borrow mechanisms across fields without borrowing only metaphors.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a mechanism from another field might transfer and the analogy must be mapped variable-by-variable with validity checks.

## When not to use

only a metaphor is on offer with no mechanism mapping — label it inspiration, not a solution.

## Assumptions

Structural similarity (equations, feedback, constraints) is what transfers; surface vocabulary similarity does not.

## Method (adapt freely)

1. State the target problem in mechanism terms, not domain jargon.
2. Search distant fields for the same mechanism/structure.
3. Map variables explicitly; list where the analogy breaks.
4. Check scale/regime validity (dimensionless numbers, timescales).
5. Prototype the transferred mechanism at small scale.
6. Credit source field and prior art accurately.

## Instruments (Sia tools)

- `sia.cross_domain.map`
- `sia.knowledge.query`
- `sia.knowledge.add_node`
- `sia.knowledge.add_edge`
- `sia.symbolic.dimensional_check`
- `sia.technology.compare`
- `sia.innovation.score`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Describe both domains as concepts with mechanism keywords; then build the explicit variable mapping and scale/regime comparison yourself.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.cross_domain.map", {"domain_a": [{"concept": "negative feedback with delay", "keywords": ["feedback", "delay", "stability"]}], "domain_b": [{"concept": "inventory control", "keywords": ["feedback", "delay", "stock"]}]})
print(result)
```

## Result interpretation

Keyword-overlap scores nominate candidates only. Transfer validity is argued via dimensionless numbers, timescales and boundary conditions.

## Verification

- [ ] Variable-by-variable mapping table exists.
- [ ] Breakdown points of the analogy listed.
- [ ] Prior art in both fields searched.
- [ ] Transferred mechanism predicts something checkable in the target domain and is tested.

## Failure modes and failure handling

- Metaphor transfer with no mechanism mapping.
- Scale effects that kill the borrowed mechanism.
- Reinventing known solutions under new names.

Recovery: If scale effects kill the mechanism, record the boundary where it breaks — that is a result, not a failure to hide.

## Limitations

Mapping tools cannot judge physical/social validity of an analogy; source-field prior art is easily missed.

## Evidence requirements

Mapping table, breakdown points of the analogy, prior-art search in both fields, small-scale prototype result.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
