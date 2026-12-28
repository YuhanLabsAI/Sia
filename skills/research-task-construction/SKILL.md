---
name: research-task-construction
description: Turn a research objective into an immutable, hashed task contract: question, hypotheses, datasets, protocol, protected artifacts, metrics, rubric, baselines, budget, acceptance criteria.
---

# Research Task Construction

Turn a research objective into an immutable, hashed task contract: question, hypotheses, datasets, protocol, protected artifacts, metrics, rubric, baselines, budget, acceptance criteria.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

work will be judged later (by you, another agent, or a benchmark) and the success criteria must be fixed before results exist.

## When not to use

open exploration where fixing criteria now would strangle discovery — explore first, contract before confirmatory evaluation.

## Assumptions

A task contract is only as honest as its protected artifacts and baselines; editable-vs-protected boundaries are enforceable in your workflow, not just declared.

## Method (adapt freely)

1. State the question so it can be answered wrong; name competing hypotheses.
2. Fix datasets, splits and protected artifacts before any model sees test data.
3. Choose metrics + direction and a rubric whose criteria are independently checkable.
4. Register strong baselines with scores from the same evaluator.
5. Set compute budget, seeds, environment and acceptance criteria; validate, then register.

## Instruments (Sia tools)

- `sia.task.register`
- `sia.task.validate`
- `sia.task.rubric_score`
- `sia.evaluator.register`
- `sia.sealed.seal`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Supply all required fields: objective, question, hypotheses, constraints, datasets (with hashes), protocol as text, editable/protected artifacts, metrics with direction, rubric, baselines, compute budget, reproducibility (seeds/environment), acceptance criteria, ethics. Validate first; register only when valid.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
task = {"id": "t1", "title": "M vs B", "question": "Does M beat B on held-out data?",
        "objective": "compare M vs B", "hypotheses": ["M accuracy exceeds B by >= 0.03"],
        "constraints": ["cpu only"], "datasets": [{"id": "ds1", "hash": "abc"}],
        "protocol": "Train on train split; evaluate once on sealed test split.",
        "editable_artifacts": ["model.py"], "protected_artifacts": ["evaluator.json", "test.json"],
        "metrics": [{"name": "accuracy", "direction": "higher"}],
        "rubric": [{"criterion": "accuracy", "weight": 1.0}],
        "baselines": [{"name": "B", "score": 0.80}], "compute_budget": {"cpu_hours": 2},
        "reproducibility": {"seeds": [42], "environment": "python 3.12"},
        "acceptance_criteria": ["accuracy difference >= 0.03 with CI excluding 0"],
        "ethics": "public data only; no personal data"}
print(lab.invoke("sia.task.validate", {"task": task}))
print(lab.invoke("sia.task.register", {"task": task}))
```

## Result interpretation

Validation checks completeness/structure and hashes the contract; it cannot judge whether criteria are scientifically meaningful or baselines are strong. Warnings (missing seeds/environment) are real reproducibility gaps.

## Verification

- [ ] Task validates with no unresolved warnings.
- [ ] Hash recorded before confirmatory runs.
- [ ] Rubric scoring requires evidence per criterion.
- [ ] Re-validate the registered task and confirm hash stability; rubric scores each cite evidence, not impressions.

## Failure modes and failure handling

- Acceptance criteria written after seeing results.
- Weak/strawman baselines that make any candidate 'win'.
- Protected artifacts that are in practice editable.

Recovery: If criteria prove wrong mid-work, register a new task version with reasons; never edit the original contract to match obtained results.

## Limitations

Hashing makes later tampering detectable; it cannot stop an agent that holds the data from peeking — combine with sealed evaluation and access discipline.

## Evidence requirements

Task hash, validation report with warnings addressed, baseline scores from the registered evaluator, rubric scoring with per-criterion evidence.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
