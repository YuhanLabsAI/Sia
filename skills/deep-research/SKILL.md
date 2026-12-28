---
name: deep-research
description: Multi-source investigation of an open question with traceable evidence.
---

# Deep Research

Answer an open question by triangulating independent sources instead of summarizing the first hits.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

an open question needs triangulation across independent source families before any conclusion.

## When not to use

a single known paper must be checked (use evidence-verification) or a protocol-bound exhaustive review is required (use systematic-literature-review).

## Assumptions

search indexes cover the relevant literature unevenly; absence in one index is not absence in the field. Retrieved records are leads until read at source location.

## Method (adapt freely)

1. Restate the question and define what evidence would change the answer.
2. Search at least two independent source families (e.g. OpenAlex + Crossref/arXiv) with documented queries.
3. Deduplicate and screen records against explicit inclusion criteria.
4. Extract claims with source locations; separate verified facts, reported findings, and inferences.
5. Search deliberately for contradicting evidence and retractions.
6. Synthesize with uncertainty and unresolved gaps stated, not smoothed over.

## Instruments (Sia tools)

- `sia.discovery.search_openalex`
- `sia.discovery.search_crossref`
- `sia.discovery.search_arxiv`
- `sia.discovery.search_semantic_scholar`
- `sia.literature.dedup`
- `sia.literature.chronology`
- `sia.citation.traverse`
- `sia.retrieval.hybrid_rank`
- `sia.retrieval.retraction_check`
- `sia.evidence.claim_report`
- `sia.contradiction.scan`
- `sia.evidence.graph_audit`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Write 2-4 query variants per source family (synonyms, mechanism terms, author/method names), set explicit limits, and pass `network_allowed=True` only with user authorization; record query, date, limit per call.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.discovery.search_openalex", {"query": "symbolic regression scientific discovery", "limit": 20}, network_allowed=True)  # network tools need explicit permission; also sia.discovery.search_crossref / sia.discovery.search_arxiv
print(result)
```

## Result interpretation

Treat counts as retrieval artefacts, not evidence strength. Weight by independence of origin, primary vs secondary status, and retraction/correction flags — not by hit frequency.

## Verification

- [ ] Every load-bearing claim traces to a source ID and location.
- [ ] At least one disconfirming search was run and its result recorded.
- [ ] Queries, dates, and inclusion criteria are reproducible from the workspace.
- [ ] Re-run one query and confirm dedup counts reconcile; spot-check three citations resolve to the claimed works.

## Failure modes and failure handling

- Search-engine echo chamber: many copies of one origin counted as independent confirmation.
- Citation laundering: citing a review's claim as if read in the primary source.
- Stopping at saturation of wording rather than saturation of evidence.

Recovery: On 429/empty results: back off, simplify query, switch source family, and record the failure — never fill the gap from memory and present it as retrieved.

## Limitations

Index coverage and ranking are opaque and change over time; Semantic Scholar/OpenAlex free tiers are rate-limited. Tools retrieve metadata/abstracts, they do not read full texts for you.

## Evidence requirements

Per load-bearing claim: source ID (DOI/arXiv), passage location, retrieval date, verification status, and at least one disconfirming search with its result.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
