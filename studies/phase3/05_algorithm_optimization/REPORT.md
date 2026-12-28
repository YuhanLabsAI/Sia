# Algorithm optimization: Rosenbrock/Ackley bake-off and measured sorting scaling exponents

- Study id: `phase3-05-algorithm-optimization`
- Domain: algorithm optimization
- Date: 2026-12-28 (Phase III)
- Data provenance: Benchmark functions with known optima (Rosenbrock, Ackley — standard test functions, formulas stated in config) and timings measured in run_study.py on this machine (seeded inputs). No external data.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Which optimizer wins on Rosenbrock vs Ackley at stated budgets, where does each fail, and what scaling exponents do measured sort timings imply?

## Hypotheses

H1: Nelder-Mead wins Rosenbrock, fails Ackley. H2: evolutionary is competitive on both. H3: bubble exponent ~2, built-in ~1.1 (n log n).

## Methodology (agent's tool choices)

Three optimizers x two functions at stated budgets; Pareto value-vs-budget; measured timings + exact comparison counts fit with complexity_fit; benchmark instrument sanity check.

## Data sources

Benchmark functions with known optima (Rosenbrock, Ackley — standard test functions, formulas stated in config) and timings measured in run_study.py on this machine (seeded inputs). No external data.

## Configuration

`config.json` (formulas, seeds, budgets).

## Execution graph

`execution_graph.json`.

## Results

```
run,value,x
rosenbrock_evolutionary,0.0001085751,"{'x': 1.0101953215877708, 'y': 1.0202794013927854}"
rosenbrock_nelder_mead,2.8631637e-10,"{'x': 1.0000064107420794, 'y': 1.0000143874714837}"
rosenbrock_grid,0.024908783,"{'x': 0.8717948717948718, 'y': 0.7692307692307692}"
ackley_evolutionary,0.00065079126,"{'x': 2.408258397636247e-05, 'y': 0.00022832665261662843}"
ackley_nelder_mead,6.5596454,"{'x': 1.974452130004762, 'y': 1.974453707133799}"
ackley_grid,1.225429,"{'x': -0.12820512820512864, 'y': -0.12820512820512864}"
```
Bubble exponent: counts 2.002, timings 2.202. Built-in exponent (timings) 1.247 (n log n expectation ~1.1 at these sizes).
Pareto (Rosenbrock): {'pareto_front': [{'index': 1, 'objectives': [2.863163727055803e-10, 2000]}, {'index': 2, 'objectives': [0.024908783063842803, 1600]}], 'dominated': [{'index': 0, 'objectives': [0.00010857509944773604, 9600]}], 'note': 'All objectives assumed minimized.'}.

## Uncertainty

Single stochastic seed; timing noise on a shared CPU; exponents are estimates.

## Negative results

- nelder_mead_local_minimum_ackley: Nelder-Mead on Ackley from (2,2) stopped at value 6.5596 (global optimum 0). Local search on a multimodal function: expected failure, kept. Evolutionary search is the appropriate instrument here; neither result is cherry-picked away.
- grid_search_resolution_limit: 40x40 grid best Rosenbrock value 0.0249; grid cannot resolve the narrow valley floor. Resolution/budget trade-off quantified; grid is a baseline, not a contender in continuous valleys.
- timing_exponent_noise: Bubble-sort timing exponent 2.20 vs exact comparison-count exponent 2.00; built-in timing exponent 1.25. Small sizes + shared-CPU timing noise inflate exponents; counts are the exact claim, timings are indicative only.

## Limitations

- Single seed per stochastic optimizer; rankings are indicative, not a benchmark suite result.
- Timings are machine/load dependent; only exponents within tolerance are claimed reproducible.
- Grid search in 2-D does not scale; shown deliberately.

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

Optimizer choice must match landscape structure; scaling exponents recovered from both counts (exact) and timings (noisy).

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/05_algorithm_optimization/run_study.py
```
