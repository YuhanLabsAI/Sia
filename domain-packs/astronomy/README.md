# Astronomy Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- orbital mechanics
- photometry/spectroscopy data methodology
- time-series period analysis
- Bayesian parameter inference

## Methods and mathematics

Orbital mechanics, photometry/spectroscopy data methodology, time-series period analysis, Bayesian parameter inference with detection-significance discipline.

## Study designs

Injection-recovery tests for detection pipelines; calibration provenance tracked; known-ephemeris comparison for timing/orbit claims.

## Statistics

Multiple-trials/look-elsewhere effects accounted in significance; posterior predictive checks for fitted models; period aliases examined.

## Optional libraries (not mandatory dependencies)

- Astropy (optional)
- SciPy
- NumPy

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.simulation.ode_rk4`
- `sia.stats.bayesian_beta`
- `sia.timeseries.autocorrelation`
- `sia.timeseries.decompose`
- `sia.timeseries.change_points`
- `sia.uncertainty.monte_carlo`
- `sia.sensitivity.convergence`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Instrument systematics and selection effects bound inference; detection significance is not confirmation.

## Datasets and benchmarks

Datasets: survey/archive data with release version, calibration and selection function recorded; synthetic light curves/signals with known parameters for injection-recovery.

## Validation tests to run

- [ ] known-ephemeris comparison
- [ ] injection-recovery tests
- [ ] calibration provenance
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Toy integrators do not replace professional ephemeris/dynamics tools for precision work; record external substitutions.

## Safety & ethics

Low risk. Distinguish detection significance from confirmation.
