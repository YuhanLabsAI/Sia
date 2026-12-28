# Host-Agent Evaluation Report — Phase II Track F

## Honesty separation (the headline)

Three different things must not be conflated:

1. **Scripted solver proxy run — DONE at zero cost** (`evaluation/harness.py`,
   `evaluation/results.json`). Naive vs method-note hand computation vs
   toolkit-assisted scripted solvers on 8 matched tasks with known answers.
   These numbers measure the scripted solvers and validate the harness,
   tasks and rubrics. **They are not host-agent LLM behavioral results**
   and must not be cited as evidence that any LLM behaves better with Sia.
2. **True host-agent LLM evaluation (Baselines A/B/C) — BLOCKED.** No paid
   model was authorized for this run (zero-spend constraint). Exact
   procedure below; the harness accepts real agent solvers unchanged.
3. **Baseline D (external autonomous-system comparison) — BLOCKED.** Requires Docker +
   coding-agent CLIs + paid API keys. Documented, not faked
   (see `the design documentation`).

## Proxy results (measured, scripted solvers only)

Rubric: total = 0.6·correctness (vs known reference, deterministic partial
credit) + 0.2·unsupported-claim score + 0.2·reproducibility artifacts
(seed/parameters/artifact hash/command). Environment: Python
3.12.3, Sia 0.2.0,
50 engines / 202 tools,
no paid services, no network, seeds {'did': 20261228, 'aipw': 20261230, 'sobol': 42, 'timeseries': 7}.

| baseline (proxy) | mean total | tasks within tolerance | unsupported claims |
|---|---|---|---|
| A_proxy_naive | 0.446 | 3/8 | 8 |
| B_proxy_method_notes | 0.896 | 7/8 | 0 |
| C_proxy_toolkit | 0.975 | 8/8 | 0 |
| D_autonomous_research_system_v3 | BLOCKED | — | — |

| task | reference | A naive | B method-notes | C toolkit |
|---|---|---|---|---|
| eval-meta-pool | 0.304082 | 0.5 (total 0.100) | 0.304082 (total 0.900) | 0.304082 (total 0.950) |
| eval-power | 0.8015 | 0.8 (total 0.700) | 0.80743 (total 0.900) | 0.80146 (total 0.950) |
| eval-did | 2.5 | 2.58743 (total 0.750) | 2.55063 (total 0.950) | 2.55063 (total 1.000) |
| eval-aipw | 2 | 2.83756 (total 0.549) | 2.19503 (total 0.950) | 2.05313 (total 1.000) |
| eval-sobol-x3-total | 0.243684 | 0 (total 0.517) | 0 (total 0.717) | 0.248926 (total 1.000) |
| eval-forecast-rmse-ratio | 0.5 | 1 (total 0.750) | 0.460285 (total 0.950) | 0.242039 (total 1.000) |
| eval-sealed-tamper | 2 | 0 (total 0.100) | 2 (total 0.900) | 2 (total 0.950) |
| eval-factorial-interaction | 4 | 0 (total 0.100) | 4 (total 0.900) | 4 (total 0.950) |

Reading (proxy only): correct method selection (B) closes most of the gap
on closed-form tasks; the remaining B failure is Sobol ST(x3), where a
one-at-a-time sweep structurally misses the x1·x3 interaction (B value 0 vs
reference 0.2437) while Saltelli sampling (C) recovers it. Naive heuristics
fail where confounding (AIPW task: diff-in-means error
0.837563), interactions, or
verification steps matter, and emit an unsupported claim on every task.
This validates that the tasks/rubrics discriminate; it says nothing about
any LLM.

## Exact procedure for the true LLM evaluation (when a model is authorized)

1. Fix one host model + version, temperature, token/time budget; tasks from
   `evaluation/tasks.json` (questions only, references withheld).
2. A: native tools only. B: + Sia skills/prompts, toolkit disabled.
   C: + full toolkit via SDK/SRP/MCP. Same tasks/inputs/seeds/budgets.
3. ≥3 independent trials per task per baseline, fresh context each.
4. Capture numeric answer, claims with evidence links, reproducibility
   artifacts; score with `evaluation.harness.score()` unchanged.
5. Report per-task + aggregate with trial spread, failures as failures,
   model/version/cost. Only then describe A/B/C differences as behavioral.

## Baseline D

The external autonomous-system comparison remains BLOCKED: Docker, coding-agent CLIs and
paid keys are required and outside the zero-spend constraint. No number is
reported for D.
