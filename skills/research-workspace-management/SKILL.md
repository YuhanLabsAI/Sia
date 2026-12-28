---
name: research-workspace-management
description: Portable workspaces: objectives, sources, experiments, decisions, export/import.
---

# Research Workspace Management

Keep a project portable and resumable by another agent without context loss.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

a portable workspace must hold objectives, sources, experiments, decisions and exports so work survives interruption.

## When not to use

a one-off calculation with no provenance needs — do not bureaucratise trivial work.

## Assumptions

Future-you (or another agent) has no memory of this session; the workspace is the memory.

## Method (adapt freely)

1. One workspace per question; objectives and status at the top.
2. Store sources, claims, hypotheses, experiments with provenance links.
3. Log decisions with alternatives considered.
4. Checkpoint long executions; verify resume actually works.
5. Export as RO-Crate-style package with hashes.
6. Verify integrity on import before trusting contents.

## Instruments (Sia tools)

- `sia.artifact.add`
- `sia.artifact.hash`
- `sia.artifact.verify`
- `sia.reproducibility.manifest`
- `sia.campaign.checkpoint`
- `sia.inspector.inspect`
- `sia.inspector.html_report`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Create/open the workspace via SRP operations, register artifacts with hashes, checkpoint campaign state, and inspect before resuming.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
# sia.workspace.create is an SRP protocol operation, not an invoke tool.
# Python SDK equivalent:
import tempfile
result = lab.create_workspace(tempfile.mkdtemp(prefix="sia-gap-study-"), name="gap-study", objective="Map underexplored combinations")
print(result)
```

## Result interpretation

Inspector warnings (unsupported claims, orphan evidence) are structural health signals; a healthy graph can still contain wrong science.

## Verification

- [ ] Fresh agent can resume from workspace alone (tested).
- [ ] Export/import round-trip preserves hashes.
- [ ] Decision log current.
- [ ] Export/import round-trip preserves claims, evidence, artifacts and provenance.

## Failure modes and failure handling

- Context trapped in chat history instead of the workspace.
- Exports missing environment/seed information.
- Decisions recorded without rationale.

Recovery: On resume after interruption, inspect state and verify artifacts before continuing; reconcile any hash mismatch before trusting results.

## Limitations

Workspace bookkeeping preserves what you record; unrecorded decisions and negative results are lost regardless of tooling.

## Evidence requirements

Objectives/questions, decision log, artifact hashes, provenance entries, export bundle that re-imports cleanly.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
