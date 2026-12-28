# Reproducibility

Record for every experiment: objective, hypothesis, input hashes, code,
configuration, parameters, seeds, dependency versions, hardware,
environment, runtime, raw/processed results, validation metrics, failures,
artifacts. Export workspaces as RO-Crate with W3C PROV provenance and
SHA-256 artifact hashes. Distinguish deterministic from statistical
reproducibility. A reproduction claim requires executed comparison against
reference values within justified tolerances — never textual similarity or
unexecuted code. Report unsuccessful reproductions and discrepancies.

See `../REPRODUCIBILITY_REPORT.md` for how to reproduce the 0.2.0 test
suite, benchmarks, examples and schema snapshot, and what is not
reproducible without a GPU host or live network permission.
