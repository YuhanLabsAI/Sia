---
name: scientific-publishing
description: Prepare auditable manuscripts: scaffold, bibliography/BibTeX, citation and claim-evidence audits, consistency checks, tables/figures, reproducibility appendix, export (Markdown/HTML/LaTeX/PDF).
---

# Scientific Publishing

Prepare auditable manuscripts: scaffold, bibliography/BibTeX, citation and claim-evidence audits, consistency checks, tables/figures, reproducibility appendix, export (Markdown/HTML/LaTeX/PDF).

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

results must become a manuscript/report whose citations resolve, claims link to evidence, and exports are reproducible.

## When not to use

drafting speculative text before results exist, or submitting anywhere without human author review and venue rules check.

## Assumptions

The manuscript is a view over workspace evidence; numbers/citations are pulled from records, not retyped from memory.

## Method (adapt freely)

1. Scaffold the manuscript from the workspace structure.
2. Manage bibliography as data; generate BibTeX, never hand-type entries from memory.
3. Audit citations, claim-evidence links and internal consistency; fix at source.
4. Render tables/figures from result artefacts.
5. Add reproducibility appendix, export, hash the artefacts.

## Instruments (Sia tools)

- `sia.publishing.manuscript_scaffold`
- `sia.publishing.bibliography_manage`
- `sia.publishing.bibtex_generate`
- `sia.publishing.bibtex_parse`
- `sia.publishing.citation_audit`
- `sia.publishing.claim_evidence_audit`
- `sia.publishing.consistency_check`
- `sia.publishing.table_render`
- `sia.publishing.figure_embed`
- `sia.publishing.reproducibility_appendix`
- `sia.publishing.export_markdown`
- `sia.publishing.export_html`
- `sia.publishing.export_latex`
- `sia.publishing.export_pdf`
- `sia.documentation.generate`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Build the manuscript object (title, authors, sections with citation keys, references, claims with evidence IDs, tables/figures); run citation + claim-evidence + consistency audits before any export.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.publishing.manuscript_scaffold", {"title": "Example study", "authors": ["A. Researcher"]}))
print(lab.invoke("sia.publishing.claim_evidence_audit", {"claims": [{"id": "c1", "text": "M improves accuracy", "evidence_ids": []}]}))
```

## Result interpretation

Audit-clean means keys resolve and claims link; it does not mean citations support sentences or claims are true — that reading remains yours. PDF export depends on the local toolchain and reports failure honestly.

## Verification

- [ ] Citation and claim-evidence audits clean or issues disclosed.
- [ ] Reproducibility appendix complete (data, code, seeds, environment).
- [ ] Export artefacts hashed and re-openable.
- [ ] Exported document re-parses (BibTeX round-trip), every cited key resolves, every headline claim links to evidence.

## Failure modes and failure handling

- Numbers retyped into prose drifting from result tables.
- Citation keys resolving to the wrong paper.
- Exports edited by hand so audits no longer describe the document.

Recovery: On unresolved citations or orphan references, fix the bibliography/keys at source and re-audit; never hand-edit exported files to hide audit failures.

## Limitations

No venue-specific compliance (page limits, templates, ethics forms) is guaranteed; BibTeX handling is structural, not a full bibliography manager.

## Evidence requirements

Audit reports, bibliography source, reproducibility appendix (data/code/seeds/environment), exported artefacts with hashes.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
