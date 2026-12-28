---
name: scientific-writing
description: Structure papers/reports so claims, methods, and limits are auditable.
---

# Scientific Writing

Write so a skeptical reader can audit every claim back to evidence.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a paper/report must be structured so claims, methods and limits are auditable by a sceptical reader.

## When not to use

generating plausible text ahead of results — write methods/results from records, never invent numbers to fill sections.

## Assumptions

Structure serves auditability: every claim points to evidence, every method detail needed for reproduction is present.

## Method (adapt freely)

1. Outline claims first; each maps to evidence or is cut.
2. Methods written for reproduction: versions, seeds, parameters.
3. Results separated from interpretation.
4. Limitations specific and consequential, not boilerplate.
5. Abstract numbers match body numbers exactly.
6. Citations verified (see evidence-verification) before submission.

## Instruments (Sia tools)

- `sia.writing.structure_check`
- `sia.publishing.manuscript_scaffold`
- `sia.publishing.consistency_check`
- `sia.publishing.claim_evidence_audit`
- `sia.publishing.citation_audit`
- `sia.integrity.check`
- `sia.evidence.claim_report`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Scaffold sections, then audit claim-evidence linkage and citation resolution before polishing prose; keep numbers sourced from result artefacts.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.publishing.manuscript_scaffold", {"title": "Example study", "authors": ["A. Researcher"]}))
print(lab.invoke("sia.publishing.claim_evidence_audit", {"claims": [{"id": "c1", "text": "M improves accuracy", "evidence_ids": []}]}))
```

## Result interpretation

Structure/consistency checks catch missing sections and unresolved keys; they cannot judge argument quality or whether citations support sentences.

## Verification

- [ ] Claim-evidence map complete.
- [ ] Abstract/body numeric consistency checked.
- [ ] Reproduction manifest referenced.
- [ ] A reader can trace each headline number to a table/artefact and each citation to a verified source.

## Failure modes and failure handling

- Abstract overclaiming beyond results.
- Methods too vague to reproduce.
- Limitations section that limits nothing.

Recovery: On audit issues, fix linkage/claims first; do not bury unsupported claims in hedged language.

## Limitations

No tool here writes the science for you; fluent text with unlinked claims fails this skill regardless of style.

## Evidence requirements

Claim-evidence audit clean or issues disclosed, citation audit, limitations section, reproducibility appendix material.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
