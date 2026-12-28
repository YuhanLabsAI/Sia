---
name: evaluator-design
description: Design, register and validate evaluators that cannot be gamed silently: metric choice, direction, determinism replay, adversarial cases, baseline comparison, sealed final evaluation.
---

# Evaluator Design

Design, register and validate evaluators that cannot be gamed silently: metric choice, direction, determinism replay, adversarial cases, baseline comparison, sealed final evaluation.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

candidates will be compared/optimised against a score and that score must mean something under adversarial pressure.

## When not to use

a one-off descriptive statistic with no selection pressure on it.

## Assumptions

Any metric under optimisation pressure will be gamed (Goodhart); evaluator design is adversarial design.

## Method (adapt freely)

1. Define the construct, then pick the metric that least distorts it; state direction.
2. Register the evaluator so its hash pins the definition.
3. Validate determinism and adversarial cases (empty, constant, leaked-label predictions).
4. Score strong baselines through the same evaluator.
5. Seal the final split; evaluate once, with access recorded.

## Instruments (Sia tools)

- `sia.evaluator.register`
- `sia.evaluator.validate`
- `sia.evaluator.evaluate`
- `sia.evaluator.baseline_compare`
- `sia.sealed.seal`
- `sia.sealed.split_register`
- `sia.sealed.verify`
- `sia.sealed.final_evaluate`
- `sia.sealed.access_record`
- `sia.sealed.uncertainty`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Register evaluator with metric from the supported set, direction higher|lower, description; validate with a sample (predictions+targets) plus deliberately invalid adversarial cases; seal evaluator+dataset records before final evaluation.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
ev = {"id": "ev1", "metric": "accuracy", "direction": "higher", "description": "held-out accuracy"}
print(lab.invoke("sia.evaluator.validate", {"evaluator": ev, "sample": {"predictions": [1, 0, 1], "targets": [1, 0, 0]}}))
print(lab.invoke("sia.evaluator.baseline_compare", {"evaluator": ev, "predictions": [1, 0, 1], "targets": [1, 0, 1], "baseline_predictions": [1, 0, 0]}))
```

## Result interpretation

Determinism replay proves repeatability, not validity. Baseline difference needs uncertainty (sealed uncertainty / paired comparison), not just a point gap.

## Verification

- [ ] Adversarial cases rejected or scored poorly as designed.
- [ ] Baseline comparison paired on identical targets.
- [ ] Final evaluation access log shows a single, post-seal run.
- [ ] Invalid inputs are rejected, identical inputs give identical scores, mutated evaluator/dataset fails seal verification.

## Failure modes and failure handling

- Metric chosen because it flatters the candidate.
- Test set reused for selection until it is training data.
- Direction/sign errors that reward worse performance.

Recovery: If an adversarial case scores well, the evaluator is wrong: fix and re-register as a new version, invalidate comparisons made under the old one.

## Limitations

Supported metrics are a fixed set; custom scoring logic is not executed by these tools. Sealing detects tampering, it cannot prevent reading data you already hold.

## Evidence requirements

Evaluator content hash, validation checks incl. adversarial rejections, baseline record, seal manifest, access log for final evaluation.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
