---
name: formal-verification
description: Logic, SAT/SMT, and proof checking for claims that must be certain.
---

# Formal Verification

Prove or refute formal claims with checkable certificates, not plausibility.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a claim must be certain: logic, SAT/SMT or proof checking with machine-checked artefacts.

## When not to use

empirical claims — no solver proves a measurement; use experimental/statistical skills.

## Assumptions

The formalisation faithfully encodes the intended claim; a proved formalisation of the wrong statement is worthless.

## Method (adapt freely)

1. Formalize the claim precisely; the formalization is part of the result.
2. Choose method: truth table, SAT, SMT (Z3/cvc5 if available), or proof assistant.
3. Search for counterexamples before attempting proof.
4. Keep solver version, options, and timeout in the record.
5. Validate the encoding on known true/false instances.
6. State what the proof does not cover (specification gaps).

## Instruments (Sia tools)

- `sia.logic.sat`
- `sia.logic.truth_table`
- `sia.formal.proof_check`
- `sia.formal.solver_availability`
- `sia.formal.smtlib_generate`
- `sia.formal.smtlib_validate`
- `sia.formal.smtlib_solve`
- `sia.formal.lean_check`
- `sia.formal.proof_artifact_register`
- `sia.formal.proof_artifact_verify`
- `sia.formal.evidence_classify`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Check solver availability first; generate/validate SMT-LIB offline, solve only with an actually installed solver, register proof artefacts with hashes. Lean/Z3/cvc5 adapters report unavailable honestly when the binary is absent — that status is not-yet-implemented in your install until installed, never simulate a proof.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.formal.solver_availability", {}))  # check before promising SMT/Lean results
print(lab.invoke("sia.formal.smtlib_generate", {"variables": {"x": "Int"}, "assertions": ["(> x 3)"]}))
print(lab.invoke("sia.logic.sat", {"expression": "(a or b) and (not a)"}))
```

## Result interpretation

SAT/UNSAT answers the encoded problem only. 'Unavailable' and 'unknown/timeout' are not results about the claim.

## Verification

- [ ] Encoding tested on known instances.
- [ ] Counterexample search attempted and logged.
- [ ] Solver configuration recorded.
- [ ] Proof artefact re-verifies from hash; a mutated statement fails verification (negative control).

## Failure modes and failure handling

- Proving the encoding, not the intended claim.
- Timeout reported as 'probably true'.
- Vacuous truth from contradictory premises.

Recovery: On counterexample, decide whether the claim or the formalisation is wrong; record the distinction before revising either.

## Limitations

Propositional tools are exhaustive and exponential; SMT/Lean coverage depends on installed optional solvers. Formalisation gaps remain your responsibility.

## Evidence requirements

Formal statement, solver + version, artefact hashes, evidence classification (proof vs test vs assertion), counterexample where one exists.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
