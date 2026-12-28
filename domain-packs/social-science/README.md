# Social Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- survey design & weighting
- measurement validity/reliability
- causal inference with DAGs
- qualitative coding methodology

## Methods and mathematics

Survey design and weighting, measurement validity/reliability, causal inference with DAGs, qualitative coding methodology with inter-coder reliability.

## Study designs

Preregistration, randomisation where ethical/feasible, nonresponse and attrition analysis, measurement-invariance checks before group comparisons.

## Statistics

Design-based variance (weights/clusters/strata) respected; multiplicity control; sensitivity to unmeasured confounding for observational claims.

## Optional libraries (not mandatory dependencies)

- statsmodels (optional)
- pandas / Polars
- NetworkX (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.experiment.factorial`
- `sia.experiment.latin_hypercube`
- `sia.stats.t_test`
- `sia.evidence.claim_report`
- `sia.causal.adjustment_set`
- `sia.causal.propensity`
- `sia.causal.sensitivity_bounds`
- `sia.stats.power_analysis`
- `sia.experiment.preregistration`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Construct validity of measures and population coverage of samples bound every generalisation.

## Datasets and benchmarks

Datasets: survey/administrative data with sampling frame, weights, codebook version and ethics/consent status; synthetic data with known effects for method checks.

## Validation tests to run

- [ ] measurement invariance checks
- [ ] nonresponse analysis
- [ ] preregistration
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Human-subjects research requires ethics approval and privacy protection; no re-identification. Qualitative coding is interpretive — reliability statistics do not make it objective.

## Safety & ethics

Human-subjects research requires ethics approval and privacy protection; no re-identification of participants.
