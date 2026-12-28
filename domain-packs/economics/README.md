# Economics Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- causal identification (DiD, IV, RDD)
- time-series econometrics
- experimental/quasi-experimental design
- sensitivity analysis

## Methods and mathematics

Causal identification (difference-in-differences, instrumental variables, regression discontinuity logic), time-series econometrics, experimental/quasi-experimental design, sensitivity analysis.

## Study designs

Pre-trend/placebo checks for DiD, first-stage strength and exclusion-restriction argument for IV, overlap diagnostics for propensity methods, negative controls where possible.

## Statistics

Cluster-robust thinking for grouped assignment; sensitivity bounds (E-value/Rosenbaum) beside headline estimates; forecast evaluation out-of-sample.

## Optional libraries (not mandatory dependencies)

- statsmodels (optional)
- DoWhy / EconML (optional)
- pandas / Polars

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.causal.difference_in_means`
- `sia.causal.difference_in_differences`
- `sia.causal.instrumental_variable`
- `sia.causal.propensity`
- `sia.causal.aipw`
- `sia.causal.adjustment_set`
- `sia.causal.sensitivity_bounds`
- `sia.timeseries.forecast`
- `sia.timeseries.stationarity`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Identification assumptions are the claim: parallel trends, exclusion, no anticipation/spillover each need argument and probes.

## Datasets and benchmarks

Datasets: administrative/survey data with provenance, coverage, definition changes and access conditions recorded; synthetic panels with known effects for estimator checks.

## Validation tests to run

- [ ] parallel-trends/placebo checks
- [ ] overlap diagnostics
- [ ] unmeasured-confounding sensitivity
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Causal language only with defensible identification; policy advice states uncertainty and distributional effects. Estimators cannot verify their own assumptions.

## Safety & ethics

Causal language only with defensible identification; policy advice must state uncertainty and distributional effects.
