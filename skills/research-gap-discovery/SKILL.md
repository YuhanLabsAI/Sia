---
name: research-gap-discovery
description: Find underexplored combinations via citation/keyword structure, then verify manually.
---

# Research Gap Discovery

Locate genuine gaps: combinations the field has not tried, not merely unsearched ones.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

underexplored combinations must be found from citation/keyword structure, then verified manually before claiming a gap.

## When not to use

claiming novelty for a finished result — that needs evidence-verification plus a documented search.

## Assumptions

The supplied corpus is a biased sample of the field; absent co-occurrence can mean terminology mismatch, not absence of work.

## Method (adapt freely)

1. Build the corpus with documented queries.
2. Map keyword/concept co-occurrence and citation communities.
3. Flag sparse combinations with high neighboring density.
4. Manually verify top gaps against full text — absence in abstracts is not absence.
5. Assess whether the gap is open because it is hard, uninteresting, or already closed elsewhere.
6. Rank gaps by feasibility and expected information gain.

## Instruments (Sia tools)

- `sia.gap.cooccurrence`
- `sia.citation.traverse`
- `sia.citation.metrics`
- `sia.discovery.search_openalex`
- `sia.discovery.search_crossref`
- `sia.discovery.search_arxiv`
- `sia.discovery.search_semantic_scholar`
- `sia.knowledge.query`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Build the corpus from at least two source families with documented queries; normalise keyword synonyms before co-occurrence analysis.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.gap.cooccurrence", {"documents": [{"keywords": ["symbolic regression", "discovery"]}, {"keywords": ["symbolic regression", "uncertainty"]}, {"keywords": ["bayesian", "uncertainty"]}]})
print(result)
```

## Result interpretation

Absent pairs are candidate gaps ranked for manual checking. Citation metrics describe attention, not importance or quality.

## Verification

- [ ] Top gaps verified by targeted full-text search.
- [ ] Search scope stated beside every gap claim.
- [ ] Feasibility method sketched per gap.
- [ ] Each claimed gap survives synonym-expanded search and citation chasing in both directions.

## Failure modes and failure handling

- Gap = my search terms were wrong.
- Ignoring adjacent-field literature that closed the gap.
- Chasing gaps with no feasible method.

Recovery: When manual checking finds the work exists under other terms, update terminology map and re-run; keep the false-gap record.

## Limitations

Index coverage, synonymy and recent-work lag manufacture false gaps; tools cannot read whether a 'gap' is actually a settled negative result.

## Evidence requirements

Corpus construction record, synonym handling, candidate list with manual verification outcome per candidate.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
