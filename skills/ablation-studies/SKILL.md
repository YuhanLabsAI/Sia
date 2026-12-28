---
name: ablation-studies
description: Plan and analyse removal/substitution/parameter/feature/factorial ablations that attribute performance to components with replication and interaction checks.
---

# Ablation Studies

Plan and analyse removal/substitution/parameter/feature/factorial ablations that attribute performance to components with replication and interaction checks.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a system's performance must be attributed to its components, or a component's necessity/sufficiency is claimed.

## When not to use

components cannot be removed/substituted without changing the system's identity — then it is a different system comparison, label it so.

## Assumptions

The full system is the reference; each ablation changes one thing (or a factorial cell) with everything else, including budget/seeds, held constant.

## Method (adapt freely)

1. List components and the claim each ablation tests (necessity, sufficiency, interaction).
2. Plan removal/substitution/factorial runs with identical budget and seeds.
3. Replicate full and ablated runs; single scores cannot support CIs.
4. Analyse effects vs full with uncertainty; run factorial analysis if interactions are plausible.
5. Report generalisation gap and no-effect components, not only dramatic drops.

## Instruments (Sia tools)

- `sia.ablation.plan`
- `sia.ablation.analyze`
- `sia.ablation.factorial_analyze`
- `sia.ablation.generalization_gap`
- `sia.ablation.replication`
- `sia.sensitivity.ablation`
- `sia.posthoc.robustness`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Plan with mode removal|substitution|parameter|feature|factorial and component list; analyse with full-system scores (replicated list preferred) and per-variant scores.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
print(lab.invoke("sia.ablation.plan", {"mode": "removal", "components": ["retrieval", "reranker", "cache"]}))
print(lab.invoke("sia.ablation.analyze", {"full": {"scores": [0.90, 0.92, 0.91]},
      "variants": [{"name": "no-retrieval", "scores": [0.70, 0.72, 0.71]}, {"name": "no-cache", "score": 0.905}]}))
```

## Result interpretation

A drop on removal shows contribution in context, not intrinsic importance; interactions (factorial analysis) can reverse single-removal conclusions. Single-run variants have no CI — say so.

## Verification

- [ ] Identical protocol/budget across variants documented.
- [ ] Replicated scores with CIs for headline ablations.
- [ ] Interactions checked or explicitly ruled out by design.
- [ ] Full-system score replicates within noise; largest-drop claim survives replication, not one seed.

## Failure modes and failure handling

- Ablated variant also gets less tuning/compute, confounding the comparison.
- Cherry-picking the seed where the drop looks largest.
- Claiming component importance from removal in one context only.

Recovery: If removal improves performance, investigate regularisation/leakage in the full system instead of deleting the component and moving on silently.

## Limitations

Ablations cannot separate component effect from retraining/compensation effects unless the protocol controls them; generalisation gap needs genuinely held-out data.

## Evidence requirements

Plan with run list, per-variant replicated scores, effect vs full with CI/effect size, interaction analysis where factors may interact, negative/no-effect ablations preserved.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
