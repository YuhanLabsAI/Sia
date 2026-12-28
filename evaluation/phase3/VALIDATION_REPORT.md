# Phase III Independent Validation Report

Date: 2026-12-28. Harness: `evaluation/phase3/validation/harness.py`
(+ `checks.py`, `regression_baseline.json`).
Raw results, all failures kept: `evaluation/phase3/results/validation_results.json`.
Benchmark solvability: `evaluation/phase3/results/solvability_results.json`.

Environment: Python 3.12.3, NumPy 1.26.4, SciPy 1.11.4, SymPy 1.12,
pandas 2.1.4. **scikit-learn and Hypothesis are not installed** — checks
needing them are BLOCKED (below), not faked. Sia 0.2.0, 202 tools, 50 engines.

## Headline result (final run)

**149 assertions: 148 PASS, 0 FAIL, 1 BLOCKED** (32 check functions, ~45 s,
fully seeded/deterministic).

| Kind | PASS | Meaning |
|---|---|---|
| independent | 76 | Sia's own computation vs separate implementation (SciPy/NumPy/closed form/brute force/planted truth) |
| integration | 7 | Sia delegates to the same library used for comparison — wiring evidence only, **not** independent maths evidence |
| property | 20 | Invariants over seeded random cases (hand-rolled generators; Hypothesis absent) |
| calibration | 13 | Frequentist coverage / type-I / empirical power / known-value recovery |
| fuzz_edge | 23 | Adversarial + degenerate inputs must error explicitly |
| determinism | 8 | Same seed → identical JSON; different seed → different stream |
| regression | 1 | 7 fixed cases, all numeric leaves vs golden baseline (1e-9 rel) |
| blocked | 1 | sklearn/Hypothesis absent |

Integration-labelled checks: `linear_solve` (NumPy backend), symbolic
compute/solve (SymPy). Backend labelling is dynamic: e.g. describe CI,
t-test p-value, power, and beta CI checks read Sia's own reported
`ci_method`/`p_value_source`/`backend` fields and label themselves
independent only when Sia actually computed them in stdlib code (during
Phase III the core track moved these to a stdlib `sia.numerics`, so they
now count as independent; earlier in the same day they were SciPy-backed).

## Calibration highlights (seeded, bands stated a priori)

- 95% mean-CI coverage 0.9475 (400 reps, band 0.95±0.033)
- Welch t type-I rate 0.0625 (400 null reps, band 0.05±0.033)
- Empirical power at d=0.5, n=64: 0.823 (nominal 0.80)
- 95% credible-interval coverage 0.93; permutation type-I 0.05;
  bootstrap CI coverage 0.907
- Sobol/Ishigami S1 = (0.287, 0.432, −0.045) vs analytic (0.314, 0.442, 0)
- AIPW and DiD recover planted effects; naive estimators shown biased on
  the same data; d-separation matches brute-force path enumeration on
  6 DAGs including collider/descendant cases; SAT models verified by
  evaluation; meta-analysis FE/RE/Q/τ²/I² match an independent
  DerSimonian–Laird implementation to 1e-10.

## Failures found during the phase (kept, with disposition)

1. **NaN/Inf silently accepted by `sia.stats.describe`** — first full run:
   146 PASS / **2 FAIL** / 1 BLOCKED (`fuzz.nan_describe`,
   `fuzz.inf_describe`: returned NaN mean/CI as a successful result).
   The core track (not this track) fixed input validation during Phase III;
   the final run passes both. Recorded here so the fix is evidenced, not
   memory-holed. This track did not edit core code.
2. **SIR parameterisation hazard** (`phys-02` solvability CHECK_FAILED,
   still failing): `sia.simulation.sir` beta is unnormalised. With textbook
   R0=beta/gamma, beta=0.05/gamma=0.1 (R0=0.5) infects ~the entire
   population of 100,000; beta must be scaled by 1/N by the caller
   (beta=0.3/100000 gives final attack 93.97% vs final-size theory 94.05%).
   An agent using standard SIR semantics gets silently wrong epidemics.
   Recommendation to core track: normalise by N or document loudly in the
   tool purpose/schema. Not fixed here (core owned by another track).
   **Disposition (2026-12-28, after this report): fixed in core** —
   standard mass action beta*S*I/N, beta/gamma as rates per unit time,
   R0=beta/gamma, documented in the tool purpose/schema; regression
   test vs the final-size equation in `tests/test_sia.py`. The
   solvability check now asserts the textbook behaviour; the results
   snapshots in `results/` still record the original failure.
3. **ADF on seasonal random walk** (`ds-02`): ADF rejects the unit root
   (statistic −3.45) on a random-walk-plus-period-12-sinusoid series —
   known limitation when seasonality is unmodelled; plain random walk is
   correctly not rejected. The benchmark task is designed to expose
   exactly this; the solvability check records the ADF conclusion rather
   than hiding it.

## BLOCKED

- **sklearn cross-implementation** (CV/metrics vs scikit-learn) and
  **Hypothesis** property tests with shrinking: libraries absent,
  zero-paid constraint. Hand-rolled seeded property tests (200 meta-analysis
  cases, 100 multiplicity cases, 300 fuzz cases, monotonicity/symmetry/
  invariance suites) substitute partially and are labelled as such.
- **Agent benchmark runs**: no host model authorised under zero-paid
  Phase III. Suite + preregistration are ready; see
  `BENCHMARK_PREREGISTRATION.md` §8.

## Benchmark solvability (tool-level, not an agent result)

41 tasks; deterministic checks run for 26: **25 SOLVABLE, 1 CHECK_FAILED**
(SIR, above), **15 NOT_TOOL_SOLVABLE** (judgement-core tasks — integrity
audits, design/interpretation — labelled, not simulated with a fake agent).

## Reproduce

```bash
python3 evaluation/phase3/validation/harness.py        # exit 0 iff no FAIL
python3 evaluation/phase3/benchmark/generate_tasks.py  # regenerate suite (seeded)
python3 evaluation/phase3/benchmark/solvability.py
python3 evaluation/phase3/benchmark/scoring.py         # rubric arithmetic self-test
```
