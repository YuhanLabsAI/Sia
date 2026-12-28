# Education Research Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- learning measurement (IRT basics)
- randomized/cluster trial design
- effect sizes & practical significance
- meta-analysis of interventions

## Methods and mathematics

Learning measurement (IRT basics), randomised/cluster trial design, effect sizes and practical significance, meta-analysis of interventions.

## Study designs

Cluster randomisation analysed at the right level; fidelity-of-implementation checks; attrition analysis by arm; pre-registered primary outcome.

## Statistics

Cluster-robust inference, baseline covariate adjustment pre-specified, heterogeneity/prediction intervals in meta-analysis, cost-effectiveness stated separately from effect.

## Optional libraries (not mandatory dependencies)

- pandas / Polars
- statsmodels (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.experiment.factorial`
- `sia.experiment.latin_hypercube`
- `sia.experiment.randomization`
- `sia.stats.t_test`
- `sia.stats.effect_sizes`
- `sia.meta.pool`
- `sia.meta.leave_one_out`
- `sia.stats.power_analysis`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Test-score gains are a proxy construct; context (curriculum, teacher, dosage) bounds transportability.

## Datasets and benchmarks

Datasets: assessment/intervention data with instrument version, population, consent/ethics status; synthetic clustered data with known ICC/effects for design checks.

## Validation tests to run

- [ ] cluster-robust inference
- [ ] attrition analysis
- [ ] fidelity-of-implementation checks
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Student-data privacy is mandatory; interventions on minors require institutional approval. Small effects need practical-significance argument, not just significance.

## Safety & ethics

Student data privacy is mandatory; interventions on minors require institutional approval.
