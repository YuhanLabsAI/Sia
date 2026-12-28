# Host-Agent Behavioral Evaluation

Matched research tasks (`tasks.json`, known answers) with deterministic
scoring rubrics: correctness vs reference, unsupported-claim count, and
reproducibility artifacts (seed / parameters / artifact hash / command).
Total = 0.6·correctness + 0.2·claim score + 0.2·reproducibility.

```bash
python3 evaluation/harness.py   # writes evaluation/results.json
```

## Honesty separation (read before citing any number)

- **Proxy run (done, zero cost):** scripted solvers —
  `A_proxy_naive` (heuristics), `B_proxy_method_notes` (hand computation
  following the written method, no toolkit), `C_proxy_toolkit` (Sia tools
  via SDK). These measure the scripted solvers and validate the harness.
  They are **not** host-agent LLM behavioral results and must never be
  cited as such.
- **True LLM evaluation: BLOCKED** in this run (no paid model authorized).
  Exact procedure below.
- **Baseline D (external autonomous-system comparison): BLOCKED** — requires Docker +
  coding-agent CLIs + paid API keys, outside the zero-spend constraint.
  Documented, not faked. See `the design documentation`.

## Procedure for the true host-agent LLM evaluation

1. Fix one host model + version, temperature, token/time budget, and the
   task set (`tasks.json` questions only; references withheld from agent).
2. Baseline A: agent with native tools only (no Sia skills/prompts/tools).
   Baseline B: same agent + Sia skills/prompts loaded, toolkit disabled.
   Baseline C: same agent + full Sia toolkit (SDK/SRP/MCP).
3. Same tasks, inputs, seeds, budgets per baseline; ≥3 independent trials
   per task per baseline; fresh context per trial; no cross-trial memory.
4. Capture each trial's final numeric answer, claims with evidence links,
   and reproducibility artifacts; score with `harness.score()` unchanged.
5. Report per-task and aggregate means with trial spread, failures as
   failures, model/version/cost recorded. Only then may A/B/C differences
   be described as behavioral evidence.

`harness.run_evaluation(solvers=...)` accepts real agent solvers returning
`{value, claims:[{text, evidence}], reproducibility:{...}}`.
