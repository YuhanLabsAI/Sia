---
name: scientific-review
description: Rule-based structured review of manuscripts/studies across methodology, statistics, experimental validity, reproducibility, limitations and reporting guidelines — explicitly not expert peer review.
---

# Scientific Review

Rule-based structured review of manuscripts/studies across methodology, statistics, experimental validity, reproducibility, limitations and reporting guidelines — explicitly not expert peer review.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a manuscript/study needs a systematic completeness-and-validity sweep before expert reading, or a revision must be diffed against reviewer requests.

## When not to use

replacing expert peer review, editorial decisions, or field-specific judgment — these checks are deterministic rules.

## Assumptions

Reporting completeness is a precondition for judging validity: unreported n, controls or preregistration block assessment.

## Method (adapt freely)

1. Run methodological/statistical/validity/reproducibility category checks.
2. Read the manuscript expertly, using flags as triage, not verdicts.
3. Assess limitations and reporting-guideline completeness.
4. Write the report separating fatal/major/minor with locations.
5. For revisions: response scaffold + diff against each point.

## Instruments (Sia tools)

- `sia.review.methodological`
- `sia.review.statistical`
- `sia.review.experimental_validity`
- `sia.review.reproducibility`
- `sia.review.limitation_assessment`
- `sia.review.reporting_guideline`
- `sia.review.report`
- `sia.review.response_scaffold`
- `sia.review.revision_diff`
- `sia.peer_review.checklist`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Supply manuscript sections, references, claims and study metadata (n, design, preregistration); run category checks, then the full report; use response scaffold + revision diff for rebuttals.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.review.methodological", {"title": "Study", "sections": [{"name": "methods", "text": "We did things."}], "references": []}))
print(lab.invoke("sia.review.report", {"title": "Study", "sections": [{"name": "methods", "text": "word " * 60}], "references": []}))
```

## Result interpretation

Passed checks mean the encoded rule was satisfied (e.g. methods section length), not that methods are sound. Severity (major/minor) triages your expert reading.

## Verification

- [ ] Report states it is rule-based, not expert peer review.
- [ ] Each major issue has location, evidence and requested change.
- [ ] Revision diff accounts for every reviewer point.
- [ ] Every major flag is either fixed in revision (diff shows it) or rebutted with evidence in the response scaffold.

## Failure modes and failure handling

- Treating rule-pass rate as a quality score.
- Flagging missing reporting as proven misconduct.
- Reviewing conclusions without checking methods/statistics sections.

Recovery: If a check fails because reporting is missing, request the information rather than assuming the work was not done — and vice versa.

## Limitations

Cannot judge novelty, correctness of reasoning, appropriateness of analysis beyond encoded rules, or field standards; issues no editorial decision.

## Evidence requirements

Review report with per-check evidence/severity, response scaffold mapping each point to a change, revision diff.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
