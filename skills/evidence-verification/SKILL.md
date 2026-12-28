---
name: evidence-verification
description: Verify citations, claims, and numbers against primary sources; detect retractions.
---

# Evidence Verification

Check that cited evidence exists, says what is claimed, and still stands.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

citations, claims and numbers must be checked against primary sources, including retraction/correction status.

## When not to use

summarising a field broadly (deep-research) — verification is per-claim and passage-level.

## Assumptions

A citation is a claim that a specific source supports a specific statement at a specific location.

## Method (adapt freely)

1. Resolve every DOI/identifier; flag unresolvable citations.
2. Compare claim wording against the source passage, not the abstract alone.
3. Check retraction/correction status where registries allow.
4. Verify numbers, units, and populations match the source.
5. Distinguish primary evidence from secondary reporting.
6. Record verification status per claim in the evidence store.

## Instruments (Sia tools)

- `sia.integrity.check`
- `sia.evidence.claim_report`
- `sia.evidence.citation_validate`
- `sia.fact.verify_doi`
- `sia.retrieval.retraction_check`
- `sia.discovery.search_openalex`
- `sia.discovery.search_crossref`
- `sia.discovery.search_arxiv`
- `sia.discovery.search_semantic_scholar`
- `sia.contradiction.scan`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Supply references with DOI/identifier, year and the exact claim text; resolve identifiers and compare numbers/units/populations against the source passage, not the abstract alone.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.integrity.check", {"references": [{"title": "Example paper", "doi": "10.1136/bmj.n71", "year": 2021}], "claims": [{"text": "Claim text", "evidence_ids": ["ev1"]}]})
print(result)
```

## Result interpretation

'Clean' from structural checks means no detected mismatch, not that the science is correct. Unresolvable or mutated DOIs downgrade the claim until fixed.

## Verification

- [ ] 100% of load-bearing citations resolved and passage-checked.
- [ ] Retraction check date recorded.
- [ ] Mismatches corrected or claim downgraded.
- [ ] 100% of load-bearing citations resolved and passage-checked; spot-check by a second route (publisher page vs index).

## Failure modes and failure handling

- Fabricated or mutated DOIs that resolve to unrelated papers.
- Abstract-only verification of a strong claim.
- Citing retracted work unknowingly.

Recovery: On mismatch, correct the claim to what the source supports or remove it; never swap in a different citation that merely sounds similar.

## Limitations

Retraction registries lag and coverage varies; tools cannot judge whether a passage truly entails a paraphrase — read it.

## Evidence requirements

Per-claim verification status, source ID + location, retraction-check date, corrections made or claim downgraded.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
