# Sia Demonstrations (Phase II)

Six end-to-end demonstrations. Each is a runnable Python script that
generates its own report (`reports/<demo>.md`, with question / hypothesis /
method / data / design / baseline / artifacts / evaluation / analysis /
limitations / reproducibility) and artifacts (`artifacts/<demo>/`) from an
actual run. Numbers in reports are measured in that run; synthetic data are
labeled synthetic. The host agent owns the question, design and
interpretation; Sia executes the named instruments only.

```bash
python3 demonstrations/demo1_algorithm_discovery.py          # GP symbolic regression recovers (x+1)^2
python3 demonstrations/demo2_optimization.py                 # Rosenbrock convergence study
python3 demonstrations/demo3_statistical_uncertainty.py      # power, effect, bootstrap, calibration, coverage
python3 demonstrations/demo4_evidence_synthesis.py           # meta-analysis, SYNTHETIC studies, forest/funnel SVG
python3 demonstrations/demo5_controlled_comparison_sealed.py # baselines + ablations + sealed final eval, full SRP lifecycle
python3 demonstrations/demo6_manuscript_generation.py        # manuscript md/LaTeX/PDF from BENCHMARK_RESULTS.json + audits
```

Demo 5 exercises the full host-agent-controlled lifecycle via SRP
(`sia.capabilities.list` → `sia.tools.list` → `sia.workspace.create` →
`sia.hypothesis.register` → `sia.graph.create/execute` → sealed evaluation
→ `sia.artifacts.export` PROV/RO-Crate). Demo 6 reads
`BENCHMARK_RESULTS.json`, so run `benchmarks/run_benchmarks.py` first.

Zero spend: no paid models/APIs, no GPU, no network.
