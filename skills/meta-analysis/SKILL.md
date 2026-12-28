---
name: meta-analysis
description: Quantitative pooling of effect sizes with heterogeneity and bias checks.
---

# Meta-analysis

Pool comparable effect sizes and quantify how much studies actually disagree.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

comparable effect sizes from multiple studies must be pooled with heterogeneity and small-study-effect checks.

## When not to use

outcomes/constructs are incommensurable or k is tiny with incomparable designs — narrate instead of pooling a meaningless average.

## Assumptions

Effects estimate the same underlying construct on a convertible metric; sign conventions are harmonised; within-study variances are trustworthy.

## Method (adapt freely)

1. Confirm effects are commensurable (same construct, convertible metrics) before pooling.
2. Extract effect, variance, n, and moderators; verify sign conventions.
3. Fit fixed-effect and random-effects models; report tau-squared and I-squared.
4. Run leave-one-out and subgroup/meta-regression sensitivity analyses.
5. Assess small-study effects (funnel plot, Egger) without over-interpreting them.
6. Report prediction interval, not only the mean's confidence interval.

## Instruments (Sia tools)

- `sia.meta.pool`
- `sia.meta.forest_plot`
- `sia.meta.funnel_plot`
- `sia.meta.leave_one_out`
- `sia.meta.subgroup`
- `sia.meta.meta_regression`
- `sia.stats.effect_sizes`
- `sia.evidence.quality_score`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Pass parallel `effects` with `standard_errors` (or `variances`) and `labels`; verify each effect/SE pair against its source table, and record metric (SMD, log OR, r) and direction of benefit.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.meta.pool", {"effects": [0.32, 0.45, 0.18, 0.51],
                    "standard_errors": [0.10, 0.12, 0.09, 0.15], "labels": ["A", "B", "C", "D"]})
print(result)
print(lab.invoke("sia.meta.leave_one_out", {"effects": [0.32, 0.45, 0.18, 0.51], "standard_errors": [0.10, 0.12, 0.09, 0.15]}))
```

## Result interpretation

Report random-effects estimate with tau^2, I^2, Hartung-Knapp interval and prediction interval together. I^2 is descriptive, not a verdict; a wide prediction interval can coexist with a precise mean.

## Verification

- [ ] Model and estimator recorded (Sia pooling uses DerSimonian-Laird tau^2; REML is not-yet-implemented in Sia — use an external library and record the substitution if REML is required).
- [ ] Heterogeneity and prediction interval reported beside the pooled effect.
- [ ] Leave-one-out results show no single study silently drives the conclusion, or that is disclosed.
- [ ] Recompute one study's effect/SE by hand from raw means/SDs; confirm pooled sign matches the declared benefit direction.

## Failure modes and failure handling

- Pooling incommensurable outcomes into a meaningless average.
- Sign flips from inconsistent outcome coding.
- Treating I-squared as an absolute verdict instead of a descriptive statistic.

Recovery: If one study dominates leave-one-out, disclose it and investigate its design/population rather than deleting it silently.

## Limitations

DerSimonian-Laird tau^2 is biased with few studies; funnel/Egger checks are underpowered for k<10 and confounded by real heterogeneity. Publication bias cannot be corrected away by these tools.

## Evidence requirements

Extraction table with source locations, estimator and alpha, heterogeneity statistics, leave-one-out and subgroup/meta-regression results, forest/funnel plots.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
