---
name: scientific-reasoning
description: Disciplined inference: distinguish observation, inference, assumption, and speculation.
---

# Scientific Reasoning

Keep every conclusion labeled by the strength and type of its support.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

observations, inferences, assumptions and speculation in an argument must be separated and labelled before deciding.

## When not to use

a purely computational answer with an exact checker exists — compute it instead of reasoning about it.

## Assumptions

Every load-bearing statement can be classified; unclassifiable statements are usually two claims fused together.

## Method (adapt freely)

1. Separate observations from interpretations in writing.
2. Name assumptions and what breaks if each is false.
3. Consider base rates before updating on striking evidence.
4. Prefer explanations that make risky, checkable predictions.
5. Quantify uncertainty; avoid unsupported numeric confidence scores.
6. State what evidence would reverse the conclusion.

## Instruments (Sia tools)

- `sia.evidence.claim_report`
- `sia.evidence.claim_version`
- `sia.fact.add_claim`
- `sia.hypothesis.register`
- `sia.uncertainty.monte_carlo`
- `sia.formal.proof_check`
- `sia.contradiction.scan`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Register claims one per record with classification, source IDs and evidence IDs; version a claim when its wording/strength changes instead of editing history.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
lab.invoke("sia.fact.add_claim", {"id": "claim-1", "text": "Method M improves accuracy", "classification": "hypothesis"})
result = lab.invoke("sia.evidence.claim_report", {"claim_id": "claim-1"})
print(result)
```

## Result interpretation

An 'unsupported' flag means no linked evidence, not 'false'. Support counts do not measure evidence quality.

## Verification

- [ ] Claims carry status labels (verified/reported/assumed/hypothesis/inference).
- [ ] Each conclusion names its reversing evidence.
- [ ] Assumptions are listed, not buried in prose.
- [ ] Each conclusion traces to premises whose classifications are at least as strong as the conclusion's wording.

## Failure modes and failure handling

- Affirming the consequent: prediction held, therefore theory proven.
- Base-rate neglect in diagnostic-style reasoning.
- Confidence theater: precise-looking numbers with no calibration.

Recovery: When a contradiction surfaces, localise it to the exact pair of claims/premises; do not average contradictory sources into a mushy middle.

## Limitations

Claim bookkeeping cannot judge whether linked evidence actually entails the claim — that reading is yours.

## Evidence requirements

Claim register with classifications, evidence links, contradiction scan results, and explicit assumption list.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
