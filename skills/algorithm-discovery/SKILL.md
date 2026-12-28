---
name: algorithm-discovery
description: Search over program/expression spaces with honest novelty classification.
---

# Algorithm Discovery

Search for better algorithms/expressions under a defined evaluator and budget.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

program/expression space must be searched under a defined evaluator and budget, with honest novelty classification.

## When not to use

a known algorithm already meets requirements — use and cite it.

## Assumptions

The evaluator measures the real objective and cannot be gamed by lookup/overfit artefacts; held-out instances represent deployment.

## Method (adapt freely)

1. Define the search space, evaluator, and compute budget before searching.
2. Include strong known baselines; beat them or say you didn't.
3. Use held-out instances to detect overfitting to the benchmark set.
4. Track complexity alongside performance (Pareto, not single score).
5. Classify finds: known, rediscovered, modified, potentially novel.
6. Preserve failed candidates; they map the space.

## Instruments (Sia tools)

- `sia.algorithm_discovery.symbolic_regression`
- `sia.optimize.evolutionary`
- `sia.optimize.grid_search`
- `sia.optimize.nelder_mead`
- `sia.design_space.pareto`
- `sia.benchmark.run`
- `sia.evaluator.register`
- `sia.sealed.seal`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Register the evaluator (metric, direction) before searching; declare search space, budget, seeds and strong baselines; seal final test instances where overfitting risk is real.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.algorithm_discovery.symbolic_regression", {"xs": [0, 1, 2, 3, 4], "ys": [1, 3, 7, 13, 21], "seed": 42})
print(result)
```

## Result interpretation

Fitness gains on search instances are candidates, not results. Pareto trade-offs (accuracy vs complexity) beat single-score claims.

## Verification

- [ ] Held-out performance reported beside training performance.
- [ ] Baseline is the best known practical method, cited.
- [ ] Search budget and space definition exported.
- [ ] Re-evaluate the winning candidate with the registered evaluator on untouched instances; classify known/rediscovered/modified/potentially novel with literature evidence.

## Failure modes and failure handling

- Overfitting the evaluator with lookup-table behavior.
- Comparing against a strawman baseline.
- Novelty claimed from an unsearched literature.

Recovery: If search beats baselines only on training instances, treat as overfitting: enlarge/refresh held-out set and simplify complexity pressure.

## Limitations

Symbolic regression finds expressions that fit; fit establishes neither mechanism nor novelty. Search cost grows combinatorially with space size.

## Evidence requirements

Evaluator hash, search space/budget, baseline scores, held-out performance, failed candidates preserved, novelty search record.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
