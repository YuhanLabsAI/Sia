---
name: engineering-research
description: Requirements, trade studies, prototyping, and verification against specifications.
---

# Engineering Research

Turn requirements into verified designs through explicit trade-offs.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

requirements must become verified designs through explicit trade studies, margins and prototyping of the riskiest element.

## When not to use

the question is pure science with no requirement/verification structure (use scientific-discovery).

## Assumptions

Requirements are measurable and each has a verification method (test/analysis/inspection/demonstration) chosen in advance.

## Method (adapt freely)

1. Write measurable requirements with verification method per requirement.
2. Run trade studies with weighted criteria fixed before scoring.
3. Prototype the riskiest element first.
4. Verify by test, analysis, inspection, or demonstration — labeled as such.
5. Track margins (mass, power, time, cost) as first-class quantities.
6. Record decisions and rejected alternatives with reasons (ADR style).

## Instruments (Sia tools)

- `sia.technology.compare`
- `sia.design_space.pareto`
- `sia.hardware.fit_check`
- `sia.hardware.workload_estimate`
- `sia.artifact.add`
- `sia.artifact.verify`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Fix trade criteria and weights before scoring alternatives; express objectives with direction (minimise/maximise) for Pareto analysis; record decisions as artifacts.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.design_space.pareto", {"points": [[10, 4], [7, 6], [12, 5]]})  # minimize all objectives
print(result)
```

## Result interpretation

Pareto-optimal means no free improvement, not 'best'. Prototype success generalises only over tested conditions and margins.

## Verification

- [ ] Every requirement maps to a verification method and result.
- [ ] Trade criteria fixed before evaluation.
- [ ] Margins and failure modes documented.
- [ ] Every requirement maps to a verification result; riskiest element tested earliest.

## Failure modes and failure handling

- Requirements that cannot be verified as written.
- Weights tuned after seeing scores.
- Prototype success generalized beyond tested conditions.

Recovery: On verification failure, trace to requirement vs design vs test error before redesigning; update margins, do not quietly relax requirements.

## Limitations

Trade tools arithmeticise your criteria; they cannot validate that criteria/weights reflect real stakeholder needs or safety cases.

## Evidence requirements

Requirement-to-verification matrix, trade table with pre-fixed weights, margins (mass/power/time/cost), rejected alternatives with reasons.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
