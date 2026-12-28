# Earth Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- time-series & spatial statistics
- mass/energy balance models
- remote-sensing data methodology
- uncertainty quantification

## Methods and mathematics

Time-series and spatial statistics, mass/energy balance models, remote-sensing data methodology, uncertainty quantification with autocorrelation respected.

## Study designs

Held-out stations/periods for validation; spatial/temporal blocking instead of random splits; datum/unit consistency checks before merging sources.

## Statistics

Autocorrelation-aware intervals (effective sample size); change-point and stationarity diagnostics before trend claims; forecast skill vs naive baselines.

## Optional libraries (not mandatory dependencies)

- xarray (optional)
- SciPy
- pandas / Polars

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.uncertainty.monte_carlo`
- `sia.timeseries.stationarity`
- `sia.timeseries.decompose`
- `sia.timeseries.change_points`
- `sia.timeseries.forecast`
- `sia.timeseries.cross_validation`
- `sia.timeseries.leakage_check`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Sensor/retrieval biases and reanalysis model dependence are stated; periods and baselines define every anomaly claim.

## Datasets and benchmarks

Datasets: observational/reanalysis products with source, version, period, resolution and licence recorded; synthetic series with known trend/breaks for method validation.

## Validation tests to run

- [ ] spatial/temporal autocorrelation checks
- [ ] held-out station/period validation
- [ ] unit/datum consistency
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

No deterministic long-range claims; spatial interpolation uncertainty grows away from observations and must be mapped, not hidden.

## Safety & ethics

Climate/weather claims must state data sources, periods, and uncertainty; no deterministic long-range claims.
