---
name: algorithm-optimization
description: Complexity analysis, profiling, and measured before/after improvement.
---

# Algorithm Optimization

Make algorithms faster without changing what they compute — and prove both.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

measured bottlenecks must be made faster without changing semantics — and both must be proved.

## When not to use

profiling shows the bottleneck is elsewhere (I/O, network, human process).

## Assumptions

Workload inputs used for benchmarking represent production sizes/distributions; semantics include precision/tolerance.

## Method (adapt freely)

1. Profile first; optimize the measured bottleneck, not the guessed one.
2. Analyze asymptotic complexity and constant factors separately.
3. Preserve exact semantics; add equivalence tests before refactoring.
4. Measure before/after on identical inputs and hardware.
5. Check memory and cache behavior, not only wall time.
6. Stop when gains are within noise; report that honestly.

## Instruments (Sia tools)

- `sia.code.analyze`
- `sia.benchmark.run`
- `sia.algorithm.complexity_fit`
- `sia.hardware.discover`
- `sia.sensitivity.convergence`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Profile first, benchmark identical inputs/hardware before and after with repeats; fit complexity across sizes rather than quoting one timing.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.benchmark.run", {"expression": "n**2", "sizes": [100, 1000, 10000], "repeats": 3})
print(result)
```

## Result interpretation

Speedups within run-to-run noise are not speedups. Asymptotic and constant-factor gains are separate claims.

## Verification

- [ ] Equivalence tests pass pre/post change.
- [ ] Before/after timings use identical conditions, repeated trials.
- [ ] Precision/tolerance unchanged or change disclosed.
- [ ] Property/known-answer tests pass unchanged; gains persist at production scale.

## Failure modes and failure handling

- Micro-optimizing cold code.
- Speed bought by silently lowering precision.
- Benchmarking on inputs unlike production sizes.

Recovery: If equivalence fails, revert and bisect the optimisation; never ship speed bought by silent precision loss.

## Limitations

Microbenchmarks mislead under cache/thermal variation; convergence tool checks numeric refinement, not algorithmic equivalence.

## Evidence requirements

Equivalence tests pre/post, before/after timings with conditions and repeats, memory behaviour, precision statement.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
