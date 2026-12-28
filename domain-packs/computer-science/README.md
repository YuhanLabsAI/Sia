# Computer Science Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- algorithm complexity analysis
- graph algorithms
- formal verification
- program synthesis / search

## Methods and mathematics

Algorithm complexity (asymptotic + constants), graph algorithms, formal verification, program search/synthesis under explicit evaluators. Semantics and invariants stated before optimisation.

## Study designs

Property-based and equivalence testing; held-out benchmark instances; ablation for system components; adversarial inputs for parsers/evaluators.

## Statistics

Benchmark statistics: repeated trials, medians/intervals, identical hardware/inputs; complexity fits across sizes rather than single timings.

## Optional libraries (not mandatory dependencies)

- NetworkX (optional)
- Z3 (optional)
- pytest / hypothesis (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.code.analyze`
- `sia.code.evaluate`
- `sia.benchmark.run`
- `sia.algorithm.complexity_fit`
- `sia.logic.sat`
- `sia.formal.proof_check`
- `sia.optimize.evolutionary`
- `sia.knowledge.query`
- `sia.evaluator.register`
- `sia.ablation.plan`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Input distributions for benchmarks represent deployment; worst-case vs average-case claims are not conflated.

## Datasets and benchmarks

Benchmarks: instance suites with generators/seeds and known optima where available; sealed final instances when selection pressure exists.

## Validation tests to run

- [ ] property-based tests
- [ ] equivalence tests after optimization
- [ ] held-out benchmark instances
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Static analysis flags risk, not correctness; exhaustive logic checking does not scale. Defensive/legitimate computing only.

## Safety & ethics

Defensive/legitimate computing only; no exploit development against third parties.
