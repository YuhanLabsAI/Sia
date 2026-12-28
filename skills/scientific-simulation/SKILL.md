---
name: scientific-simulation
description: ODE/PDE/discrete-event/agent-based simulation with numerical verification.
---

# Scientific Simulation

Simulate dynamics with verified numerics: convergence, conservation, stability.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

ODE/discrete-event/epidemic-style dynamics must be simulated with numerical verification.

## When not to use

stiff, chaotic or PDE systems needing specialised solvers — use an external validated solver and record the substitution.

## Assumptions

The equations and parameters are the scientific claim; the integrator only approximates their solution.

## Method (adapt freely)

1. Choose formulation (ODE, discrete-event, agent-based) from the mechanism, not habit.
2. Verify solver convergence by step-size refinement.
3. Check conserved quantities and invariant drift.
4. Validate against analytical special cases where they exist.
5. Sweep parameters and seeds; report distributions, not single runs.
6. Record solver, tolerances, seeds, and hardware in the manifest.

## Instruments (Sia tools)

- `sia.simulation.ode_rk4`
- `sia.simulation.queue`
- `sia.simulation.sir`
- `sia.numeric.integrate`
- `sia.sensitivity.convergence`
- `sia.uncertainty.monte_carlo`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Give expression, initial conditions, span and step count; run at least three resolutions and feed step sizes + values to the convergence tool.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
for steps in (150, 300, 600):
    r = lab.invoke("sia.simulation.ode_rk4", {"expression": "0.4*y*(1-y/100)", "y0": 2, "x0": 0, "x_end": 30, "steps": steps})
    print(steps, r["result"]["y_final"])
print(lab.invoke("sia.sensitivity.convergence", {"step_sizes": [0.2, 0.1, 0.05],
      "values": [99.96990, 99.969902, 99.9699024]}))
```

## Result interpretation

Agreement across resolutions bounds discretisation error, not model error. Observed convergence order far from formal order signals pre-asymptotic steps or a bug.

## Verification

- [ ] Refinement study shows solution change below stated tolerance.
- [ ] Conservation/invariant checks pass or drift is quantified.
- [ ] Seed sensitivity reported for stochastic models.
- [ ] Mass/energy or population conservation checks where the system implies them; limiting-case comparison.

## Failure modes and failure handling

- Numerical instability mistaken for physical oscillation/chaos.
- Single seed presented as the result.
- Tolerances loosened until the answer looks nice.

Recovery: If trajectories blow up or oscillate non-physically, halve steps, check stiffness/sign errors, and never smooth output to hide instability.

## Limitations

Fixed-step RK4 has no error control and can be unstable for stiff problems; queue/SIR tools encode specific structural assumptions.

## Evidence requirements

Equations, parameters, seeds, convergence study (ratios, observed order, extrapolated value), and comparison to analytic/reference case where available.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
