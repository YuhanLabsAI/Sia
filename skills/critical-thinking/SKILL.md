---
name: critical-thinking
description: Adversarial review of arguments: premises, inference, evidence quality, incentives.
---

# Critical Thinking

Stress-test an argument before relying on it, including your own.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

an argument (including your own draft) must be stress-tested: premises, inference, evidence quality, incentives.

## When not to use

the dispute is purely empirical and a cheap experiment settles it — run the experiment.

## Assumptions

Charitable reconstruction first: criticising a weak reading wastes the review and misleads the decision.

## Method (adapt freely)

1. Reconstruct the argument charitably: premises, inference, conclusion.
2. Check each premise's source and independence.
3. Hunt for hidden premises and equivocation on key terms.
4. Ask who benefits if the claim is believed, without treating that as refutation.
5. Construct the strongest counterargument (steelman the other side).
6. Grade the conclusion by the weakest load-bearing premise.

## Instruments (Sia tools)

- `sia.evidence.claim_report`
- `sia.contradiction.scan`
- `sia.formal.proof_check`
- `sia.integrity.check`
- `sia.evidence.graph_audit`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Encode premises/conclusion for proof checking only where the logic is genuinely propositional; register empirical premises as claims with sources.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.formal.proof_check", {"premises": ["a or b", "not a"], "conclusion": "b"})
print(result)
```

## Result interpretation

Formal validity says nothing about premise truth. Incentive analysis flags where to verify harder; it never refutes by itself.

## Verification

- [ ] Counterargument is stated in its strongest form.
- [ ] Each premise has a source or is flagged as assumed.
- [ ] Conclusion strength matches premise strength.
- [ ] A reader who disagrees could recognise their position in your reconstruction.

## Failure modes and failure handling

- Strawmanning instead of steelmanning.
- Genetic fallacy: dismissing by origin rather than evidence.
- Treating absence of evidence as evidence of absence without a power argument.

Recovery: If the steelman survives, update the conclusion strength instead of searching for a weaker opponent.

## Limitations

Propositional checking cannot capture quantified, probabilistic or causal inference; fallacy labels are not arguments.

## Evidence requirements

Strongest counterargument, per-premise source or 'assumed' flag, and conclusion strength matched to weakest load-bearing premise.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
