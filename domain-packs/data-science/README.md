# Data Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- data profiling & cleaning provenance
- feature engineering without leakage
- model evaluation & calibration
- reproducible pipelines

## Methods and mathematics

Data profiling and cleaning provenance, feature engineering without leakage, model evaluation and calibration, reproducible pipelines from raw data to result.

## Study designs

Leakage audit (target, temporal, group, preprocessing), held-out evaluation, sealed test where selection pressure exists, ablation for pipeline components.

## Statistics

Calibration beside discrimination; cross-validation matching dependence structure; uncertainty intervals for headline metrics; multiplicity from iteration acknowledged.

## Optional libraries (not mandatory dependencies)

- pandas / Polars
- DuckDB (optional)
- scikit-learn (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.data.csv_clean`
- `sia.stats.regression`
- `sia.stats.cross_validation`
- `sia.stats.calibration`
- `sia.benchmark.run`
- `sia.reproducibility.manifest`
- `sia.timeseries.leakage_check`
- `sia.evaluator.register`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Rows' provenance and selection process define the population any model actually describes.

## Datasets and benchmarks

Datasets: versioned data with hash, schema, licence, lawful basis and known biases; synthetic data with planted signal/leakage for pipeline tests.

## Validation tests to run

- [ ] leakage audit
- [ ] held-out evaluation
- [ ] data hash + code version with results
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Privacy: minimise personal data, document lawful basis, never re-identify. Pipeline performance on historical data does not guarantee deployment performance under shift.

## Safety & ethics

Privacy: minimize personal data, document lawful basis, never re-identify.
