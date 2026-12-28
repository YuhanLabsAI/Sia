# Complex Systems Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- agent-based modeling
- network analysis
- nonlinear dynamics & bifurcations
- sensitivity / emergence analysis

## Methods and mathematics

Agent-based modelling, network analysis, nonlinear dynamics and bifurcations, sensitivity/emergence analysis. Macro patterns must be validated, not just produced.

## Study designs

Seed sensitivity and ensemble runs; micro-rule ablation; regime/bifurcation scans over parameter space; comparison against empirical macro statistics.

## Statistics

Sensitivity indices (Sobol) over stated bounds; convergence checks for discretised dynamics; network metrics with null-model comparison.

## Optional libraries (not mandatory dependencies)

- NetworkX (optional)
- Mesa (optional ABM)
- SciPy

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.simulation.sir`
- `sia.knowledge.query`
- `sia.knowledge.add_node`
- `sia.knowledge.add_edge`
- `sia.sensitivity.one_at_a_time`
- `sia.sensitivity.sobol`
- `sia.simulation.ode_rk4`
- `sia.ablation.plan`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Agent rules and network structure are modelling choices; emergence in silico is a hypothesis about reality until validated against data.

## Datasets and benchmarks

Datasets: empirical network/time-series data with provenance for validation; synthetic systems with known regimes for method checks.

## Validation tests to run

- [ ] seed sensitivity
- [ ] macro-pattern validation vs micro rules
- [ ] regime/bifurcation checks
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Chaotic/sensitive systems limit point prediction; report distributions and regimes. Fitting a macro pattern does not identify micro mechanisms.

## Safety & ethics

Emergent simulation patterns are hypotheses about reality, not evidence, until validated against data.
