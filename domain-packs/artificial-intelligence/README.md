# Artificial Intelligence Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- supervised/unsupervised learning methodology
- evaluation & leakage control
- uncertainty & calibration
- symbolic regression

## Methods and mathematics

Supervised/unsupervised learning methodology, evaluation and leakage control, uncertainty/calibration, symbolic regression. The evaluator and split discipline are part of the method, not afterthoughts.

## Study designs

Train/validation/test separation with sealed final evaluation where selection pressure exists; ablation for component claims; baselines include strong simple methods.

## Statistics

Calibration (Brier/ECE) reported beside discrimination; cross-validation respects grouping/time; multiplicity from model selection acknowledged.

## Optional libraries (not mandatory dependencies)

- scikit-learn (optional)
- PyTorch / JAX (optional)
- MLflow (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.algorithm_discovery.symbolic_regression`
- `sia.benchmark.run`
- `sia.stats.calibration`
- `sia.stats.cross_validation`
- `sia.evaluator.register`
- `sia.evaluator.validate`
- `sia.sealed.seal`
- `sia.ablation.plan`
- `sia.ablation.analyze`
- `sia.timeseries.leakage_check`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Data distribution at deployment resembles evaluation data only as argued; labels encode a construct whose validity is examined.

## Datasets and benchmarks

Datasets/benchmarks: versioned, licensed datasets with documented provenance, known contamination/leakage risks, and split hashes; synthetic tasks with known ground truth for evaluator checks.

## Validation tests to run

- [ ] train/validation/test separation
- [ ] leakage audit
- [ ] calibration curves
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Benchmark gains do not establish general capability; dataset bias and contamination limit claims. No deceptive/harmful deployment guidance.

## Safety & ethics

No deceptive or harmful deployment guidance; document dataset provenance and bias limits.
