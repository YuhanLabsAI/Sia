# Phase III — validation + benchmark track

- `validation/` — independent validation harness (`harness.py`, `checks.py`,
  `regression_baseline.json`). Run: `python3 evaluation/phase3/validation/harness.py`
- `benchmark/` — Scientific Benchmark Suite: `tasks.json` (public),
  `data/` inputs, `hidden/` references (never shown to agents),
  `generate_tasks.py`, `solvability.py`, `scoring.py`.
- `results/` — `validation_results.json`, `solvability_results.json`
  (all failures kept verbatim).
- Root docs: `BENCHMARK_SPECIFICATION.md`, `BENCHMARK_PREREGISTRATION.md`,
  `evaluation/phase3/VALIDATION_REPORT.md`.

Philosophy: agent is the scientist, Sia is the laboratory; no internal LLM;
zero paid; nothing fabricated; blocked items labelled; negative results kept.
