# Mathematics Domain Pack

> Definitional, extensible pack — methodologies, optional libraries, and Sia tool
> mappings. It does not by itself confer professional capability or domain
> expertise. Claim only what implemented tools and validation actually support.

## Methodologies

- symbolic algebra & calculus
- linear algebra
- probability & combinatorics
- formal logic / SAT-SMT
- numerical analysis with error bounds

## Methods and mathematics

Symbolic algebra/calculus, linear algebra, probability/combinatorics, formal logic; state domains, branch cases and exact-vs-approximate status for every result. Numerical work carries error bounds, not bare floats.

## Study designs

Proof by direct/induction/contradiction/construction as appropriate; counterexample search before believing a conjecture; solver encodings tested on known instances first.

## Statistics

Probability claims distinguish sample space, conditioning and independence assumptions; Monte Carlo estimates report standard error and seed.

## Optional libraries (not mandatory dependencies)

- SymPy
- SageMath (optional, heavy)
- Z3 / cvc5 (optional)

Check each library's license and maintenance status before adopting it; record
the decision in your workspace. Core Sia must keep working without them.

## Instruments (Sia tools)

- `sia.symbolic.compute`
- `sia.formal.sympy_exact_ext`
- `sia.logic.sat`
- `sia.logic.truth_table`
- `sia.formal.proof_check`
- `sia.formal.smtlib_generate`
- `sia.formal.smtlib_validate`
- `sia.formal.solver_availability`
- `sia.numeric.integrate`
- `sia.numeric.root_find`
- `sia.numeric.linear_solve`
- `sia.uncertainty.monte_carlo`

Discover exact schemas before invoking (SRP `sia.tools.describe`; in the Python
SDK use `lab.registry.describe_tool(tool_id)`). Network tools need explicit
user authorization. If a tool is unavailable in your install, record the
substitution in provenance instead of simulating its output.

## Assumptions

Formalisation faithfully encodes the intended statement; symbol domains (real/complex/sign) are declared because simplifications depend on them.

## Datasets and benchmarks

Benchmarks: identity suites and known-answer integrals/roots you construct and hash; solver instances with known SAT/UNSAT status. Record generator + seed for randomised cases.

## Validation tests to run

- [ ] identity verification by numeric sampling
- [ ] boundary/degenerate cases
- [ ] solver encoding tested on known instances
- [ ] assumptions above checked or explicitly carried as limitations
- [ ] results reproduced from recorded manifest (data hash, seeds, versions)

## Reproducibility

Record data source/version/hash, code and dependency versions, seeds, parameters and environment in a manifest; preserve negative results; export with provenance. Verify dataset licences and ethics status before use.

## Limitations

Propositional checking is exhaustive/exponential; SMT/Lean results depend on optional installed solvers (check availability; unavailable is not a proof). Numeric sampling supports, never proves, identities.

## Safety & ethics

Low risk. Distinguish exact from approximate results.
