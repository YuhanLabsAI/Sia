# Physics Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- classical mechanics & conservation laws
- ODE/PDE simulation
- dimensional analysis
- uncertainty propagation

## Methods and mathematics

Classical mechanics and conservation laws, ODE models, dimensional analysis, uncertainty propagation. Non-dimensionalise where possible; check invariants (energy/momentum/mass) as first-class outputs.

## Study designs

Analytical special cases first, then simulation; step-refinement convergence study for every numerical trajectory; parameter sweeps over physically meaningful ranges.

## Statistics

Measurement uncertainty propagated with correlations where known; fit residuals inspected for structure, not only RMS.

## Optional libraries (not mandatory dependencies)

- SciPy
- FiPy / FEniCSx (optional FEM)
- Diffrax (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.simulation.ode_rk4`
- `sia.symbolic.dimensional_check`
- `sia.uncertainty.monte_carlo`
- `sia.sensitivity.convergence`
- `sia.sensitivity.sobol`
- `sia.numeric.integrate`
- `sia.stats.regression`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Regime assumptions (e.g. continuum, non-relativistic, frictionless) are stated with the scale at which they break.

## Datasets and benchmarks

Benchmarks: analytic solutions (harmonic oscillator, projectile, exponential decay) as known-answer tests; published reference values only with source + tolerance.

## Validation tests to run

- [ ] conservation/invariant drift
- [ ] step-refinement convergence
- [ ] analytical special cases
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Fixed-step RK4 is not stiff-stable and has no error control; PDE/FEM work needs external solvers recorded as substitutions. Simulation does not certify real systems.

## Safety & ethics

Simulation only. No instructions facilitating weapons; general mechanics/thermodynamics methodology only.
