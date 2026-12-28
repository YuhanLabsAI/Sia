---
name: campaign-management
description: Run multi-experiment campaigns as a DAG with budgets, checkpoints, progress, failure recovery and inspection — without an autonomous pipeline deciding the science.
---

# Campaign Management

Run multi-experiment campaigns as a DAG with budgets, checkpoints, progress, failure recovery and inspection — without an autonomous pipeline deciding the science.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

many interdependent experiments must be sequenced, budgeted, checkpointed and resumed without losing state or negative results.

## When not to use

a single experiment, or delegating scientific decisions to the campaign machinery — you remain the decision-maker.

## Assumptions

Dependencies between experiments are explicit (a DAG); budget units (CPU-hours, cost) are measurable per experiment.

## Method (adapt freely)

1. Define campaign objective and experiment DAG with dependencies.
2. Set budgets and validate the manifest before spending.
3. Run ready experiments; record status, result, duration, cost each time.
4. Checkpoint; inspect state and intermediate science before continuing.
5. Recover failures explicitly; preserve negative results in the record.

## Instruments (Sia tools)

- `sia.campaign.manifest`
- `sia.campaign.progress`
- `sia.campaign.budget`
- `sia.campaign.checkpoint`
- `sia.campaign.experiment_record`
- `sia.campaign.failure_recovery`
- `sia.inspector.inspect`
- `sia.inspector.html_report`
- `sia.discovery.negative_results`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Manifest: name, objective, experiments with ids/tools/depends_on, budget. Validate before running; record each experiment's status/result/duration; checkpoint state after each completion.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
manifest = {"name": "sweep", "objective": "tune X",
            "experiments": [{"id": "e1", "tool": "sia.stats.describe"}, {"id": "e2", "depends_on": ["e1"]}],
            "budget": {"cpu_hours": 2, "cost": 10}}
state = lab.invoke("sia.campaign.manifest", {"manifest": manifest})["result"]["state"]
print(lab.invoke("sia.campaign.progress", {"state": state}))
```

## Result interpretation

Progress fractions describe bookkeeping completion, not scientific progress. Ready-to-run means dependencies completed, not that running is wise — re-check intermediate results first.

## Verification

- [ ] Manifest validates as a DAG with budgets.
- [ ] Checkpoint/resume round-trip preserves state.
- [ ] Failures and negative results present in final record.
- [ ] Resume from checkpoint reproduces progress/budget state; inspector shows no unsupported claims or orphan evidence.

## Failure modes and failure handling

- Dependencies kept in head, so reruns duplicate or skip work.
- Budget tracked after the fact, discovered only when exceeded.
- Failed experiments deleted, biasing the campaign record.

Recovery: On failure, preserve partial results, decide retry vs redesign from the error class, and record the decision; retry limits prevent silent budget burn.

## Limitations

Campaign tools track state you supply; they do not execute experiments autonomously, judge results, or enforce external spend by themselves.

## Evidence requirements

Manifest + state checkpoints, budget usage vs limits, per-experiment records incl. failures/partial results, inspector report.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
