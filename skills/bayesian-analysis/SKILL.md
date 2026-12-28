---
name: bayesian-analysis
description: Priors, posteriors, credible intervals, and model checking (PPC).
---

# Bayesian Analysis

Update beliefs quantitatively with priors you can defend and checks you can fail.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

priors can be defended and posterior intervals/probabilities of practical significance are the decision-relevant output.

## When not to use

a prior would be invented to reach a desired posterior, or the audience requires frequency guarantees.

## Assumptions

Prior encodes real prior data/mechanism; likelihood matches the data-generating process including dependence.

## Method (adapt freely)

1. Choose priors from prior data/mechanism; document their justification.
2. Check prior predictive plausibility before fitting.
3. Fit with convergence diagnostics (R-hat, ESS) when sampling.
4. Report posterior intervals and probabilities of practical significance.
5. Run posterior predictive checks; investigate misfit, don't hide it.
6. Sensitivity-test conclusions against weaker/stronger priors.

## Instruments (Sia tools)

- `sia.stats.bayesian_beta`
- `sia.stats.posterior_predictive_check`
- `sia.uncertainty.monte_carlo`
- `sia.stats.calibration`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

State prior parameters with justification (e.g. Beta alpha/beta as pseudo-counts), successes/trials or replicated datasets for predictive checks (at least 10 replicates).

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.stats.bayesian_beta", {"prior_alpha": 2, "prior_beta": 2, "successes": 17, "trials": 25}))
print(lab.invoke("sia.stats.posterior_predictive_check", {"observed_statistic": 2.5,
      "replicated_statistics": [2.1, 2.4, 2.9, 3.0, 2.2, 2.6, 2.8, 2.3, 2.7, 2.5, 2.4, 2.6]}))
```

## Result interpretation

Credible intervals are posterior probability statements given prior+model. Posterior predictive p-values near 0.5 do not prove fit; extremes flag misfit (data are used twice, so they are conservative).

## Verification

- [ ] Prior justification and sensitivity recorded.
- [ ] Convergence diagnostics pass stated thresholds or are disclosed.
- [ ] PPC discrepancies discussed, not omitted.
- [ ] Prior predictive draws are plausible on the outcome scale before seeing data; posterior recovers known values on simulated data.

## Failure modes and failure handling

- Flat priors smuggled in as 'objective' on constrained scales.
- Ignoring sampler non-convergence.
- Credible interval read as a frequency guarantee it is not.

Recovery: On PPC misfit, revise likelihood/structure (overdispersion, dependence) rather than widening priors to absorb it.

## Limitations

Conjugate Beta tool covers binomial proportions only; general models need an external sampler with R-hat/ESS diagnostics recorded. Prior sensitivity is mandatory, not optional.

## Evidence requirements

Prior justification + sensitivity to weaker/stronger priors, posterior summaries, PPC discrepancies discussed, sampler diagnostics where applicable.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
