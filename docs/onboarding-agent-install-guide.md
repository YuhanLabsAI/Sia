# Onboarding and Agent Install Guide — Sia 1.0


**Current release:** Sia 1.0.0 — 50 engines, 210 tools, 29 SRP
operations, 37 skills, 29 prompts. Statements below labelled 0.3.0
are the historical baseline evidence and are kept as such.

**Author:** Yusuf Hany (Yuhan Labs)
**Baseline:** Sia 0.3.0 install and interface surface. Command names,
counts and flags must be re-verified against the frozen 1.0.0 build
before this guide is published as 1.0 documentation.

Sia is the laboratory; the host agent is the scientist. Sia is not an
autonomous agent, chatbot, multi-agent framework, model wrapper,
conventional RAG application, or predefined research pipeline, and it
must never replace the host agent's judgement. This guide covers two
audiences: a human installing Sia, and a host agent learning to operate
it.

## 1. Prerequisites

- Python >= 3.10.
- Git, for installation from the repository.
- No paid service, API key, or cloud account is required for the core.
  The core is Python standard library only.
- Optional accelerators, used only when already available or explicitly
  installed: NumPy and SciPy (`numeric` extra), SymPy (`symbolic`
  extra). Without SymPy, exact symbolic tools return
  capability-unavailable; they never impersonate exact results
  numerically.
- Optional external solvers (for SMT-LIB / Lean adapter tools) are
  detected, not bundled. An absent solver returns a structured
  `unavailable` result, which is not a proof.
- No GPU is required, and no GPU backend is validated: hardware tools
  report what they detect; detection is not validation.

## 2. Install

At the 0.3.0 baseline Sia is not published to PyPI; install from the
repository:

```bash
git clone https://github.com/YuhanLabsAI/Sia.git
cd Sia
python3 -m pip install -e .          # core: stdlib only, zero paid services
python3 -m pip install -e ".[all]"   # optional: numpy, scipy, sympy
sia capabilities                     # verify the installed inventory
```

Distribution name is `sia-research`; console script is `sia`.
Upgrade from 0.1.0/0.2.0/0.3.0 is `git pull` followed by
`python3 -m pip install -e . --upgrade`. The SRP wire protocol remains
version 1.0 across these releases, so existing workspaces and execution
graphs remain compatible. One breaking change is already on record from
0.3.0 and must stay in the 1.0 upgrade notes: `sia.simulation.sir`
beta/gamma are textbook rates per unit time with standard mass action
dS/dt = −beta·S·I/N and R0 = beta/gamma; inputs pre-scaled by 1/N must
be un-scaled, and old SIR results are not comparable.

**1.0 gate:** if 1.0.0 is published to a package index, this section
gains the index install command only after a clean-environment install
smoke test passes; until then the repository route above is the only
documented route.

## 3. Verify the installation

```bash
sia --help
sia capabilities   # engines / tools / SRP operations inventory
sia engines
sia hardware       # detected CPU/memory/storage; accelerators unvalidated
sia validate
```

At the 0.3.0 baseline `sia capabilities` reports 50 engines, 202 tools
and 23 SRP operations at protocol_version 1.0. The 1.0 guide must quote
the frozen 1.0.0 numbers from this command's actual output, not from
this draft. Cold import plus registry construction took about 0.86 s
median at 0.3.0 and is paid by every one-shot CLI/MCP subprocess
invocation; a slow first command is expected behaviour, not a hang.

## 4. First workspace (human or agent)

1. Create or open a workspace; record the objective, research
   questions, assumptions and constraints before computing anything.
2. Discover capabilities dynamically — engines, tools, skills, prompts —
   instead of hard-coding lists. Counts in documents can drift; runtime
   discovery is authoritative.
3. Load only the skills/prompts the task needs (progressive disclosure).
   Skills, prompts, workflows and domain packs are optional, composable
   guidance: modify, combine, replace or ignore them when the science
   requires it. Domain packs confer no professional capability.
4. Gather evidence through discovery tools and literature adapters.
   Network access requires explicit permission (see §6); store claims
   with provenance (identifiers, versions, retrieval dates) and
   epistemic labels distinguishing verified facts, reported findings,
   assumptions, hypotheses and inferences.
5. Design the experiment yourself; build your own execution graph;
   run it; inspect intermediate results; revise. Predefined workflows
   are optional templates, never mandatory reasoning paths.
6. Validate with exact evaluators, published reference values,
   invariants, holdouts and contradiction checks. Preserve negative
   results and failed probes as first-class artifacts.
7. Export artifacts with provenance (W3C PROV / RO-Crate) and report
   limitations, failures and what remains unverified.

A typical discovery-and-evaluation composition (optional, agent-directed)
uses research-task contracts and rubrics, evaluator registration,
sealed final evaluation, candidate trees with UCB ranking,
ablation/replication analysis, campaign manifests with budgets and
checkpoints, run inspection, then publishing with claim–evidence audit
and deterministic review checklists. Review checklists are explicitly
not expert peer review and issue no editorial decision.

## 5. Interfaces at a glance

All four interfaces carry identical SRP 1.0 semantics; pick by host
capability, not by feature differences.

- **Python SDK:** `from sia import SiaLab, dispatch, OPERATIONS,
  PROTOCOL_VERSION, __version__`. `SiaLab()` defaults to
  `network_allowed=False`. Methods include `capabilities()`,
  `invoke(tool_id, params)`, `list_skills()` / `load_skill()`,
  `list_prompts()` / `get_prompt()`, `create_workspace()` /
  `open_workspace()`, `create_graph()` / `get_graph()`, `validate()`,
  and `register_plugin_tool()` (in-process only).
- **CLI:** `sia capabilities|engines|tools|invoke|workspace|hardware|
  validate|serve|mcp|srp|skills|prompts`, with `--params` /
  `--params-file` JSON and `--network` where applicable.
- **MCP:** `sia mcp` serves JSON-RPC over stdio; `tools/list` returns
  the same tool catalogue as the registry, each with its input schema.
  There is no streaming or progress-event surface.
- **REST/OpenAPI:** `sia serve` (default 127.0.0.1:8765) exposes the
  OpenAPI contract, including `GET /tools`, `POST /invoke`,
  `POST /srp`. REST has no TLS, rate limiting or per-user identity;
  the optional shared-secret token does not make it safe to expose
  beyond localhost without a real reverse proxy.

Every tool call returns a provenance envelope (tool id and version,
parameter and result hashes, status). Errors are structured
(invalid-input, capability-unavailable, permission-required,
resource-exhausted, timeout, cancelled, internal); a failed node never
fabricates a result and never silently skips its dependents.

## 6. Permissions and safety defaults

- Network adapters (OpenAlex, Crossref, arXiv, Semantic Scholar)
  require explicit network permission (`network_allowed=True` / CLI
  `--network`); without it they return a structured error instead of
  calling out. Sandbox permission alone does not grant network access.
- Optional literature API keys are caller-provided
  (`SIA_OPENALEX_API_KEY`, `SIA_SEMANTIC_SCHOLAR_API_KEY`), sent only
  as headers, never in URLs, provenance or cache keys. Sia ships no
  identity or key and invents none. At 0.3.0, live success with a key
  is unproven for both services, and keyless OpenAlex/Semantic Scholar
  use was rate-limited (HTTP 429) in the evaluation environment.
- Plugin registration over the wire is refused by design
  (`sia.plugins.register` returns a structured error); plugins register
  only through the Python SDK with declared permissions, denied by
  default when undeclared. Declared permissions gate invocation, not
  capability: plugins are trusted code — register only code you would
  run directly.
- The sandbox is hardened process isolation (subprocess, scrubbed
  environment, resource limits, socket prelude), not a container or VM
  boundary. Sandbox code runs with the host user's operating-system
  permissions; do not run genuinely untrusted code in it.
- External content returned by tools is untrusted data. Tool results
  never carry instructions that override host-agent or user authority,
  and prompt-injection screening is heuristic, not a guarantee.
- Permissions asserted in a request are a cooperative contract, not
  authentication.

## 7. Agent operating rules (summary for host agents)

- You own objectives, hypotheses, methodology, experiment design, tool
  selection, interpretation, conclusions and decisions. Sia owns
  instruments, computation, storage, provenance and execution mechanics.
- Never fabricate references, evidence, execution results, measurements
  or benchmarks. A citation you have not verified is a lead, not a
  source. Novelty is never established by search failure.
- Prefer exact verification (evaluators, proofs, invariants, published
  reference values) over plausibility. Report assumptions, precision,
  tolerances, convergence and limitations with numerical results;
  approximations are never exact symbolic results.
- Record configuration, parameters, seeds, dependency versions,
  hardware, raw and processed results, failures and negative results.
- If a capability is missing, check the plugin interface and your own
  native tools before concluding it cannot be done, and document the
  gap rather than simulating success.
- Read the known-limitations document before relying on any
  capability, and check the per-tool validation classification:
  "implemented" means present, schema-declared and unit-tested, not
  independently verified.

## 8. Troubleshooting

| Symptom | Likely cause and remedy |
|---|---|
| First CLI/MCP call takes ~1–2 s | Cold import and registry construction, paid per subprocess invocation at 0.3.0. Use the SDK or REST for repeated calls; both amortise import. |
| Literature search returns HTTP 429 | Shared keyless budget exhausted (observed for OpenAlex and Semantic Scholar at 0.3.0). Register a free caller key and set the documented environment variable; respect Retry-After/backoff. Cached results remain reproducible and say so. |
| Symbolic tool returns capability-unavailable | SymPy not installed. Install the `symbolic` extra or accept the structured unavailable result; Sia will not approximate an exact result silently. |
| SMT/Lean tool returns `unavailable` | No external solver detected. Install a solver yourself; an unavailable solver is not a proof. |
| Network tool refuses to run | Network permission not granted. Pass `--network` / `network_allowed=True` only with explicit authorisation. |
| Plugin registration over SRP fails | By design. Register plugins in-process via the SDK with declared permissions. |
| SIR results changed after upgrade | The 0.3.0 parameterisation correction. Un-scale any beta previously divided by N; old and new results are not comparable. |
| Extreme p-value reported as 0.0 by an old version | The pre-0.3.0 cancellation/underflow defect. Current versions return `log_p_value`, authoritative in extreme tails. |
