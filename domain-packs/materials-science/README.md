# Materials Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- phase diagrams methodology
- structure-property analysis
- diffusion/reaction kinetics models
- characterization data analysis

## Methods and mathematics

Phase-diagram methodology, structure-property analysis, diffusion/reaction kinetics models, characterisation data analysis — general methodology only.

## Study designs

Replicate measurements with calibration standards; factorial designs over composition/processing factors where safe and authorised; controls for instrument drift.

## Statistics

Uncertainty from replicates and calibration propagated into derived properties; model regime limits stated per fit.

## Optional libraries (not mandatory dependencies)

- ASE (optional)
- pymatgen (optional)
- SciPy

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.data.csv_profile`
- `sia.stats.regression`
- `sia.simulation.ode_rk4`
- `sia.experiment.factorial`
- `sia.sensitivity.one_at_a_time`
- `sia.symbolic.dimensional_check`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Sample provenance/preparation history is recorded because properties depend on it; equilibrium vs metastable states distinguished.

## Datasets and benchmarks

Datasets: licensed materials datasets with composition/processing/measurement provenance and versions; synthetic kinetics/diffusion data with known parameters for method checks.

## Validation tests to run

- [ ] calibration standards
- [ ] replicate measurements
- [ ] model regime limits
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Hazardous-materials handling follows institutional safety rules, not this pack. Structure-property correlations are not causal without design.

## Safety & ethics

General methodology only; hazardous materials handling follows institutional safety rules, not this pack.
