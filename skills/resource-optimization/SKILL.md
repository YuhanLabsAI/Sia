---
name: resource-optimization
description: Fit computation to hardware/budget: scheduling, caching, precision trade-offs.
---

# Resource Optimization

Get the most science per CPU-hour, memory byte, and dollar — measured, not guessed.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

computation must fit hardware/budget: scheduling, caching, precision and parallelism trade-offs with measured costs.

## When not to use

spending money/compute without explicit authorization — estimates first, approval before expenditure.

## Assumptions

Resource estimates are workload- and hardware-specific; another machine's timings do not transfer unmeasured.

## Method (adapt freely)

1. Inspect actual hardware before choosing methods.
2. Estimate cost (time/memory) on a small instance, extrapolate honestly.
3. Cache and reuse artifacts by content hash.
4. Parallelize independent work; respect memory ceilings.
5. Trade precision only with quantified error impact.
6. Set execution budgets and checkpoint long runs.

## Instruments (Sia tools)

- `sia.hardware.discover`
- `sia.hardware.discover_extended`
- `sia.hardware.profile_sandbox`
- `sia.hardware.resource_budget`
- `sia.hardware.budget_enforce`
- `sia.hardware.fit_check`
- `sia.hardware.parallel_plan`
- `sia.hardware.workload_estimate`
- `sia.benchmark.run`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Discover actual hardware, estimate workload, set explicit budgets (CPU-hours, memory, cost) and enforce them; plan parallelism around measured scaling, not core count hope.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.hardware.discover", {})
print(result)
```

## Result interpretation

Fit-checks are predictions with uncertainty; leave headroom for variance and checkpoint long runs.

## Verification

- [ ] Cost estimate vs actual recorded.
- [ ] Cache hits verified by hash.
- [ ] Budget and checkpoint policy set before long runs.
- [ ] Actual resource use reconciles with the estimate within stated tolerance or the model is updated.

## Failure modes and failure handling

- GPU/parallel overhead dwarfing tiny workloads.
- Caching keyed on filenames instead of content.
- Precision cuts with unmeasured scientific impact.

Recovery: On budget breach, checkpoint, report partial results honestly, and re-plan — never silently exceed authorized spend.

## Limitations

Discovery reports what is detectable locally; GPU/cloud availability and prices are not claimed without a configured provider.

## Evidence requirements

Hardware profile, workload estimate vs actuals, budget and enforcement log, precision trade-offs disclosed.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
