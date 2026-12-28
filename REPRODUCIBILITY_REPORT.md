# Reproducibility Report — Sia 0.2.0 (Phase II)

Date: 2026-12-28. Environment of record: Python 3.12.3, x86_64 Linux,
CPU-only host (no GPU), optional NumPy 1.26.4 / SciPy 1.11.4 /
SymPy 1.12 detected at runtime. Core requires only Python >= 3.10
standard library and zero paid services.

## Reproduce the release checks

```bash
git clone https://github.com/YuhanLabsAI/Sia.git && cd Sia
python3 -m pip install -e .            # or: PYTHONPATH=src, no install
PYTHONPATH=src python3 -m unittest discover -s tests
# Expected at 0.2.0 integration: Ran 143 tests, OK (skipped=1)
sia capabilities        # version 0.2.0, protocol_version 1.0,
                        # engines 50, tools 202
sia validate            # registry integrity + known-answer smoke checks
```

Interface counts (SDK/CLI/MCP/OpenAPI/schema snapshot), version
consistency, SRP 23-operation dispatch and OpenAlex mailto/retry
behaviour are asserted by `tests/test_phase2_integration.py`
(mocked opener — no network needed).

## Schema snapshot regeneration

`schemas/tool-registry.json` is generated from the live registry, not
hand-edited:

```python
import json
from sia import SiaLab, OPERATIONS, __version__, PROTOCOL_VERSION
lab = SiaLab()
snap = {"title": "Sia tool registry snapshot", "version": __version__,
        "protocol_version": PROTOCOL_VERSION,
        "counts": {"engines": len(lab.registry.engines),
                   "tools": len(lab.registry.tools),
                   "srp_operations": len(OPERATIONS)},
        "engines": lab.registry.list_engines(),
        "tools": lab.registry.list_tools()}
json.dump(snap, open("schemas/tool-registry.json", "w"), indent=2)
```

`schemas/openapi.json` InvokeRequest `tool_id` enum = sorted registry
tool ids; `schemas/srp-request.schema.json` operation enum = the 23
SRP operations.

## Workspace / provenance / seeds / hashes

- Every `SiaLab.invoke` returns an envelope with `execution_id`,
  `tool_version`, timing, and provenance: SHA-256 of canonicalised
  params and of the result, network-permission flag, agent-role note.
  With a workspace attached, the same record is written to workspace
  provenance.
- Workspaces are portable directories of JSON/JSONL plus
  content-addressed artifacts (SHA-256); export as RO-Crate
  (`ro-crate-metadata.json`, JSON-LD) with W3C PROV provenance;
  `sia workspace verify` re-checks artifact hashes.
- Stochastic tools take explicit seeds and record them in results/
  manifests (Monte Carlo, bootstrap, permutation, evolutionary search,
  Latin hypercube, Sobol sampling); deterministic vs statistical
  reproducibility are distinguished in `DATA_ARCHITECTURE.md`.
- Experiment records carry: objective, input hashes, code,
  configuration, parameters, seeds, dependency versions, hardware,
  environment, runtime, raw/processed results, validation metrics,
  failures — negative results preserved.
- Phase II state (tasks, evaluators, sealed records, campaigns) is
  explicit JSON-able state passed in/out and deep-copied, so a run can
  be replayed from recorded state; sealed evaluation carries hashes
  and an access log.

## Benchmarks and demos

- `benchmarks/run_benchmarks.py` with `benchmarks/tasks.json`
  (30 defined tasks: 20 directive + 10 Phase II);
  `BENCHMARK_RESULTS.json` holds the measured Baseline A/C results
  (7 locally measurable legacy tasks x 5 repeats; Baseline B
  qualitative, no number invented) and the Phase II results
  (10/10 tasks passed pre-stated tolerances, 5 repeats). Host-agent
  behavioural evaluation is a scripted-solver proxy only; true LLM
  baselines are blocked (no paid model authorized).
- `examples/` (8 scripts; 7 ran 7/7 at 0.1.0 integration, the Phase II
  example was added with 0.2.0); skill worked examples 29/30 executed
  at 0.1.0 integration (1 network example skipped without permission).
  Behavioural skills evaluation with a host agent is blocked — not
  reproducible yet because it has not been run.

## Local build artifacts (not published)

Built locally at integration, contents verified (wheel: package +
phase2 modules + entry point; sdist: docs/schemas/skills/prompts/
domain-packs/examples/tests/NOTICE). SHA-256 at build time:

- `dist/sia_research-0.2.0-py3-none-any.whl`
  `36c3797b7a6c0f93485769bde852d27df60a2ac04dc3d3439b316cdda4be5f18`
- `dist/sia-research-0.2.0.tar.gz` (rebuilt after reports were added;
  hash in `the release documentation`)

Rebuild: `python3 -m pip wheel . -w dist --no-deps --no-build-isolation`
plus setuptools `sdist` (the `build` package is not installed on the
integration host and the repo `build/` directory shadows it; no
downloads were performed). **Nothing was published to PyPI or anywhere
else.**

## Not reproducible here

GPU/accelerator behaviour (no GPU host — no claim made); successful
live OpenAlex call (persistent HTTP 429 in
`LIVE_NETWORK_VALIDATION.json`; polite-pool/backoff code is
mock-tested); Lean/Z3/cvc5 solving (solvers absent — structured
`unavailable`); behavioural skills benchmark (not yet run).
