---
name: scientific-reproduction
description: Re-run published results from manifests; report discrepancies with tolerances.
---

# Scientific Reproduction

Reproduce results from artifacts, and explain — not hide — discrepancies.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a published result must be re-run from manifests/artifacts and discrepancies reported against justified tolerances.

## When not to use

reimplementing from a prose description alone — that is replication/reimplementation; label it correctly.

## Assumptions

Artifacts, data versions, seeds and environment in the manifest are complete enough to define the computation.

## Method (adapt freely)

1. Obtain code/data or reimplement from the paper's specification.
2. Fix environment, seeds, and versions in a manifest.
3. Compare against published values with pre-stated tolerances.
4. Classify discrepancies: environment, version, specification ambiguity, error.
5. Try legitimate variants before declaring failure.
6. Publish the reproduction report either way.

## Instruments (Sia tools)

- `sia.reproducibility.manifest`
- `sia.reproducibility.environment`
- `sia.experiment.sandbox_execute`
- `sia.artifact.hash`
- `sia.artifact.verify`
- `sia.inspector.inspect`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Hash artifacts before running, capture environment, execute in sandbox with recorded limits, compare outputs numerically with pre-stated tolerance.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.reproducibility.manifest", {"experiment_id": "exp-001", "objective": "Reproduce result R", "seed": 42, "parameters": {"steps": 600}})
print(result)
```

## Result interpretation

Bitwise identity, numerical agreement within tolerance, and qualitative agreement are different reproduction levels — state which was achieved.

## Verification

- [ ] Manifest alone suffices to rerun.
- [ ] Tolerance stated before comparison.
- [ ] Discrepancy classification evidence-backed.
- [ ] Independent re-run from the exported manifest reproduces your reproduction.

## Failure modes and failure handling

- Declaring reproduction from textual similarity.
- Tuning until numbers match, then claiming independence.
- Blaming environment without evidence.

Recovery: On discrepancy, bisect environment vs data vs code version; contact/record missing pieces rather than tuning until numbers match.

## Limitations

Missing data/code, nondeterministic hardware libraries and silent dependency drift can make exact reproduction impossible; that finding is reportable.

## Evidence requirements

Manifest + hashes, environment capture, execution log, discrepancy table with tolerances, negative outcomes preserved.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
