---
name: statistical-analysis
description: Exploratory and confirmatory analysis with diagnostics and reproducible code.
---

# Statistical Analysis

Analyze data without fooling yourself: explore openly, confirm honestly.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

data must be explored openly and/or analysed confirmatorily with diagnostics and reproducible code.

## When not to use

the question is causal but the design is observational — route through causal-inference first.

## Assumptions

Rows' dependence structure (clusters, repeats, time order) is known and modelled; missingness mechanism is examined, not assumed away.

## Method (adapt freely)

1. Profile data first: types, missingness, duplicates, ranges, leakage.
2. Plot before modeling; check distributions and outliers with context.
3. Match model to outcome type and dependence structure.
4. Diagnose residuals/influence; do not report naked coefficients.
5. Separate exploratory findings from confirmatory tests.
6. Ship the exact code, seed, and data hash with results.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.data.csv_clean`
- `sia.stats.describe`
- `sia.stats.regression`
- `sia.stats.effect_sizes`
- `sia.stats.bootstrap_ci`
- `sia.stats.multiple_comparison`
- `sia.posthoc.residuals`
- `sia.posthoc.outliers`
- `sia.visualization.svg_chart`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Profile before modelling: types, missingness, duplicates, ranges, leakage candidates. Declare outcome type and dependence; keep cleaning rules explicit and logged.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
result = lab.invoke("sia.data.csv_profile", {"csv_text": "x,y\n1,2\n3,4\n"})
print(result)
print(lab.invoke("sia.stats.effect_sizes", {"a": [5.1, 5.4, 4.9, 5.2], "b": [4.2, 4.5, 4.1, 4.4]}))
```

## Result interpretation

Coefficients without diagnostics are unfinished. Exploratory findings are hypothesis-generating regardless of p-value size.

## Verification

- [ ] Data profile and cleaning decisions logged.
- [ ] Diagnostics shown for the reported model.
- [ ] Exploratory vs confirmatory labeled per claim.
- [ ] Re-run from raw data with recorded seed; check a hand-computed summary against tool output.

## Failure modes and failure handling

- Target leakage from post-outcome variables.
- Treating repeated measures as independent.
- Outlier deletion without a recorded rule.

Recovery: On diagnostic failure, transform/respecify with a recorded reason or use robust methods; never delete outliers without a pre-stated rule and sensitivity run.

## Limitations

Regression/bootstrap tools assume the supplied design matrix is the right one; they cannot detect leakage or selection bias in how rows arrived.

## Evidence requirements

Data profile + hash, cleaning log, model specification, residual/influence diagnostics, exploratory vs confirmatory label per claim.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
