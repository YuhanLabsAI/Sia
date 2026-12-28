# Biology Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- sequence analysis methodology
- population genetics models
- ecological dynamics (e.g. Lotka-Volterra)
- experimental design & statistics for assays

## Methods and mathematics

General safe methodology only: sequence-analysis methodology, population-genetics models, ecological dynamics (e.g. Lotka-Volterra), assay experimental design and statistics. No pathogen engineering, passaging, or bioweapon-relevant content.

## Study designs

Biological vs technical replicates distinguished; randomisation/blocking by batch/plate/day; controls and blinding where feasible; power analysis before data collection.

## Statistics

Multiple-testing control for high-dimensional assays; effect sizes with intervals, not p-values alone; batch effects modelled, not ignored.

## Optional libraries (not mandatory dependencies)

- Biopython (optional)
- scanpy (optional)
- pandas / Polars

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.stats.t_test`
- `sia.stats.power_analysis`
- `sia.stats.multiple_comparison`
- `sia.simulation.ode_rk4`
- `sia.simulation.sir`
- `sia.experiment.factorial`
- `sia.experiment.randomization`
- `sia.experiment.blocking`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Model organisms/systems generalise only as argued; assay validity (what the measurement actually measures) is stated.

## Datasets and benchmarks

Datasets: public, licensed datasets with accession/version and consent/ethics status recorded; simulated population/ecology data with known parameters for method validation.

## Validation tests to run

- [ ] replicate/power analysis
- [ ] multiple-testing control
- [ ] held-out validation
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

No wet-lab protocols or organism-specific hazardous guidance; institutional biosafety rules govern physical work. Ecological/epidemic toy models are hypotheses until validated against data.

## Safety & ethics

General methodology only. No pathogen engineering, passaging, or bioweapon-relevant content; follow institutional biosafety rules for any wet-lab work.
