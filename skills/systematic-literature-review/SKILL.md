---
name: systematic-literature-review
description: PRISMA-style reproducible review: protocol, screening, extraction, synthesis.
---

# Systematic Literature Review

Produce a reproducible review whose selection process another researcher can audit.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a review must be reproducible: protocol, screening, extraction and PRISMA-style flow counts another researcher could repeat.

## When not to use

a quick orientation scan suffices (use deep-research) — do not label a convenience search systematic.

## Assumptions

Eligibility criteria are fixed before screening; deviations are logged as protocol amendments with dates and reasons.

## Method (adapt freely)

1. Write the protocol first: question (PICO/PECO where apt), databases, queries, criteria.
2. Run and log every query with date and hit count.
3. Deduplicate, then screen titles/abstracts, then full texts, recording exclusion reasons.
4. Extract data into a predefined form; double-check numeric extractions.
5. Assess risk of bias per study with a named instrument.
6. Report a PRISMA flow with counts that reconcile at every stage.

## Instruments (Sia tools)

- `sia.discovery.search_openalex`
- `sia.discovery.search_crossref`
- `sia.discovery.search_arxiv`
- `sia.discovery.search_semantic_scholar`
- `sia.literature.dedup`
- `sia.literature.prisma`
- `sia.literature.chronology`
- `sia.evidence.quality_score`
- `sia.meta.pool`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Pre-register question (PICO/PECO or equivalent), databases, full query strings, date limits, inclusion/exclusion rules; feed exact identified/duplicate/screened counts to the PRISMA tool, never estimates.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.literature.prisma", {"identified": 412, "duplicates_removed": 87, "excluded_title_abstract": 260, "excluded_full_text": 41})
print(result)
```

## Result interpretation

Flow counts must arithmetically reconcile at every stage. Synthesis weights study quality and heterogeneity, not vote counts of significant results.

## Verification

- [ ] PRISMA counts reconcile: identified - duplicates - excluded = included.
- [ ] Protocol deviations are listed with reasons.
- [ ] Extraction form and queries are exported with the workspace.
- [ ] Independent re-screen of a sample; check included set against citation chasing of key papers.

## Failure modes and failure handling

- Criteria invented after seeing results.
- Counts that do not reconcile between flow stages.
- Excluding inconvenient studies without a recorded reason.

Recovery: If counts do not reconcile, stop and re-derive from the screening log; do not adjust a stage count to make the diagram balance.

## Limitations

Database coverage bias and language bias remain; grey literature and unpublished nulls are systematically missing unless deliberately sought.

## Evidence requirements

Protocol, query strings with dates, screening decisions per record, extraction table, quality scores, PRISMA counts that reconcile.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
