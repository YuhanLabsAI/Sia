---
name: scientific-discovery
description: Structured exploration from anomaly or gap to testable candidate explanations.
---

# Scientific Discovery

Turn an anomaly, gap, or unexplained pattern into competing, testable explanations.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

an anomaly or unexplored combination must be turned into competing, testable candidate explanations.

## When not to use

the hypothesis is already fixed and only needs a confirmatory test (use hypothesis-testing).

## Assumptions

Candidate generation is divergent by design; most candidates should die cheaply. Novelty is a literature claim, not a search-empty claim.

## Method (adapt freely)

1. Characterize the phenomenon quantitatively before explaining it.
2. List known explanations and exactly where each fails to fit.
3. Generate alternatives across mechanism levels (physical, informational, statistical artifact).
4. Derive a discriminating prediction from each alternative.
5. Run the cheapest decisive test first; preserve negative results.
6. Classify outcome honestly: known, rediscovered, modified, or potentially novel candidate.

## Instruments (Sia tools)

- `sia.gap.cooccurrence`
- `sia.discovery.candidate_register`
- `sia.discovery.candidate_tree`
- `sia.discovery.convergence`
- `sia.discovery.novelty_check`
- `sia.discovery.negative_results`
- `sia.discovery.ucb_rank`
- `sia.hypothesis.register`
- `sia.logic.sat`
- `sia.experiment.factorial`
- `sia.experiment.latin_hypercube`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Register each candidate with mechanism, discriminating prediction, cheapest falsifying test, and prior-art search terms before ranking; give UCB ranking honest exploration/exploitation scores.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.gap.cooccurrence", {"documents": [{"keywords": ["a", "b"]}, {"keywords": ["a", "c"]}, {"keywords": ["b", "c"]}], "min_keyword_docs": 2})
print(result)
```

## Result interpretation

A high rank means 'test next', not 'probably true'. Convergence of independent lines raises priority; a single fit does not.

## Verification

- [ ] Each candidate has a falsifiable prediction recorded before testing.
- [ ] Negative results are stored with the same provenance as positive ones.
- [ ] Novelty claims cite the search scope that supports them.
- [ ] Each surviving candidate has a prediction that differs from at least one rival and a test that could refute it.

## Failure modes and failure handling

- Declaring novelty because a limited search found nothing.
- Fitting a story to noise; check artifact explanations first.
- Testing only the favored hypothesis.

Recovery: If all candidates fail: record negative results, widen mechanism space or revisit the anomaly's measurement before generating more of the same.

## Limitations

Co-occurrence gaps reflect the supplied corpus only. Candidate tools structure bookkeeping; they do not judge scientific plausibility.

## Evidence requirements

Candidate tree with killed branches and reasons, negative results preserved, novelty search queries/dates for any 'new' claim.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
