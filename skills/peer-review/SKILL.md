---
name: peer-review
description: Structured critical review: validity, methods, statistics, reproducibility, ethics.
---

# Peer Review

Review work to find what would change the conclusion, constructively and specifically.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a manuscript needs structured critical review: validity, methods, statistics, reproducibility, ethics.

## When not to use

issuing an editorial decision or impersonating journal peer review — rule-based checks are not expert review.

## Assumptions

Review separates fatal flaws, major concerns and minor issues, each tied to a specific location and a fixable request.

## Method (adapt freely)

1. Summarize the claim and evidence in your own words first.
2. Check design validity: controls, confounding, measurement.
3. Audit statistics: test choice, multiplicity, effect sizes.
4. Attempt reproduction of headline numbers where artifacts allow.
5. Separate fatal flaws, major concerns, and minor issues.
6. Suggest the smallest revision that would resolve each concern.

## Instruments (Sia tools)

- `sia.peer_review.checklist`
- `sia.review.methodological`
- `sia.review.statistical`
- `sia.review.experimental_validity`
- `sia.review.reproducibility`
- `sia.review.limitation_assessment`
- `sia.review.reporting_guideline`
- `sia.review.report`
- `sia.integrity.check`
- `sia.reproducibility.manifest`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Supply manuscript structure (title, sections, references, claims, metadata such as n and preregistration) so checks can run; then do the expert reading yourself.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.review.report", {"title": "Study", "sections": [{"name": "methods", "text": "word " * 60}], "references": []}))
```

## Result interpretation

Checklist pass rates measure reporting completeness against rules, not correctness, novelty or importance. Unassessed criteria are unknowns, not passes.

## Verification

- [ ] Every criticism points to a location and consequence.
- [ ] Fatal vs minor separated.
- [ ] Reproduction attempt outcome stated.
- [ ] Every criticism is specific enough that an author could act on it or rebut it with evidence.

## Failure modes and failure handling

- Reviewing style while missing a fatal design flaw.
- Demanding extra experiments with no decision value.
- Unverifiable praise/criticism without locations.

Recovery: If authors rebut with new evidence, re-run affected checks and update the report version; keep the original review.

## Limitations

Deterministic checks cannot judge reasoning, field standards or whether analyses are appropriate beyond encoded rules.

## Evidence requirements

Review report with per-check evidence, severity, location, and requested change; conflicts of interest declared.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
