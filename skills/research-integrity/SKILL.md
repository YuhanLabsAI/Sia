---
name: research-integrity
description: Authorship, data stewardship, conflicts, and honest reporting norms.
---

# Research Integrity

Keep the research record trustworthy: provenance, disclosure, no fabrication paths.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

authorship, data stewardship, conflicts, provenance and honest reporting norms must be enforced on a project.

## When not to use

policing others' work punitively — integrity tooling supports correction, not accusation without evidence.

## Assumptions

Honest error, sloppiness and misconduct are different findings requiring different evidence and responses.

## Method (adapt freely)

1. Declare conflicts and funding beside results.
2. Preserve raw data immutably; transformations are code, not edits.
3. Attribute contributions accurately; no honorary/ghost authorship.
4. Report all outcomes measured, including nulls.
5. Disclose AI/tool assistance per venue policy.
6. Correct the record promptly when errors surface.

## Instruments (Sia tools)

- `sia.integrity.check`
- `sia.artifact.hash`
- `sia.artifact.verify`
- `sia.evidence.claim_report`
- `sia.security.secret_scan`
- `sia.security.artifact_integrity`
- `sia.retrieval.retraction_check`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Hash artefacts at creation, scan for secrets before sharing, check citations/claims structurally, record conflicts and contributions as you go.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.artifact.hash", {"content": "raw data bytes or text to fingerprint"})
print(result)
```

## Result interpretation

A clean structural check does not certify integrity; a flag is a prompt to investigate, not a verdict.

## Verification

- [ ] Raw data hash preserved; cleaning is scripted.
- [ ] All measured outcomes listed.
- [ ] Disclosures present and current.
- [ ] Shared artefacts verify against hashes; no secrets in exported bundles.

## Failure modes and failure handling

- Selective outcome reporting.
- Raw data overwritten by cleaned versions.
- Undisclosed conflicts shaping design choices.

Recovery: On discovering an error in published work, correct transparently with versioned notice; preserve the original record.

## Limitations

Tools detect patterns (unresolved citations, hash mismatch, secret-like strings); intent and authorship disputes need human process.

## Evidence requirements

Contribution/conflict records, artefact hashes, data/code availability statement, correction log.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
