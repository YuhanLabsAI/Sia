# Chemistry Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- stoichiometry & mass balance
- kinetics rate laws
- thermodynamic equilibrium
- spectroscopy data analysis methodology

## Methods and mathematics

General safe methodology only: stoichiometry and mass/charge balance, kinetics rate-law fitting to supplied data, thermodynamic equilibrium relations, spectroscopy/calibration data analysis. No synthesis routes or hazardous-substance instructions.

## Study designs

Calibration against standards with blanks/replicates; controls for instrument drift; experimental designs vary one factor or use factorial layouts with randomisation where safe and authorised.

## Statistics

Calibration curves report residuals and limits of detection/quantification logic; replicate variance separated from model misfit; multiple-comparison control across analytes.

## Optional libraries (not mandatory dependencies)

- RDKit (optional)
- ASE (optional)
- Open Babel (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.symbolic.dimensional_check`
- `sia.simulation.ode_rk4`
- `sia.stats.regression`
- `sia.data.csv_profile`
- `sia.data.csv_clean`
- `sia.experiment.factorial`
- `sia.stats.calibration`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Units, standard states and activity-vs-concentration approximations are explicit; supplied data provenance is trusted only after profiling.

## Datasets and benchmarks

Datasets: supplied/licensed analytical datasets with documented standards and versions; synthetic kinetics data with known rate constants for method checks. Verify licence and safety classification before use.

## Validation tests to run

- [ ] mass/charge balance
- [ ] unit consistency
- [ ] calibration against standards
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

This pack confers no laboratory competence and gives no preparative guidance; institutional safety rules govern any physical work. Model fits do not identify mechanisms uniquely.

## Safety & ethics

General methodology and data analysis only. No synthesis routes for hazardous, explosive, or weaponizable substances; no instructions facilitating chemical weapons.
