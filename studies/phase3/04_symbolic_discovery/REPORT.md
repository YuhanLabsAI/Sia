# Symbolic discovery of known laws: quadratic, Kepler power law, and an out-of-grammar negative arm

- Study id: `phase3-04-symbolic-discovery`
- Domain: mathematical / symbolic discovery
- Date: 2026-12-28 (Phase III)
- Data provenance: SYNTHETIC samples from stated ground-truth laws, generated in run_study.py with fixed seeds. Kepler arm mimics T^2 proportional to a^3 (y=x^1.5) with 1% multiplicative noise.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Does symbolic regression recover known laws from samples (exact, noisy, out-of-grammar), and does exact symbolic verification confirm the recovered form?

## Hypotheses

H1: noiseless quadratic recovered exactly and verified symbolically. H2: noisy Kepler law recovered approximately only. H3: sin law not recovered exactly (grammar bound).

## Methodology (agent's tool choices)

Genetic-programming symbolic regression per arm (pop 300, 40 generations, fixed seeds), then exact SymPy simplification of (discovered - truth) for the quadratic arm. Fit alone was never treated as proof.

## Data sources

SYNTHETIC samples from stated ground-truth laws, generated in run_study.py with fixed seeds. Kepler arm mimics T^2 proportional to a^3 (y=x^1.5) with 1% multiplicative noise.

## Configuration

`config.json` (seeds, population, generations).

## Execution graph

`execution_graph.json`.

## Results

```
arm,truth,discovered,mse,r_squared
quadratic_noiseless,2*x**2 + 3*x + 1,"((x + (x * ((x + 2.0) + x))) + 1.0)",3.1205701967203134e-31,1.0
kepler_noisy,x**1.5,"(x * sqrtabs(x))",0.002646302952586063,0.9996276001791451
sin_out_of_grammar,sin(x) + x/2,"(((x / (sqrtabs(x) - sin(3.0))) / sqrtabs((x / x))) / cos(0.5))",0.05796667217879175,0.9750244702277575
```
Exact difference (quadratic): 0; truth derivative: 4*x + 3.

## Uncertainty

Stochastic search; noise arm cannot certify exact exponents; extrapolation untested.

## Negative results

- out_of_grammar_law_not_recovered: sin(x)+x/2 arm: best expression (((x / (sqrtabs(x) - sin(3.0))) / sqrtabs((x / x))) / cos(0.5)) R2=0.9750 mse=0.058. The search grammar cannot represent the truth exactly; approximation is not discovery. Kept as the negative arm that bounds the method's reach.
- noisy_law_approximate_only: Kepler arm expression (x * sqrtabs(x)) R2=0.999628; with 1% noise the exact exponent 1.5 cannot be certified from fit alone. Approximate recovery is reported as approximate; claiming the exact law would need theory or exact verification.

## Limitations

- Genetic-programming search is stochastic; a different seed may find a different (possibly worse) expression.
- Fit is not proof and not novelty: an expression that fits samples can still be wrong between/ beyond them.
- Grammar limits (operators/constants) bound what can be discovered; the sin arm demonstrates this.

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

Discovery works inside the grammar and is verifiable exactly there; outside it, the method approximates — reported as such.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/04_symbolic_discovery/run_study.py
```
