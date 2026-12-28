---
name: scientific-programming
description: Correct, tested, reproducible scientific code: units, seeds, provenance.
---

# Scientific Programming

Write scientific code whose results another agent can reproduce bit-for-bit where feasible.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

scientific code must be correct, tested and reproducible: units, seeds, provenance, sandboxing.

## When not to use

throwaway arithmetic a calculator/symbolic tool settles exactly.

## Assumptions

Code is part of the scientific claim; untested code is an untested assumption.

## Method (adapt freely)

1. Pin environment and seeds; log versions in the run manifest.
2. Write tests against analytical solutions and invariants first.
3. Keep units explicit; convert at boundaries only.
4. Vectorize after correctness; profile before optimizing.
5. Fail loudly on non-convergence, NaNs, and out-of-domain inputs.
6. Hash inputs/outputs; store code version with every artifact.

## Instruments (Sia tools)

- `sia.code.analyze`
- `sia.code.evaluate`
- `sia.benchmark.run`
- `sia.algorithm.complexity_fit`
- `sia.reproducibility.manifest`
- `sia.experiment.sandbox_execute`
- `sia.security.secret_scan`
- `sia.security.dependency_audit`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Pin seeds, record dependency versions in the manifest, run untrusted/generated code only via sandbox execution with stated limits.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.code.analyze", {"code": "def f(x):\n    return x * x if x > 0 else 0\n"})
print(result)
```

## Result interpretation

Static analysis metrics (complexity, imports) flag risk, not correctness. Benchmarks compare only under equivalent hardware/inputs.

## Verification

- [ ] Tests include analytical and boundary cases.
- [ ] Manifest reproduces the run from a clean checkout.
- [ ] Failures raise structured errors, never silent defaults.
- [ ] Clean-environment re-run from the manifest reproduces results within stated tolerance.

## Failure modes and failure handling

- Silent NaN propagation into a plausible-looking mean.
- Randomness without a recorded seed.
- Optimizing an unverified implementation.

Recovery: On failure, reproduce minimally, fix root cause, add a regression test; never edit expected outputs to match buggy code without justification.

## Limitations

Sandboxing reduces but does not eliminate risk; secret/dependency scans are pattern-based and miss novel issues.

## Evidence requirements

Tests with known-answer cases, manifest with environment + seed, benchmark conditions, scan results.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
