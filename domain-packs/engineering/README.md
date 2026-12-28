# Engineering Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- requirements & verification
- trade studies / Pareto analysis
- control & signal processing basics
- reliability & margins

## Methods and mathematics

Requirements and verification, trade studies/Pareto analysis, control and signal-processing basics, reliability and margins. Every requirement carries a verification method.

## Study designs

Prototype the riskiest element first; design-of-experiments for factor effects; verification by test/analysis/inspection/demonstration, labelled as such.

## Statistics

Margin and tolerance analysis with uncertainty propagation; reliability claims state failure model and censoring handling.

## Optional libraries (not mandatory dependencies)

- SciPy
- OpenModelica (optional)
- FiPy (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.technology.compare`
- `sia.design_space.pareto`
- `sia.simulation.ode_rk4`
- `sia.hardware.fit_check`
- `sia.hardware.workload_estimate`
- `sia.experiment.factorial`
- `sia.sensitivity.sobol`
- `sia.artifact.add`
- `sia.artifact.verify`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Operating envelope and failure modes are enumerated; simulation validity is bounded to tested conditions.

## Datasets and benchmarks

Benchmarks: reference designs/test cases with known responses; prototype measurements as ground truth for model validation, with instrument calibration recorded.

## Validation tests to run

- [ ] requirement-to-verification traceability
- [ ] margin analysis
- [ ] prototype test vs simulation
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Simulations do not certify real systems; safety-critical design requires qualified professional review outside this pack.

## Safety & ethics

Safety-critical design requires qualified professional review; simulations do not certify real systems.
