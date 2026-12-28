# Agricultural Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- field trial design (RCBD, split-plot)
- yield response models
- soil/water balance models
- meta-analysis of trials

## Methods and mathematics

Field-trial design (RCBD, split-plot), yield response models, soil/water balance models, meta-analysis of trials across sites/seasons.

## Study designs

Blocking by field gradient, randomisation within blocks, guard rows/plot-size justification, multi-site/multi-season replication before generalising.

## Statistics

Mixed-model thinking: site/season as random/blocking factors; spatial correlation checked; meta-analysis heterogeneity (tau^2, prediction interval) reported across trials.

## Optional libraries (not mandatory dependencies)

- pandas / Polars
- statsmodels (optional)
- SciPy

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.experiment.factorial`
- `sia.experiment.latin_hypercube`
- `sia.experiment.randomization`
- `sia.experiment.blocking`
- `sia.simulation.ode_rk4`
- `sia.meta.pool`
- `sia.meta.forest_plot`
- `sia.stats.power_analysis`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Climate/soil/management context bounds generalisation; trial management represents target practice only as argued.

## Datasets and benchmarks

Datasets: trial data with site/season/soil/management metadata and versions; weather series with source/period; synthetic yield data with known effects for design checks.

## Validation tests to run

- [ ] blocking/randomization audit
- [ ] season/site generalizability limits
- [ ] power analysis
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Field recommendations require local agronomic validation; do not generalise across climates/soils without evidence.

## Safety & ethics

Field recommendations require local agronomic validation; do not generalize across climates/soils without evidence.
